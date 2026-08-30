/* die_life 页面 —— 调用 API:
   POST /api/calc/calculate (calc_type=die_life)
   GET  /api/material/search
   POST /api/calc/validate-value  */

function dieLifePage() {
  return {
    // 参数字段对齐后端 _calc_die_life:
    //   die_material    模具材料（前端 UI 仍称"材料",传给后端时映射为 die_material）
    //   sheet_material  被冲材料
    //   thickness       料厚 mm
    //   speed           冲压速度 次/分
    //   die_type        模具类型（blanking/bending/drawing/forming/progressive）
    //   hardness        刃口硬度 HRC（可选）
    //   lubrication     润滑条件（none/light/standard/good）
    params: {
      die_material: '', sheet_material: 'SPCC', thickness: '',
      speed: '', die_type: 'blanking', hardness: '', lubrication: 'standard'
    },
    materialHints: [],
    result: null,
    chartData: null,
    maintenances: [],
    loading: false,
    activeScene: '',
    _chart: null,
    _searchTimer: null,

    /* ===== 智能化扩展字段 ===== */
    recentList: [],            // 最近使用列表(来自 SmartHistory)
    recommendLoading: false,   // 模具钢推荐加载中
    recommendList: [],         // 推荐模具钢列表(带 score 排序)
    recommendHint: '',         // 推荐提示文案
    recommendShow: false,      // 是否展示推荐结果
    similarList: [],           // 相似历史记录
    similarLoading: false,     // 相似历史加载中
    maintenanceAdvice: [],     // 寿命阶段维护建议(基于预测寿命百分比)

    /* ===== 静态字段（避免 getter 每次返回新数组导致 Alpine x-for anchor 丢失）===== */
    dieSteels: [],
    lubricationOptions: [],
    thicknessChips: [],
    speedChips: [30, 60, 120, 200, 400],
    hardnessChips: [],
    dieTypeOptions: [
      { value: 'blanking',   label: '冲裁模', icon: 'scissors',  desc: '分离工序，冲孔/落料' },
      { value: 'bending',    label: '弯曲模', icon: 'git-commit-horizontal', desc: '成形工序，V/U/W 弯曲' },
      { value: 'drawing',    label: '拉伸模', icon: 'arrow-down-to-line', desc: '成形工序，杯/盒形件' },
      { value: 'forming',    label: '成形模', icon: 'box',       desc: '成形工序，翻边/压筋' },
      { value: 'progressive', label: '级进模', icon: 'layers',   desc: '多工位连续冲压' }
    ],
    scenes: [],

    async init() {
      // 一次性从全局 SMART_* 读取静态数据，避免 getter 每次返回新数组
      this.dieSteels = window.SMART_DIE_STEEL || [];
      this.lubricationOptions = window.SMART_LUBRICATION || [];
      this.thicknessChips = window.SMART_THICKNESS || [];
      this.hardnessChips = window.SMART_HARDNESS || [];
      this.scenes = window.SmartPresets ? (window.SmartPresets.getScenes('die_life') || []) : [];
      // 预热材料库缓存(供场景模板联动回填强度)
      try { if (window.SmartPresets) await SmartPresets.loadMaterials(); } catch (e) {}
      // 加载最近使用历史(展示为顶部芯片条)
      this._refreshRecent();
    },

    destroy() {
      if (this._searchTimer) {
        clearTimeout(this._searchTimer);
        this._searchTimer = null;
      }
      if (this._chart) { this._chart.destroy(); this._chart = null; }
    },

    /** 应用场景模板 */
    applyScene(sc) {
      if (!sc) return;
      this.params = Object.assign({}, this.params, sc.params || {});
      this.activeScene = sc.key;
      this.result = null; this.chartData = null; this.maintenances = [];
      if (this._chart) { this._chart.destroy(); this._chart = null; }
      this.$nextTick(() => { lucide.createIcons(); Toast.success('已应用「' + sc.label + '」场景参数'); });
    },

    /** 选中模具钢卡片:自动填入材料名 + 硬度 */
    pickDieSteel(s) {
      this.params.die_material = s.name;
      if (s.hardness) this.params.hardness = String(s.hardness);
      this.materialHints = [];
      this.$nextTick(() => lucide.createIcons());
    },

    /** 选中润滑条件卡片 */
    pickLubrication(value) {
      this.params.lubrication = value;
    },

    /** 选中模具类型卡片 */
    pickDieType(value) {
      this.params.die_type = value;
    },

    /** 快选 chips 点击 */
    pickQuick(name, value) {
      this.params[name] = String(value);
    },

    searchMaterial() {
      if (this._searchTimer) clearTimeout(this._searchTimer);
      this._searchTimer = setTimeout(async () => {
        if (!this.params.die_material || this.params.die_material.length < 1) {
          this.materialHints = []; return;
        }
        try {
          const data = await API.get('/api/material/search', { keyword: this.params.die_material });
          this.materialHints = this._asArray(data).slice(0, 8);
        } catch (e) { this.materialHints = []; }
      }, 300);
    },

    pickMaterial(m) {
      this.params.die_material = m.name || m.code;
      if (m.hardness) this.params.hardness = String(m.hardness);
      this.materialHints = [];
    },

    async predict() {
      if (!this.params.die_material) {
        Toast.warning('请填写模具材料'); return;
      }
      if (!this.params.speed) {
        Toast.warning('请填写冲压速度'); return;
      }
      this.loading = true;
      this.result = null;
      this.chartData = null;
      this.maintenances = [];
      try {
        const numParams = {};
        Object.entries(this.params).forEach(([k, v]) => {
          if (v !== '' && v !== null && v !== undefined) {
            const n = parseFloat(v);
            numParams[k] = isNaN(n) ? v : n;
          }
        });

        try {
          await API.post('/api/calc/validate-value', {
            calc_type: 'die_life', field: 'speed', value: parseFloat(numParams.speed)
          });
        } catch (e) { /* 校验失败不阻塞 */ }

        const res = await API.post('/api/calc/calculate', {
          calc_type: 'die_life', params: numParams
        });

        this.result = res;
        // 磨损曲线
        if (res && res.wear_curve) this.chartData = res.wear_curve;
        else if (res && res.chart) this.chartData = res.chart;
        // 维护建议(优先 list,其次字符串拆分)
        if (res && Array.isArray(res.maintenances)) {
          this.maintenances = res.maintenances;
        } else if (res && typeof res.maintenance === 'string' && res.maintenance) {
          this.maintenances = res.maintenance.split('\n').filter(s => s.trim());
        } else if (res && Array.isArray(res.advice)) {
          this.maintenances = res.advice;
        } else {
          this.maintenances = [];
        }

        if (this.chartData) this.$nextTick(() => this._renderChart());
        Toast.success('寿命预测完成');
        this.$nextTick(() => lucide.createIcons());

        // ===== 智能化扩展:记录历史 + 加载相似历史 + 生成维护建议 =====
        if (window.SmartHistory) {
          SmartHistory.record('die_life', numParams, '', { source: 'calc' });
          this._refreshRecent();
        }
        this._buildMaintenanceAdvice(res);
        this.loadSimilarHistory(numParams);
      } catch (e) { console.error('预测失败:', e); }
      finally { this.loading = false; }
    },

    _renderChart() {
      if (!this.$refs.chartCanvas || !this.chartData) return;
      if (this._chart) { this._chart.destroy(); this._chart = null; }
      const ctx = this.$refs.chartCanvas.getContext('2d');
      const raw = Array.isArray(this.chartData) ? this.chartData : (this.chartData.points || []);
      // 后端 wear_curve 是 [[strokes, pct], ...] tuple 数组,需特殊处理
      const labels = raw.map((d, i) => {
        if (Array.isArray(d)) return d[1] + '%';
        if (typeof d === 'object' && d) return d.label || (i + 1);
        return i + 1;
      });
      const values = raw.map(d => {
        if (typeof d === 'number') return d;
        if (Array.isArray(d)) return d[0]; // [strokes, pct] → 取 strokes
        if (typeof d === 'object' && d) return d.y ?? d.value ?? 0;
        return 0;
      });
      this._chart = App.createChart(ctx, {
        type: 'line',
        data: {
          labels,
          datasets: [{
            label: '磨损曲线 (累计冲次数)',
            data: values,
            borderColor: '#1677ff',
            backgroundColor: 'rgba(22, 119, 255, 0.14)',
            fill: true,
            tension: 0.4
          }]
        },
        options: {
          responsive: true,
          plugins: { legend: { labels: { color: '#8cb3e0' } } },
          scales: {
            x: { ticks: { color: '#8cb3e0' }, grid: { color: 'rgba(22, 119, 255, 0.10)' }, title: { display: true, text: '寿命消耗百分比', color: '#8cb3e0' } },
            y: { ticks: { color: '#8cb3e0' }, grid: { color: 'rgba(22, 119, 255, 0.10)' }, title: { display: true, text: '累计冲次数', color: '#8cb3e0' } }
          }
        }
      });
    },

    resetForm() {
      this.params = {
        die_material: '', sheet_material: 'SPCC', thickness: '',
        speed: '', die_type: 'blanking', hardness: '', lubrication: 'standard'
      };
      this.result = null;
      this.chartData = null;
      this.maintenances = [];
      this.materialHints = [];
      this.activeScene = '';
      // 清理智能化扩展状态(最近使用列表保留,由历史记录驱动)
      this.recommendList = [];
      this.recommendHint = '';
      this.recommendShow = false;
      this.similarList = [];
      this.maintenanceAdvice = [];
      if (this._chart) { this._chart.destroy(); this._chart = null; }
    },

    copyResult() {
      navigator.clipboard.writeText(JSON.stringify(this.result, null, 2))
        .then(() => Toast.success('已复制')).catch(() => Toast.error('复制失败'));
    },

    /* ============================================================
       智能化扩展:最近使用 / 模具钢推荐 / 相似历史 / 维护建议 / AI
       ============================================================ */

    /** 刷新最近使用列表(从 SmartHistory 读取) */
    _refreshRecent() {
      if (window.SmartHistory) SmartHistory.refreshInto(this, 'die_life', '', 5);
      else this.recentList = [];
      this.$nextTick(() => lucide.createIcons());
    },

    /** 历史项时间格式化(委托 SmartHistory.formatTime) */
    formatHistoryTime(ts) {
      return window.SmartHistory ? SmartHistory.formatTime(ts) : '';
    },

    /** 历史项参数摘要(委托 SmartHistory.summarize) */
    summarizeHistory(params) {
      return window.SmartHistory ? SmartHistory.summarize(params) : '';
    },

    /** 点击最近使用芯片:回填参数 */
    applyRecent(h) {
      if (!h || !h.params) return;
      this.params = Object.assign({}, this.params, h.params);
      this.$nextTick(() => { lucide.createIcons(); Toast.info('已回填历史参数'); });
    },

    /** 模具钢智能推荐:调 /api/smart/recommend-die-steel,返回带 score 排序的推荐列表 */
    async recommendDieSteel() {
      this.recommendLoading = true;
      this.recommendShow = true;
      try {
        const data = await API.get('/api/smart/recommend-die-steel', {
          quantity: '',                              // 页面无产量字段,后端默认 50 万件
          material: this.params.sheet_material || '',
          speed: this.params.speed || ''
        });
        const items = this._asArray(data);
        // 按 score 降序(后端已排序,这里二次保险)
        this.recommendList = items.sort((a, b) => (b.score || 0) - (a.score || 0));
        this.recommendHint = (data && data.hint) || '';
        if (this.recommendList.length === 0) {
          Toast.info('暂无推荐结果');
        } else {
          Toast.success('已生成 ' + this.recommendList.length + ' 个模具钢推荐');
        }
        this.$nextTick(() => lucide.createIcons());
      } catch (e) {
        console.error('模具钢推荐失败:', e);
        this.recommendList = [];
      } finally {
        this.recommendLoading = false;
      }
    },

    /** 应用推荐模具钢:一键填入材料名 + 硬度 */
    applyRecommend(s) {
      if (!s) return;
      this.params.die_material = s.name;
      // hardness 形如 "60-62",取首段作为默认值
      if (s.hardness) {
        const firstNum = String(s.hardness).split(/[-~]/)[0].trim();
        if (firstNum && !isNaN(firstNum)) this.params.hardness = firstNum;
      }
      this.materialHints = [];
      Toast.success('已应用推荐模具钢: ' + s.name);
      this.$nextTick(() => lucide.createIcons());
    },

    /** 加载相似历史:调 /api/smart/similar-history */
    async loadSimilarHistory(currentParams) {
      const params = currentParams || this.params;
      this.similarLoading = true;
      try {
        const data = await API.get('/api/smart/similar-history', {
          page: 'die_life',
          calc_type: 'die_life',
          params: JSON.stringify(params),
          limit: 3
        });
        this.similarList = this._asArray(data);
      } catch (e) {
        console.error('相似历史加载失败:', e);
        this.similarList = [];
      } finally {
        this.similarLoading = false;
      }
    },

    /** 应用相似历史参数(点击相似历史卡片一键回填) */
    applySimilar(h) {
      if (!h || !h.params) return;
      this.params = Object.assign({}, this.params, h.params);
      this.$nextTick(() => { lucide.createIcons(); Toast.info('已回填相似工况参数'); });
    },

    /** 从历史记录 results 中提取寿命值(用于对比展示) */
    extractLife(results) {
      if (!results) return null;
      if (typeof results.main_result === 'number') return results.main_result;
      if (typeof results.main_result === 'string' && results.main_result) {
        const n = parseFloat(results.main_result);
        if (!isNaN(n)) return n;
      }
      if (results.auxiliary && typeof results.auxiliary === 'object') {
        for (const k of ['die_life', 'life', 'remaining_life']) {
          const v = results.auxiliary[k];
          if (typeof v === 'number') return v;
          if (typeof v === 'string' && v) { const n = parseFloat(v); if (!isNaN(n)) return n; }
        }
      }
      return null;
    },

    /** 基于预测寿命生成维护建议(50%/80%/100%/120% 节点) */
    _buildMaintenanceAdvice(res) {
      if (!res) { this.maintenanceAdvice = []; return; }
      // 提取预测寿命值(优先 main_result,其次 auxiliary.die_life)
      let life = null;
      if (typeof res.main_result === 'number') life = res.main_result;
      else if (typeof res.main_result === 'string' && res.main_result) {
        const n = parseFloat(res.main_result); if (!isNaN(n)) life = n;
      }
      if (life === null && res.auxiliary && typeof res.auxiliary === 'object') {
        for (const k of ['die_life', 'life', 'remaining_life']) {
          const v = res.auxiliary[k];
          if (typeof v === 'number') { life = v; break; }
          if (typeof v === 'string' && v) { const n = parseFloat(v); if (!isNaN(n)) { life = n; break; } }
        }
      }
      if (!life || life <= 0) { this.maintenanceAdvice = []; return; }
      const fmt = (n) => App.formatNumber(n, 2);
      // 按寿命百分比给出维护节点建议
      const nodes = [
        { stage: '50%',  ratio: 0.5,  level: 'info',    text: '达到 50% 寿命时进行例行检查,关注刃口磨损与冲件毛刺变化' },
        { stage: '80%',  ratio: 0.8,  level: 'warning', text: '达到 80% 寿命时建议刃磨,恢复刃口锋利度并检测尺寸精度' },
        { stage: '100%', ratio: 1.0,  level: 'warning', text: '达到 100% 寿命时建议更换模具,避免批量不良品产生' },
        { stage: '120%', ratio: 1.2,  level: 'danger',  text: '超过 120% 寿命属高风险运行,应立即停机更换' }
      ];
      this.maintenanceAdvice = nodes.map(n => ({
        stage: n.stage,
        level: n.level,
        text: n.text,
        threshold: life * n.ratio,
        thresholdText: '≥ ' + fmt(life * n.ratio) + ' 次'
      }));
    },

    /** AI 智能分析:携带当前模具寿命参数跳转 AI 聊天页 */
    aiAnalyze() {
      if (!window.SmartAIButton) {
        Toast.warning('AI 模块未加载');
        return;
      }
      SmartAIButton.open(
        'die_life',
        this.params,
        '',
        '请基于以下模具寿命参数给出维护建议'
      );
      Toast.info('已携带参数跳转 AI 分析');
    },

    resultLabel(key) {
      const map = { die_life: '模具寿命', life: '寿命', speed: '冲压速度',
        wear: '磨损量', wear_rate: '磨损率', remaining_life: '剩余寿命',
        die_material: '模具材料', sheet_material: '被冲材料',
        thickness: '料厚', die_type: '模具类型',
        hardness: '硬度', lubrication: '润滑条件',
        maintenance: '维护周期', recommendation: '建议', status: '状态',
        main_result: '主结果', main_unit: '单位', main_label: '主结果标签',
        auxiliary: '辅助结果', formula: '公式', detail: '详情',
        safety_status: '安全状态', wear_curve: '磨损曲线',
        maintenances: '维护建议' };
      const k = String(key);
      // 优先本页 map,其次全局 PARAM_LABELS,未命中显示"·"避免暴露英文
      return map[k] || (window.PARAM_LABELS && PARAM_LABELS[k]) || '·';
    },

    /** 辅助结果 key → 中文标签(用于 result.auxiliary 字典遍历) */
    auxiliaryLabel(key) {
      const k = String(key);
      const map = {
        die_life: '模具寿命', life: '寿命', remaining_life: '剩余寿命',
        wear: '磨损量', wear_rate: '磨损率',
        maintenance: '维护周期', status: '状态',
        safety_factor: '安全系数', cycles: '冲次',
        shear_stress: '剪切应力', contact_pressure: '接触压力',
        sliding_distance: '滑动距离', friction_coefficient: '摩擦系数'
      };
      return map[k] || (window.PARAM_LABELS && PARAM_LABELS[k]) || k;
    },
    formatResult(value) {
      if (typeof value === 'number') return App.formatNumber(value, 4);
      if (Array.isArray(value)) return value.length + ' 项';
      if (typeof value === 'object' && value !== null) return App.formatDisplayValue(value);
      return String(value ?? '');
    },

    _asArray(resp) {
      if (Array.isArray(resp)) return resp;
      if (resp && Array.isArray(resp.items)) return resp.items;
      if (resp && Array.isArray(resp.data)) return resp.data;
      return [];
    }
  };
}
window.dieLifePage = dieLifePage;
