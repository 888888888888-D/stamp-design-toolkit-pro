/* stamping_expert 页面 —— 调用 API:
   GET  /api/calc/types
   POST /api/calc/calculate
   POST /api/ai/suggest-design
   GET  /api/material/unified  */

const EXPERT_CALC_FIELDS = {
  punch_force: [
    { name: 'thickness', label: '料厚', unit: 'mm', placeholder: '1.0', quickpick: window.SMART_THICKNESS || [] },
    { name: 'perimeter', label: '冲裁周长', unit: 'mm', placeholder: '120' },
    { name: 'shear_strength', label: '抗剪强度', unit: 'MPa', placeholder: '320', linked: true }
  ],
  bending_force: [
    { name: 'thickness', label: '料厚', unit: 'mm', placeholder: '1.0', quickpick: window.SMART_THICKNESS || [] },
    { name: 'width', label: '弯曲宽度', unit: 'mm', placeholder: '50' },
    { name: 'bend_length', label: '弯曲线长', unit: 'mm', placeholder: '40' },
    { name: 'tensile_strength', label: '抗拉强度', unit: 'MPa', placeholder: '420', linked: true }
  ],
  // 折弯展开 —— 后端 calculate() 特殊分支 _calc_bend_unfold
  bend_unfold: [
    { name: 'thickness', label: '料厚', unit: 'mm', placeholder: '1.0', quickpick: window.SMART_THICKNESS || [] },
    { name: 'bend_radius', label: '内弯曲半径', unit: 'mm', placeholder: '1.0' },
    { name: 'bend_angle', label: '弯曲角度', unit: '°', placeholder: '90', quickpick: window.SMART_ANGLES || [] },
    { name: 'bend_length', label: '直边1长度', unit: 'mm', placeholder: '50' },
    { name: 'material', label: '材料牌号', placeholder: 'SPCC', linked: true }
  ],
  // 模具寿命 —— 后端 calculate() 特殊分支 _calc_die_life
  die_life: [
    { name: 'die_material', label: '模具材料', options: [
      { value: 'Cr12MoV', label: 'Cr12MoV · 国标冷作钢' },
      { value: 'SKD11',   label: 'SKD11 · 日标冷作钢' },
      { value: 'DC53',    label: 'DC53 · SKD11 改进型' },
      { value: 'SKH51',   label: 'SKH51 · 高速钢' },
      { value: 'ASP-60',  label: 'ASP-60 · 粉末高速钢' },
      { value: 'YG15',    label: 'YG15 · 硬质合金' }
    ], required: true },
    { name: 'sheet_material', label: '被冲材料', placeholder: 'SPCC', linked: true },
    { name: 'thickness', label: '料厚', unit: 'mm', placeholder: '1.0', quickpick: window.SMART_THICKNESS || [] },
    { name: 'speed', label: '冲压速度', unit: '次/分', placeholder: '30' },
    { name: 'die_type', label: '模具类型', options: [
      { value: 'blanking', label: '冲裁模' },
      { value: 'forming',  label: '成形模' }
    ], required: true }
  ]
};

function stampingExpertPage() {
  return {
    calcTypes: [],
    calcType: '',
    materials: [],
    materialKeyword: '',
    params: { material: '' },
    result: null,
    aiSuggestion: '',
    suggestions: [],
    loading: false,
    activeScene: '',
    materialLinked: false,
    sectionCollapsed: { basic: false, process: true, advanced: true },

    /* ===== 静态字段（避免 getter 每次返回新数组导致 Alpine x-for anchor 丢失）===== */
    currentFields: [],
    basicFields: [],
    processFields: [],
    scenes: [],
    calcTypeOptions: [],

    /* ===== 智能化扩展状态 ===== */
    recentList: [],           // 最近使用历史（本地 SmartHistory，按 calcType 分桶）
    similarHistory: [],       // 相似历史记录（后端 /api/smart/similar-history）
    recommendLoading: false,  // 智能推荐加载中
    invalidFields: {},        // 数值字段校验错误信息 { fieldName: '错误提示' }

    /* ===== 修模决策树状态（P0 优化项）===== */
    defectList: [],           // 全部缺陷列表（来自 /api/smart/mold-defects）
    defectCategories: [],     // 缺陷分类聚合 [{name, icon, count, severity}]
    defectKeyword: '',        // 缺陷搜索关键字
    filteredDefects: [],      // 当前过滤后的缺陷列表
    selectedDefect: null,     // 当前选中的缺陷详情（来自 /api/smart/mold-defect-detail）
    activeCategory: '',       // 当前选中的分类（空表示全部）
    repairTreeCollapsed: true,   // 决策树卡片折叠状态（默认收起，聚焦主分析流程）
    _defectDetailCache: {},   // 缺陷详情缓存 {name: detail}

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
      await Promise.all([this.loadCalcTypes(), this.loadMaterials(), this.loadDefects()]);
      // 初始化场景列表（首次加载）
      this._refreshScenes();
      // 初始化最近使用列表（本地 SmartHistory）
      this._refreshRecent();
    },

    /* ============================================================
     * 修模决策树方法（P0 优化项）
     * ============================================================ */

    /** 加载修模缺陷知识库 */
    async loadDefects() {
      try {
        const data = await API.get('/api/smart/mold-defects', {});
        const items = (data && data.items) || [];
        this.defectList = items;
        // 聚合分类
        const groupMap = {};
        items.forEach(d => {
          if (!groupMap[d.category]) {
            groupMap[d.category] = { name: d.category, icon: d.category_icon, count: 0, severity: 'low' };
          }
          groupMap[d.category].count += 1;
        });
        // 推断分类严重度
        const _CAT_SEVERITY = {
          '模具损坏': 'critical', '冲裁缺陷': 'high', '弯曲缺陷': 'high',
          '拉伸缺陷': 'high', '翻边缺陷': 'medium', '精度缺陷': 'medium', '表面缺陷': 'low'
        };
        Object.values(groupMap).forEach(g => { g.severity = _CAT_SEVERITY[g.name] || 'low'; });
        // 按"全部" + 7 大类排序
        const _CAT_ORDER = ['模具损坏', '冲裁缺陷', '弯曲缺陷', '拉伸缺陷', '翻边缺陷', '精度缺陷', '表面缺陷'];
        this.defectCategories = Object.values(groupMap).sort((a, b) => {
          const ai = _CAT_ORDER.indexOf(a.name);
          const bi = _CAT_ORDER.indexOf(b.name);
          return (ai < 0 ? 99 : ai) - (bi < 0 ? 99 : bi);
        });
        // 默认显示全部
        this.activeCategory = '';
        this.filteredDefects = items.slice();
      } catch (e) {
        console.error('加载缺陷知识库失败:', e);
        this.defectList = [];
        this.defectCategories = [];
        this.filteredDefects = [];
      }
      this.$nextTick(() => lucide.createIcons());
    },

    /** 按关键字过滤缺陷列表 */
    filterDefects() {
      let list = this.defectList;
      if (this.activeCategory) {
        list = list.filter(d => d.category === this.activeCategory);
      }
      if (this.defectKeyword) {
        const kw = this.defectKeyword.toLowerCase();
        list = list.filter(d => String(d.name || '').toLowerCase().includes(kw));
      }
      this.filteredDefects = list;
      this.$nextTick(() => lucide.createIcons());
    },

    /** 选择分类：点击同一分类再次取消 */
    selectCategory(name) {
      this.activeCategory = (this.activeCategory === name) ? '' : name;
      this.filterDefects();
    },

    /** 选中某个缺陷，加载详情 */
    async selectDefect(d) {
      if (!d || !d.name) return;
      // 命中缓存直接展示
      if (this._defectDetailCache[d.name]) {
        this.selectedDefect = this._defectDetailCache[d.name];
        this.$nextTick(() => lucide.createIcons());
        return;
      }
      try {
        const detail = await API.get('/api/smart/mold-defect-detail', { name: d.name });
        if (detail && detail.name) {
          this._defectDetailCache[d.name] = detail;
          this.selectedDefect = detail;
        } else {
          Toast.warning('未找到缺陷详情');
        }
      } catch (e) {
        console.error('加载缺陷详情失败:', e);
        Toast.error('加载缺陷详情失败');
      }
      this.$nextTick(() => lucide.createIcons());
    },

    /** 复制当前缺陷的诊断信息到剪贴板 */
    copyDefectDetail() {
      if (!this.selectedDefect) return;
      const d = this.selectedDefect;
      let text = `【${d.name}】(${d.category} · 严重度: ${d.severity})\n\n`;
      text += `■ 可能原因:\n` + (d.causes || []).map((c, i) => `  ${i + 1}. ${c}`).join('\n') + '\n\n';
      text += `■ 解决方案:\n` + (d.solutions || []).map((s, i) => `  ${i + 1}. ${s}`).join('\n') + '\n\n';
      text += `■ 修模步骤:\n` + (d.repair_steps || []).map(s => `  ${s.step}. ${s.title} - ${s.desc}`).join('\n');
      navigator.clipboard.writeText(text).then(() => Toast.success('已复制诊断信息')).catch(() => Toast.error('复制失败'));
    },

    /** 跳转到对应计算类型：填入 calcType 并滚动到计算区 */
    goToCalculation(calcType) {
      if (!calcType) return;
      this.calcType = calcType;
      this.onTypeChange();
      this._refreshScenes();
      this._refreshRecent();
      Toast.info('已切换到「' + this.calcTypeLabel(calcType) + '」计算');
      this.$nextTick(() => {
        lucide.createIcons();
        // 滚动到计算区
        const el = document.querySelector('.expert-layout');
        if (el) el.scrollIntoView({ behavior: 'smooth', block: 'start' });
      });
    },

    /** 计算类型中文名（用于决策树"前往计算"按钮） */
    calcTypeLabel(key) {
      const map = {
        punch_force: '冲裁力', bending_force: '弯曲力', draw_force: '拉伸力',
        springback: '回弹预测', punch_strength: '凸模强度',
        guide_clearance: '导柱间隙', stripper_thickness: '卸料板厚度',
        flange_force: '翻边力', die_life: '模具寿命'
      };
      return map[key] || key || '计算';
    },

    /** 计算类型卡片选择 */
    pickCalcType(value) {
      this.calcType = value;
      this.onTypeChange();
      // 切换类型后刷新场景列表、字段分组和最近使用
      this._refreshScenes();
      this._refreshRecent();
      this.$nextTick(() => lucide.createIcons());
    },

    /** 刷新当前计算类型对应的场景列表（依赖 calcType） */
    _refreshScenes() {
      this.scenes = window.SmartPresets ? (window.SmartPresets.getScenes('stamping_expert', this.calcType) || []) : [];
    },

    /** 材料卡片选择（带联动回填） */
    pickMaterial(m) {
      const name = m.name || m.code;
      this.params.material = name;
      this.onMaterialChange();
      this.$nextTick(() => lucide.createIcons());
    },

    _typeIcon(key) {
      const map = {
        punch_force: 'hammer', bending_force: 'git-commit-vertical',
        bend_unfold: 'expand', die_life: 'activity'
      };
      return map[key] || 'calculator';
    },

    _typeDesc(key) {
      const map = {
        punch_force: '冲裁工序力计算',
        bending_force: 'V/U 型弯曲力',
        bend_unfold: '弯曲件展开长度',
        die_life: '模具寿命预测'
      };
      return map[key] || '';
    },

    /** 切换分组折叠 */
    toggleSection(group) {
      this.sectionCollapsed[group] = !this.sectionCollapsed[group];
    },

    /** 应用场景模板:一键填入典型参数组合 */
    applyScene(sc) {
      if (!sc) return;
      this.params = window.SmartPresets.applyScene(sc, this.params);
      this.activeScene = sc.key;
      this.materialLinked = false;
      // 若场景含材料,触发联动回填强度
      if (sc.params && sc.params.material) this._linkMaterial(sc.params.material);
      this.result = null;
      this.$nextTick(() => { lucide.createIcons(); Toast.success('已应用「' + sc.label + '」场景参数'); });
    },

    /** 顶层材料下拉变更:联动回填抗剪/抗拉强度 */
    onMaterialChange() {
      this.materialLinked = false;
      if (this.params.material) this._linkMaterial(this.params.material);
    },

    _linkMaterial(name) {
      if (!window.SmartPresets) return;
      const fill = SmartPresets.getMaterialFill(name);
      let linkedAny = false;
      this.currentFields.forEach(f => {
        if (f.linked && fill[f.name] !== undefined) {
          this.params[f.name] = fill[f.name];
          linkedAny = true;
        }
      });
      this.materialLinked = linkedAny;
    },

    /** 快选 chips 点击:填入字段值 */
    pickQuick(name, value) {
      this.params[name] = String(value);
      if (name === 'material') this._linkMaterial(String(value));
    },

    async loadCalcTypes() {
      try {
        const data = await API.get('/api/calc/types');
        this.calcTypes = this._asArray(data);
      } catch (e) { this.calcTypes = []; }
      // 刷新 calcTypeOptions（依赖 calcTypes，避免 getter 每次返回新数组）
      this._refreshCalcTypeOptions();
    },

    /** 刷新计算类型卡片选项（依赖 calcTypes） */
    _refreshCalcTypeOptions() {
      this.calcTypeOptions = this.calcTypes.map(t => ({
        value: t.key || t.id,
        label: t.label || t.name || t.title,
        icon: t.icon || this._typeIcon(t.key || t.id),
        desc: t.desc || this._typeDesc(t.key || t.id)
      }));
    },

    /** 刷新当前 calcType 对应的字段配置 + 分组 */
    _refreshFields() {
      const fields = EXPERT_CALC_FIELDS[this.calcType] || [];
      this.currentFields = fields;
      this.basicFields = fields.filter(f => !f.linked && !f.options);
      this.processFields = fields.filter(f => f.options || f.linked);
    },

    async loadMaterials() {
      try {
        // 复用 SmartPresets 缓存，避免重复请求 /api/material/unified
        if (window.SmartPresets) {
          await SmartPresets.loadMaterials();
          this.materials = SmartPresets._materialsCache || [];
          return;
        }
        const data = await API.get('/api/material/unified');
        this.materials = this._asArray(data);
      } catch (e) { this.materials = []; }
    },

    onTypeChange() {
      // 刷新当前类型对应的字段配置 + 分组（避免 getter 返回新数组）
      this._refreshFields();
      this.params = { material: this.params.material };
      this.currentFields.forEach(f => { this.params[f.name] = ''; });
      this.result = null;
      this.activeScene = '';
      this.materialLinked = false;
    },

    resetForm() {
      this.calcType = '';
      this.params = { material: '' };
      this.result = null;
      this.aiSuggestion = '';
      this.suggestions = [];
      this.activeScene = '';
      this.materialLinked = false;
      // 清空智能化扩展状态（保留 recentList 为持久历史，按当前 calcType 刷新）
      this.similarHistory = [];
      this.invalidFields = {};
      this._refreshRecent();
    },

    async runExpert() {
      if (!this.calcType) { Toast.warning('请选择计算类型'); return; }
      this.loading = true;
      try {
        const numParams = {};
        Object.entries(this.params).forEach(([k, v]) => {
          if (v !== '' && v !== null) {
            const n = parseFloat(v);
            numParams[k] = isNaN(n) ? v : n;
          }
        });

        const [calcRes, aiRes] = await Promise.all([
          API.post('/api/calc/calculate', { calc_type: this.calcType, params: numParams }).catch(() => null),
          API.post('/api/ai/suggest-design', { calc_type: this.calcType, params: numParams }).catch(() => null)
        ]);

        this.result = calcRes;
        this.aiSuggestion = this._extractSuggestion(aiRes);

        if (aiRes && Array.isArray(aiRes.suggestions)) {
          this.suggestions = aiRes.suggestions;
        } else if (aiRes && Array.isArray(aiRes.alternatives)) {
          this.suggestions = aiRes.alternatives;
        } else {
          this.suggestions = [];
        }

        Toast.success('专家分析完成');
        // 记录本次计算参数到 SmartHistory，并刷新最近使用 + 加载相似历史
        if (window.SmartHistory) {
          SmartHistory.record('stamping_expert', this.params, this.calcType, { source: 'calc' });
        }
        this._refreshRecent();
        this.loadSimilarHistory();
        this.$nextTick(() => lucide.createIcons());
      } catch (e) { console.error('专家分析失败:', e); }
      finally { this.loading = false; }
    },

    _extractSuggestion(res) {
      if (!res) return '';
      if (typeof res === 'string') return res;
      if (res.suggestion) return res.suggestion;
      if (res.advice) return res.advice;
      if (res.recommendation) return res.recommendation;
      if (res.content) return res.content;
      return App.formatDisplayValue(res);
    },

    renderSuggestion() {
      if (!this.aiSuggestion) return '';
      let html;
      if (window.marked) {
        try { html = window.marked.parse(this.aiSuggestion); }
        catch (e) { html = this.aiSuggestion; }
      } else {
        html = String(this.aiSuggestion).replace(/\n/g, '<br>');
      }
      // XSS 防御：marked 输出经 DOMPurify 消毒
      return App.sanitizeHtml(html);
    },

    copySuggestion() {
      navigator.clipboard.writeText(this.aiSuggestion || '')
        .then(() => Toast.success('已复制')).catch(() => Toast.error('复制失败'));
    },

    applySuggestion(s) {
      const text = typeof s === 'string' ? s : App.formatDisplayValue(s);
      this.aiSuggestion = text;
      Toast.success('已采用该方案');
    },

    resultLabel(key) {
      const map = { force: '冲压力', punch_force: '冲裁力', bending_force: '弯曲力',
        bend_unfold: '展开长度', unfolded_length: '展开长度', die_life: '模具寿命',
        utilization: '材料利用率', springback: '回弹量', thickness: '料厚',
        perimeter: '周长', weight: '重量', area: '面积', cost: '成本',
        draw_ratio: '拉伸比', k_factor: '系数 K',
        main_result: '主结果', auxiliary: '辅助结果' };
      const k = String(key);
      return map[k] || (window.PARAM_LABELS && PARAM_LABELS[k]) || k;
    },
    formatResult(value) {
      if (typeof value === 'number') return App.formatNumber(value, 4);
      if (Array.isArray(value)) return value.length + ' 项';
      if (typeof value === 'object' && value !== null) {
        // 对象值展开为「键: 值」列表，避免显示原始 JSON
        return Object.entries(value).map(([k, v]) =>
          `${k}: ${typeof v === 'number' ? App.formatNumber(v, 4) : String(v ?? '')}`
        ).join('，');
      }
      return String(value ?? '');
    },

    /* ============================================================
     * 智能化扩展方法：最近使用 / 智能推荐 / 相似历史 / AI 分析 / 字段校验
     * ============================================================ */

    /** 刷新最近使用列表（从本地 SmartHistory 读取，按 calcType 分桶） */
    _refreshRecent() {
      if (window.SmartHistory) SmartHistory.refreshInto(this, 'stamping_expert', this.calcType, 5);
      else this.recentList = [];
      this.$nextTick(() => lucide.createIcons());
    },

    /** 点击最近使用芯片：回填历史参数 */
    applyRecent(h) {
      if (!h || !h.params) return;
      this.params = Object.assign({}, this.params, h.params);
      this.materialLinked = false;
      // 若历史项含材料，触发联动回填强度
      if (this.params.material) this._linkMaterial(String(this.params.material));
      this.result = null;
      this.invalidFields = {};
      this.$nextTick(() => { lucide.createIcons(); Toast.info('已回填历史参数'); });
    },

    /** 历史项时间格式化（委托 SmartHistory.formatTime） */
    formatHistoryTime(ts) {
      return window.SmartHistory ? SmartHistory.formatTime(ts) : '';
    },

    /** 历史项参数摘要（委托 SmartHistory.summarize） */
    summarizeHistory(params) {
      return window.SmartHistory ? SmartHistory.summarize(params) : '';
    },

    /** 智能推荐：调用后端基于历史+手册推荐参数 */
    async smartRecommend() {
      if (!this.calcType) { Toast.warning('请先选择计算类型'); return; }
      this.recommendLoading = true;
      try {
        const data = await API.get('/api/smart/recommend-params', {
          page: 'stamping_expert',
          calc_type: this.calcType,
          current: JSON.stringify(this.params)
        });
        // 兼容多种返回结构：{params:{...}} / {recommend:{...}} / 直接对象
        const rec = (data && (data.params || data.recommend)) || (data && typeof data === 'object' ? data : {});
        let count = 0;
        Object.entries(rec).forEach(([k, v]) => {
          if (v !== null && v !== undefined && v !== '' && k in this.params) {
            this.params[k] = String(v);
            count++;
          }
        });
        if (count > 0) {
          Toast.success('已填入 ' + count + ' 项推荐参数');
          // 推荐若含材料，触发联动回填
          if (this.params.material) this._linkMaterial(String(this.params.material));
          // 推荐后重新校验，清掉旧错误
          this.invalidFields = {};
        } else {
          Toast.info('暂无可用推荐参数');
        }
        this.$nextTick(() => lucide.createIcons());
      } catch (e) {
        console.error('智能推荐失败:', e);
        Toast.error('智能推荐失败');
      } finally { this.recommendLoading = false; }
    },

    /** 加载相似历史记录（计算完成后调用） */
    async loadSimilarHistory() {
      if (!this.calcType) { this.similarHistory = []; return; }
      try {
        const data = await API.get('/api/smart/similar-history', {
          page: 'stamping_expert',
          calc_type: this.calcType,
          params: JSON.stringify(this.params),
          limit: 3
        });
        if (Array.isArray(data)) this.similarHistory = data;
        else if (data && Array.isArray(data.items)) this.similarHistory = data.items;
        else if (data && Array.isArray(data.data)) this.similarHistory = data.data;
        else this.similarHistory = [];
      } catch (e) { this.similarHistory = []; }
    },

    /** 点击相似历史项：回填参数 */
    applySimilar(h) {
      if (!h || !h.params) return;
      this.params = Object.assign({}, this.params, h.params);
      this.materialLinked = false;
      if (this.params.material) this._linkMaterial(String(this.params.material));
      this.invalidFields = {};
      this.$nextTick(() => { lucide.createIcons(); Toast.info('已回填相似历史参数'); });
    },

    /** AI 智能分析：携带当前冲压参数跳转 AI 聊天页 */
    aiAnalyze() {
      if (window.SmartAIButton) {
        SmartAIButton.open(
          'stamping_expert',
          this.params,
          this.calcType,
          '请基于以下冲压参数给出设计建议'
        );
        Toast.info('已携带参数跳转 AI 分析');
      } else {
        Toast.warning('AI 模块未加载');
      }
    },

    /* ===== 数值输入校验 ===== */

    /** 判断字段是否为数值输入（有 unit 且非下拉枚举） */
    isNumericField(field) {
      return !!(field && field.unit && !field.options);
    },

    /** 校验单个数值字段：返回错误信息（空串表示通过，空值不校验） */
    fieldInvalidTip(field) {
      if (!this.isNumericField(field)) return '';
      const v = this.params[field.name];
      if (v === '' || v === null || v === undefined) return '';
      const n = parseFloat(v);
      if (isNaN(n)) return '请输入有效数字';
      if (n < 0) return '数值不能为负';
      return '';
    },

    /** @input 触发：更新字段校验状态 */
    validateField(field) {
      const tip = this.fieldInvalidTip(field);
      if (tip) this.invalidFields[field.name] = tip;
      else delete this.invalidFields[field.name];
    },

    /** 字段是否校验失败（用于 is-invalid class 绑定） */
    isFieldInvalid(field) {
      return !!this.invalidFields[field.name];
    },

    _asArray(resp) {
      if (Array.isArray(resp)) return resp;
      if (resp && Array.isArray(resp.items)) return resp.items;
      if (resp && Array.isArray(resp.data)) return resp.data;
      return [];
    }
  };
}
window.stampingExpertPage = stampingExpertPage;
