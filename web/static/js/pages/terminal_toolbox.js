/* terminal_toolbox 页面 —— 调用 API:
   GET  /api/calc/types
   POST /api/calc/calculate
   POST /api/calc/validate-value
   POST /api/calc/validate-material
   POST /api/calc/history  */

const TOOLBOX_FIELD_MAP = {
  punch_force: [
    { name: 'thickness', label: '料厚', unit: 'mm', placeholder: '0.8', quickpick: window.SMART_THICKNESS || [] },
    { name: 'perimeter', label: '冲裁周长', unit: 'mm', placeholder: '60' },
    { name: 'shear_strength', label: '抗剪强度', unit: 'MPa', placeholder: '320' }
  ],
  bending_force: [
    { name: 'thickness', label: '料厚', unit: 'mm', placeholder: '0.8', quickpick: window.SMART_THICKNESS || [] },
    { name: 'width', label: '弯曲宽度', unit: 'mm', placeholder: '12' },
    { name: 'bend_length', label: '弯曲线长', unit: 'mm', placeholder: '8' },
    { name: 'tensile_strength', label: '抗拉强度', unit: 'MPa', placeholder: '420' }
  ],
  springback: [
    { name: 'thickness', label: '料厚', unit: 'mm', placeholder: '0.8', quickpick: window.SMART_THICKNESS || [] },
    { name: 'bend_radius', label: '弯曲半径', unit: 'mm', placeholder: '1.0' },
    { name: 'bend_angle', label: '弯曲角度', unit: '°', placeholder: '90', quickpick: window.SMART_ANGLES || [] },
    { name: 'material', label: '材料', placeholder: 'C2680', materialSelect: true }
  ],
  // 折弯展开 —— 后端 calculate() 特殊分支 _calc_bend_unfold
  bend_unfold: [
    { name: 'thickness', label: '料厚', unit: 'mm', placeholder: '0.8', quickpick: window.SMART_THICKNESS || [] },
    { name: 'bend_radius', label: '内弯曲半径', unit: 'mm', placeholder: '1.0' },
    { name: 'bend_angle', label: '弯曲角度', unit: '°', placeholder: '90', quickpick: window.SMART_ANGLES || [] },
    { name: 'bend_length', label: '直边1长度', unit: 'mm', placeholder: '12' },
    { name: 'material', label: '材料', placeholder: 'C5191', materialSelect: true }
  ],
  // 模具寿命 —— 后端 calculate() 特殊分支 _calc_die_life（端子模具寿命预估）
  die_life: [
    { name: 'die_material', label: '模具材料', options: [
      { value: 'Cr12MoV', label: 'Cr12MoV · 国标冷作钢' },
      { value: 'SKD11',   label: 'SKD11 · 日标冷作钢' },
      { value: 'DC53',    label: 'DC53 · SKD11 改进型' },
      { value: 'SKH51',   label: 'SKH51 · 高速钢' },
      { value: 'ASP-60',  label: 'ASP-60 · 粉末高速钢' },
      { value: 'YG15',    label: 'YG15 · 硬质合金' }
    ], required: true },
    { name: 'sheet_material', label: '被冲材料', placeholder: 'C5191', materialSelect: true },
    { name: 'thickness', label: '料厚', unit: 'mm', placeholder: '0.8', quickpick: window.SMART_THICKNESS || [] },
    { name: 'speed', label: '冲压速度', unit: '次/分', placeholder: '60' },
    { name: 'die_type', label: '模具类型', options: [
      { value: 'blanking', label: '冲裁模' },
      { value: 'forming',  label: '成形模' }
    ], required: true }
  ]
};

const TOOLBOX_ICONS = {
  punch_force: 'scissors',
  bending_force: 'git-commit-horizontal',
  springback: 'rotate-cw',
  bend_unfold: 'maximize',
  die_life: 'activity'
};

const TOOLBOX_DESCS = {
  punch_force: '计算端子冲裁所需力',
  bending_force: '计算端子弯曲成形力',
  springback: '预测弯曲回弹量',
  bend_unfold: '计算展开长度',
  die_life: '预测端子模具寿命'
};

function terminalToolboxPage() {
  return {
    calcTypes: [],
    currentType: '',
    params: {},
    fieldErrors: {},
    result: null,
    history: [],
    calculating: false,
    materials: [],
    materialKeyword: '',
    activeScene: '',
    sectionCollapsed: { basic: false, process: true },

    /* ===== 智能化状态 ===== */
    recentList: [],        // 最近使用(本地 SmartHistory,按 currentType 分桶)
    similarHistory: [],    // 相似历史(计算完成后从后端拉取)
    recommending: false,   // 智能推荐加载中

    /* ===== 静态字段（避免 getter 每次返回新数组导致 Alpine x-for anchor 丢失）===== */
    currentFields: [],
    basicFields: [],
    processFields: [],
    scenes: [],

    /** 按关键字过滤材料列表（响应式计算 getter，Alpine 3.x 会按 key diff，不会触发 anchor 丢失） */
    get filteredMaterials() {
      if (!this.materialKeyword) return this.materials.slice(0, 24);
      const kw = this.materialKeyword.toLowerCase();
      return this.materials.filter(m => {
        const name = String(m.name || m.code || '').toLowerCase();
        const cat = String(m.category || '').toLowerCase();
        return name.includes(kw) || cat.includes(kw);
      }).slice(0, 24);
    },

    async init() {
      await Promise.all([this.loadTypes(), this.loadHistory(), this.loadMaterials()]);
      // 初始化场景列表（首次加载，currentType 为空时返回该页全部场景）
      this._refreshScenes();
      // 加载最近使用历史(currentType 为空时返回该页全部最近)
      this._refreshRecent();
    },

    /** 刷新最近使用列表(从 SmartHistory 读取,按 currentType 分桶) */
    _refreshRecent() {
      if (window.SmartHistory) SmartHistory.refreshInto(this, 'terminal_toolbox', this.currentType, 5);
      else this.recentList = [];
      this.$nextTick(() => lucide.createIcons());
    },

    /** 刷新当前类型对应的场景列表（依赖 currentType） */
    _refreshScenes() {
      this.scenes = window.SmartPresets ? (window.SmartPresets.getScenes('terminal_toolbox', this.currentType) || []) : [];
    },

    /** 刷新当前 currentType 对应的字段配置 + 分组 */
    _refreshFields() {
      const fields = TOOLBOX_FIELD_MAP[this.currentType] || [];
      this.currentFields = fields;
      this.basicFields = fields.filter(f => !f.materialSelect && !f.options);
      this.processFields = fields.filter(f => f.materialSelect || f.options);
    },

    async loadMaterials() {
      try {
        if (window.SmartPresets) {
          await SmartPresets.loadMaterials();
          this.materials = SmartPresets._materialsCache || [];
        }
      } catch (e) { this.materials = []; }
    },

    /** 材料卡片选择（替代 materialSelect 下拉） */
    pickMaterial(m, fieldName) {
      const name = m.name || m.code;
      this.params[fieldName] = name;
      this.fieldErrors[fieldName] = '';
      this.$nextTick(() => lucide.createIcons());
    },

    /** 切换分组折叠 */
    toggleSection(group) {
      this.sectionCollapsed[group] = !this.sectionCollapsed[group];
    },

    /** 应用场景模板 */
    applyScene(sc) {
      if (!sc) return;
      this.params = {};
      this.currentFields.forEach(f => { this.params[f.name] = ''; });
      this.params = window.SmartPresets.applyScene(sc, this.params);
      this.activeScene = sc.key;
      this.fieldErrors = {};
      this.result = null;
      this.$nextTick(() => { lucide.createIcons(); Toast.success('已应用「' + sc.label + '」场景参数'); });
    },

    /** 快选 chips 点击 */
    pickQuick(name, value) {
      this.params[name] = String(value);
      this.fieldErrors[name] = '';
    },

    async loadTypes() {
      try {
        const data = await API.get('/api/calc/types');
        const all = this._asArray(data);
        // 仅展示端子工具箱聚焦的类型（与 TOOLBOX_FIELD_MAP 对齐）
        const supported = Object.keys(TOOLBOX_FIELD_MAP);
        this.calcTypes = all.filter(t => {
          const key = t.key || t.id || t.value;
          return supported.includes(key);
        });
        // 若后端未返回任何匹配项，使用本地 fallback
        if (this.calcTypes.length === 0) {
          this.calcTypes = supported.map(k => ({ key: k, label: this._typeLabel(k) }));
        }
      } catch (e) {
        // 完全失败时使用本地 fallback
        this.calcTypes = Object.keys(TOOLBOX_FIELD_MAP).map(k => ({
          key: k, label: this._typeLabel(k)
        }));
      }
    },

    _typeLabel(key) {
      const map = {
        punch_force: '冲裁力', bending_force: '弯曲力',
        springback: '回弹预测', bend_unfold: '折弯展开', die_life: '模具寿命'
      };
      return map[key] || key;
    },

    async loadHistory() {
      try {
        const data = await API.get('/api/calc/history', { limit: 20 });
        this.history = this._asArray(data);
      } catch (e) { this.history = []; }
    },

    selectType(key) {
      this.currentType = key;
      // 刷新字段配置 + 分组 + 场景列表（避免 getter 返回新数组）
      this._refreshFields();
      this._refreshScenes();
      // 切换类型时刷新最近使用 + 清空相似历史
      this._refreshRecent();
      this.similarHistory = [];
      this.params = {};
      this.fieldErrors = {};
      this.result = null;
      this.activeScene = '';
      this.currentFields.forEach(f => { this.params[f.name] = ''; });
      this.$nextTick(() => lucide.createIcons());
    },

    toolIcon(key) { return TOOLBOX_ICONS[key] || 'calculator'; },
    toolDesc(key) { return TOOLBOX_DESCS[key] || '工程计算工具'; },

    async validateField(name) {
      const val = this.params[name];
      if (val === '' || val === null || val === undefined) return;
      try {
        const res = await API.post('/api/calc/validate-value', {
          calc_type: this.currentType, field: name, value: parseFloat(val)
        });
        if (res && res.valid === false) {
          this.fieldErrors[name] = res.message || '数值超出范围';
        } else {
          this.fieldErrors[name] = '';
        }
      } catch (e) { /* 静默 */ }
    },

    async calculate() {
      if (!this.currentType) { Toast.warning('请选择计算类型'); return; }
      const required = this.currentFields.filter(f => f.required !== false);
      for (const f of required) {
        if (this.params[f.name] === '' || this.params[f.name] === undefined) {
          Toast.warning(f.label + ' 不能为空'); return;
        }
      }
      this.calculating = true;
      this.result = null;
      try {
        const numParams = {};
        Object.entries(this.params).forEach(([k, v]) => {
          if (v !== '' && v !== null) {
            const n = parseFloat(v);
            numParams[k] = isNaN(n) ? v : n;
          }
        });

        if (numParams.material) {
          try {
            await API.post('/api/calc/validate-material', { material: numParams.material });
          } catch (e) { Toast.warning('材料校验未通过'); }
        }

        this.result = await API.post('/api/calc/calculate', {
          calc_type: this.currentType, params: numParams
        });

        try {
          await API.post('/api/calc/history', {
            calc_type: this.currentType,
            params: numParams,
            result: this.result
          });
          await this.loadHistory();
        } catch (e) { /* 历史保存失败不影响主流程 */ }

        // 记录到本地 SmartHistory(按 pageKey + currentType 分桶)
        if (window.SmartHistory) {
          SmartHistory.record('terminal_toolbox', numParams, this.currentType, { source: 'calc' });
          this._refreshRecent();
        }
        // 计算完成后拉取相似历史
        this.loadSimilarHistory(numParams);

        Toast.success('计算完成');
        this.$nextTick(() => lucide.createIcons());
      } catch (e) { console.error('计算失败:', e); }
      finally { this.calculating = false; }
    },

    /* ============ 智能化方法 ============ */

    /** 智能推荐参数:调后端 /api/smart/recommend-params 合并历史+手册推荐值 */
    async recommendParams() {
      if (!this.currentType) { Toast.warning('请先选择计算类型'); return; }
      this.recommending = true;
      try {
        const data = await API.get('/api/smart/recommend-params', {
          page: 'terminal_toolbox',
          calc_type: this.currentType,
          current: JSON.stringify(this.params)
        });
        const recommended = (data && data.recommended) || {};
        if (Object.keys(recommended).length === 0) {
          Toast.info('暂无推荐数据');
          return;
        }
        // 仅回填当前字段中存在的 key,且不覆盖 _hint 等元数据字段
        const fieldNames = new Set(this.currentFields.map(f => f.name));
        Object.entries(recommended).forEach(([k, v]) => {
          if (fieldNames.has(k) && v !== undefined && v !== null && typeof v !== 'object') {
            this.params[k] = String(v);
            this.fieldErrors[k] = '';
          }
        });
        const hint = recommended._hint || (data && data.source === 'history' ? '已套用上次历史参数' : '已填入推荐参数');
        Toast.success(hint);
        this.$nextTick(() => lucide.createIcons());
      } catch (e) {
        console.error('智能推荐失败:', e);
        Toast.error('智能推荐失败');
      } finally { this.recommending = false; }
    },

    /** 拉取相似历史记录:计算完成后调用,基于当前参数查找相似的历史计算 */
    async loadSimilarHistory(params) {
      if (!this.currentType) { this.similarHistory = []; return; }
      try {
        const data = await API.get('/api/smart/similar-history', {
          page: 'terminal_toolbox',
          calc_type: this.currentType,
          params: JSON.stringify(params || this.params),
          limit: 3
        });
        this.similarHistory = (data && Array.isArray(data.items)) ? data.items : [];
      } catch (e) {
        this.similarHistory = [];
      }
    },

    /** 点击相似历史项:回填参数并加载结果 */
    applySimilar(h) {
      if (!h || !h.params) return;
      if (h.calc_type && h.calc_type !== this.currentType) {
        this.selectType(h.calc_type);
      }
      this.params = {};
      this.currentFields.forEach(f => { this.params[f.name] = ''; });
      Object.entries(h.params).forEach(([k, v]) => {
        if (this.currentFields.some(f => f.name === k)) {
          this.params[k] = String(v);
        }
      });
      if (h.results) this.result = h.results;
      this.fieldErrors = {};
      this.$nextTick(() => { lucide.createIcons(); Toast.info('已套用相似历史参数'); });
    },

    /** 点击最近使用芯片:回填历史参数 */
    applyRecent(h) {
      if (!h || !h.params) return;
      this.params = {};
      this.currentFields.forEach(f => { this.params[f.name] = ''; });
      Object.entries(h.params).forEach(([k, v]) => {
        if (this.currentFields.some(f => f.name === k)) {
          this.params[k] = String(v);
        }
      });
      this.fieldErrors = {};
      this.result = null;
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

    /** AI 智能分析:携带当前端子参数跳转 AI 聊天页 */
    aiAnalyze() {
      if (!this.currentType) { Toast.warning('请先选择计算类型'); return; }
      if (window.SmartAIButton) {
        SmartAIButton.open(
          'terminal_toolbox',
          this.params,
          this.currentType,
          '请基于以下端子参数给出工艺建议'
        );
        Toast.info('已携带参数跳转 AI 分析');
      } else {
        Toast.warning('AI 模块未加载');
      }
    },

    resetForm() {
      this.params = {};
      this.fieldErrors = {};
      this.result = null;
      this.activeScene = '';
      this.currentFields.forEach(f => { this.params[f.name] = ''; });
    },

    applyHistory(h) {
      if (h.calc_type) this.currentType = h.calc_type;
      if (h.params && typeof h.params === 'object') {
        this.params = {};
        Object.entries(h.params).forEach(([k, v]) => { this.params[k] = String(v); });
      }
      if (h.result) this.result = h.result;
      Toast.success('已加载历史记录');
      this.$nextTick(() => lucide.createIcons());
    },

    copyResult() {
      navigator.clipboard.writeText(JSON.stringify(this.result, null, 2))
        .then(() => Toast.success('已复制')).catch(() => Toast.error('复制失败'));
    },

    resultLabel(key) {
      const map = { force: '冲压力', punch_force: '冲裁力', bending_force: '弯曲力',
        bend_unfold: '展开长度', unfolded_length: '展开长度',
        springback: '回弹量', springback_angle: '回弹角',
        die_life: '模具寿命', weight: '重量', area: '面积',
        main_result: '主结果', auxiliary: '辅助结果' };
      const k = String(key);
      return map[k] || k.replace(/_/g, ' ');
    },
    formatResult(value) {
      if (typeof value === 'number') return App.formatNumber(value, 4);
      if (Array.isArray(value)) return value.length + ' 项';
      if (typeof value === 'object' && value !== null) return App.formatDisplayValue(value);
      return String(value ?? '');
    },
    formatTime(t) { return t ? App.formatRelativeTime(t) : ''; },

    _asArray(resp) {
      if (Array.isArray(resp)) return resp;
      if (resp && Array.isArray(resp.items)) return resp.items;
      if (resp && Array.isArray(resp.data)) return resp.data;
      return [];
    }
  };
}
window.terminalToolboxPage = terminalToolboxPage;
