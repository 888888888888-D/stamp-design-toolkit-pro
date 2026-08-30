/* progressive_die 页面 —— 调用 API：
   POST /api/cad/progressive-die
   POST /api/cad/strip-layout

   智能化改造:
   - 最近使用芯片条(SmartHistory.recent)
   - 智能推荐按钮(/api/smart/recommend-params)
   - 相似历史卡片(/api/smart/similar-history)
   - 材料利用率可视化进度条(单件面积/(步距×料宽))
   - 工位数智能推荐(按复杂度:简单 4-6 / 中等 8-12 / 复杂 12-16)
   - AI 智能分析按钮(SmartAIButton.open) */

function progressiveDiePage() {
  return {
    // 参数字段(对齐后端 + 场景模板字段;part_area 用于利用率计算)
    params: { thickness: '', strip_width: '', pitch: '', layout_type: 'single', margin: '1.5', stations: '8', material: 'SPCC', shear_strength: '320', part_area: '' },
    result: null,
    stations: [],
    loading: false,
    materials: [],
    materialKeyword: '',
    activeScene: '',
    materialLinked: false,

    // 智能化状态
    recentList: [],          // 最近使用列表
    similarList: [],         // 相似历史列表
    recommendLoading: false, // 智能推荐加载中
    activeComplexity: '',    // 当前选中的复杂度(工位推荐)

    /* ===== 静态字段（避免 getter 每次返回新数组导致 Alpine x-for anchor 丢失）===== */
    scenes: [],
    layoutOptions: [],
    thicknessChips: [],
    pitchChips: [],
    stripWidthChips: [],
    stationChips: [],

    // 工位复杂度推荐选项(简单 4-6 / 中等 8-12 / 复杂 12-16)
    stationComplexityOptions: [
      { value: 'simple', label: '简单', range: '4-6', recommend: 5 },
      { value: 'medium', label: '中等', range: '8-12', recommend: 10 },
      { value: 'complex', label: '复杂', range: '12-16', recommend: 14 }
    ],

    /** 按关键字过滤材料列表（响应式计算 getter，返回新数组——但 Alpine 3.x 会按 key diff，不会触发 anchor 丢失） */
    get filteredMaterials() {
      if (!this.materialKeyword) return this.materials.slice(0, 24);
      const kw = this.materialKeyword.toLowerCase();
      return this.materials.filter(m => {
        const name = String(m.name || m.code || '').toLowerCase();
        const cat = String(m.category || '').toLowerCase();
        return name.includes(kw) || cat.includes(kw);
      }).slice(0, 24);
    },

    /** 材料利用率(计算属性):(单件面积 × 数量) / (步距 × 料宽 × 数量) = 单件面积 / (步距 × 料宽) */
    get utilizationRate() {
      const pitch = parseFloat(this.params.pitch);
      const width = parseFloat(this.params.strip_width);
      const area = parseFloat(this.params.part_area);
      if (pitch > 0 && width > 0 && area > 0) {
        const rate = (area / (pitch * width)) * 100;
        return Math.min(Math.max(rate, 0), 100);
      }
      // 回退:若用户未填单件面积,使用结果中的 utilization 字段
      if (this.result && this.result.utilization != null) {
        const u = parseFloat(this.result.utilization);
        if (!isNaN(u)) return Math.min(Math.max(u, 0), 100);
      }
      return 0;
    },

    /** 利用率颜色等级:<70% 红, 70-85% 黄, >85% 绿 */
    get utilizationColor() {
      const r = this.utilizationRate;
      if (r >= 85) return 'green';
      if (r >= 70) return 'yellow';
      return 'red';
    },

    /** 利用率颜色十六进制(供内联 style 使用) */
    get utilizationColorHex() {
      const c = this.utilizationColor;
      return c === 'green' ? '#52c41a' : (c === 'yellow' ? '#faad14' : '#f5222d');
    },

    async init() {
      // 一次性从全局 SMART_* 读取静态数据，避免 getter 每次返回新数组
      this.scenes = window.SmartPresets ? (window.SmartPresets.getScenes('progressive_die') || []) : [];
      this.layoutOptions = window.SMART_LAYOUT_TYPES || [];
      this.thicknessChips = window.SMART_THICKNESS || [];
      this.pitchChips = window.SMART_PITCH || [];
      this.stripWidthChips = window.SMART_STRIP_WIDTH || [];
      this.stationChips = window.SMART_STATIONS || [];
      try {
        if (window.SmartPresets) {
          await SmartPresets.loadMaterials();
          this.materials = SmartPresets._materialsCache || [];
        }
      } catch (e) { this.materials = []; }
      // 加载最近使用历史
      this._refreshRecent();
    },

    /** 刷新最近使用列表(从 SmartHistory 读取) */
    _refreshRecent() {
      if (window.SmartHistory) SmartHistory.refreshInto(this, 'progressive_die', '', 5);
      else this.recentList = [];
      this.$nextTick(() => lucide.createIcons());
    },

    /** 默认参数(供 resetForm / applyRecent / applySimilar 复用) */
    _defaultParams() {
      return { thickness: '', strip_width: '', pitch: '', layout_type: 'single', margin: '1.5', stations: '8', material: 'SPCC', shear_strength: '320', part_area: '' };
    },

    /** 应用场景模板:一键填入典型参数组合 */
    applyScene(sc) {
      if (!sc) return;
      this.params = window.SmartPresets.applyScene(sc, this.params);
      this.activeScene = sc.key;
      this.materialLinked = false;
      if (sc.params && sc.params.material) this._linkMaterial(sc.params.material);
      this.result = null; this.stations = [];
      this._refreshRecent();
      this.$nextTick(() => { lucide.createIcons(); Toast.success('已应用「' + sc.label + '」场景参数'); });
    },

    /** 材料下拉变更:联动回填抗剪强度 */
    onMaterialChange() {
      this.materialLinked = false;
      if (this.params.material) this._linkMaterial(this.params.material);
    },

    /** 材料卡片选择（替代 select 下拉） */
    pickMaterial(m) {
      const name = m.name || m.code;
      this.params.material = name;
      this.materialKeyword = '';
      this.onMaterialChange();
      this.$nextTick(() => lucide.createIcons());
    },

    _linkMaterial(name) {
      if (!window.SmartPresets) return;
      const fill = SmartPresets.getMaterialFill(name);
      if (fill.shear_strength !== undefined) {
        this.params.shear_strength = fill.shear_strength;
        this.materialLinked = true;
      }
    },

    /** 快选 chips 点击 */
    pickQuick(name, value) {
      this.params[name] = String(value);
      if (name === 'material') this._linkMaterial(String(value));
    },

    /** 点击最近使用芯片:回填参数 */
    applyRecent(h) {
      if (!h || !h.params) return;
      this.params = Object.assign({}, this._defaultParams(), h.params);
      this.activeScene = (h.meta && h.meta.sceneKey) || '';
      this.result = null; this.stations = [];
      this.materialLinked = false;
      if (this.params.material) this._linkMaterial(String(this.params.material));
      this.$nextTick(() => { lucide.createIcons(); Toast.info('已回填历史参数'); });
    },

    /** 历史项时间格式化(委托 SmartHistory.formatTime) */
    formatHistoryTime(ts) {
      return window.SmartHistory ? SmartHistory.formatTime(ts) : '';
    },

    /** 历史项参数摘要(委托 SmartHistory.summarize) */
    summarizeHistory(params) {
      return window.SmartHistory ? SmartHistory.summarize(params) : '';
    },

    /** 智能推荐参数:调用后端 /api/smart/recommend-params 获取基于历史+手册的推荐值 */
    async smartRecommend() {
      this.recommendLoading = true;
      try {
        const data = await API.get('/api/smart/recommend-params', {
          page: 'progressive_die',
          calc_type: 'strip_layout',
          current: JSON.stringify(this.params)
        });
        if (data && data.recommended && Object.keys(data.recommended).length > 0) {
          // 应用推荐值到 params(字符串化以保持与 chips 一致)
          Object.entries(data.recommended).forEach(([k, v]) => {
            if (v !== null && v !== undefined) this.params[k] = String(v);
          });
          const src = data.source || 'handbook';
          Toast.success('已应用智能推荐参数(' + (src === 'history' ? '基于历史' : '基于手册') + ')');
          this.$nextTick(() => lucide.createIcons());
        } else {
          Toast.info('暂无推荐参数');
        }
      } catch (e) {
        console.error('智能推荐失败:', e);
      } finally {
        this.recommendLoading = false;
      }
    },

    /** 工位数智能推荐:根据产品复杂度推荐工位数(简单 4-6 / 中等 8-12 / 复杂 12-16) */
    recommendStations(opt) {
      if (!opt) return;
      this.params.stations = String(opt.recommend);
      this.activeComplexity = opt.value;
      Toast.success('已推荐工位数:' + opt.label + '(' + opt.range + ') → ' + opt.recommend);
      this.$nextTick(() => lucide.createIcons());
    },

    /** 加载相似历史:计算完成后调用 /api/smart/similar-history */
    async loadSimilarHistory() {
      try {
        const data = await API.get('/api/smart/similar-history', {
          page: 'progressive_die',
          calc_type: 'strip_layout',
          params: JSON.stringify(this.params),
          limit: 3
        });
        this.similarList = (data && data.items) || [];
      } catch (e) {
        this.similarList = [];
      }
    },

    /** 应用相似历史参数到表单 */
    applySimilar(h) {
      if (!h || !h.params) return;
      this.params = Object.assign({}, this._defaultParams(), h.params);
      this.result = null; this.stations = [];
      this.materialLinked = false;
      if (this.params.material) this._linkMaterial(String(this.params.material));
      this.$nextTick(() => { lucide.createIcons(); Toast.info('已回填相似历史参数'); });
    },

    /** AI 智能分析:携带当前排样参数跳转 AI 聊天页 */
    aiAnalyze() {
      if (window.SmartAIButton) {
        SmartAIButton.open('progressive_die', this.params, '', '请基于以下排样参数给出优化建议');
        Toast.info('已携带参数跳转 AI 分析');
      } else {
        Toast.warning('AI 模块未加载');
      }
    },

    async calculate() {
      if (!this.params.thickness || !this.params.strip_width || !this.params.pitch) {
        Toast.warning('请填写料厚、料宽、步距'); return;
      }
      this.loading = true;
      try {
        const numParams = {};
        Object.entries(this.params).forEach(([k, v]) => {
          if (v !== '' && v !== null) {
            const n = parseFloat(v);
            numParams[k] = isNaN(n) ? v : n;
          }
        });
        const [dieData, layoutData] = await Promise.all([
          API.post('/api/cad/progressive-die', { params: numParams }).catch(() => ({})),
          API.post('/api/cad/strip-layout', { params: numParams }).catch(() => ({}))
        ]);
        this.result = { ...layoutData, ...dieData };
        this.stations = (dieData && dieData.stations) || (layoutData && layoutData.stations) || [];
        Toast.success('排样计算完成');
        // 记录参数到 SmartHistory
        if (window.SmartHistory) {
          SmartHistory.record('progressive_die', this.params, '', { source: 'calc' });
        }
        this._refreshRecent();
        // 加载相似历史
        this.loadSimilarHistory();
        this.$nextTick(() => lucide.createIcons());
      } catch (e) { console.error('排样失败:', e); }
      finally { this.loading = false; }
    },

    resetForm() {
      this.params = this._defaultParams();
      this.result = null; this.stations = [];
      this.activeScene = ''; this.materialLinked = false;
      this.activeComplexity = '';
      this.similarList = [];
    },

    exportResult() { Toast.info('导出功能开发中'); },

    resultLabel(key) {
      const k = String(key);
      // 优先本页 map,其次全局 PARAM_LABELS,未命中显示"·"避免暴露英文
      const map = {
        utilization: '材料利用率', strip_width: '条料宽度', pitch: '步距',
        stations: '工位数', total_length: '条料总长', parts_per_strip: '每条件数',
        material_cost: '材料费', force: '冲压力', layout: '排样图', part_area: '单件面积'
      };
      return map[k] || (window.PARAM_LABELS && PARAM_LABELS[k]) || '·';
    },
    formatResult(value) {
      if (typeof value === 'number') return App.formatNumber(value, 4);
      if (Array.isArray(value)) return value.length + ' 项';
      if (typeof value === 'object' && value !== null) return App.formatDisplayValue(value);
      return String(value ?? '');
    }
  };
}
window.progressiveDiePage = progressiveDiePage;
