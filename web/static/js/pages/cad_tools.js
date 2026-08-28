/* cad_tools 页面 —— 智能化改造版
 * 调用 API:
 *   POST /api/cad/auto-draw
 *   POST /api/cad/punch-die
 *   POST /api/cad/mold-base
 *   POST /api/cad/nitrogen-spring
 *   POST /api/cad/3d/verify
 *   POST /api/cad/3d/load
 * 智能化扩展:
 *   - 场景模板栏(冲裁模/弯曲模/级进模排样/装配检查,联动过滤推荐工具)
 *   - 推荐工具卡片(来自 SMART_CAD_TOOLS,按场景 stage 过滤)
 *   - 工具选择卡片化(radio-card-group 替代原 tab-bar)
 *   - 最近使用历史(本地缓存,一键回填参数)
 *   - AI 浮动按钮(携带场景上下文进入 AI 聊天)
 */

function cadToolsPage() {
  return {
    currentTool: 'auto_draw',
    outputPath: '',
    params: {},
    result: null,
    loading: false,
    tools: [
      { key: 'auto_draw', label: '自动绘图', icon: 'pen-tool', endpoint: '/api/cad/auto-draw', needsOutput: true,
        fields: [
          { name: 'drawing_type', label: '图纸类型', placeholder: 'punch/die/assembly' },
          { name: 'width', label: '宽度', unit: 'mm', placeholder: '100' },
          { name: 'height', label: '高度', unit: 'mm', placeholder: '80' }
        ] },
      { key: 'punch_die', label: '冲模生成', icon: 'hammer', endpoint: '/api/cad/punch-die', needsOutput: false,
        fields: [
          { name: 'material', label: '材料', placeholder: 'SPCC' },
          { name: 'thickness', label: '料厚', unit: 'mm', placeholder: '1.0' },
          { name: 'force', label: '冲压力', unit: 'kN', placeholder: '50' }
        ] },
      { key: 'mold_base', label: '模架选型', icon: 'box', endpoint: '/api/cad/mold-base', needsOutput: false,
        fields: [
          { name: 'width', label: '模架宽度', unit: 'mm', placeholder: '200' },
          { name: 'length', label: '模架长度', unit: 'mm', placeholder: '300' },
          { name: 'type', label: '类型', placeholder: 'four-post' }
        ] },
      { key: 'nitrogen_spring', label: '氮气弹簧', icon: 'cylinder', endpoint: '/api/cad/nitrogen-spring', needsOutput: false,
        fields: [
          { name: 'force', label: '需求力', unit: 'kN', placeholder: '20' },
          { name: 'stroke', label: '行程', unit: 'mm', placeholder: '50' },
          { name: 'count', label: '数量', placeholder: '4' }
        ] },
      { key: '3d_verify', label: '3D 验证', icon: 'box', endpoint: '/api/cad/3d/verify', needsOutput: false,
        fields: [
          { name: 'model_path', label: '模型路径', placeholder: 'C:/path/to/model.step' }
        ] },
      { key: '3d_load', label: '3D 加载', icon: 'upload', endpoint: '/api/cad/3d/load', needsOutput: false,
        fields: [
          { name: 'model_path', label: '模型路径', placeholder: 'C:/path/to/model.step' }
        ] }
    ],

    /* ===== 静态字段（避免 getter 每次返回新数组导致 Alpine x-for anchor 丢失）===== */
    currentFields: [],
    needsOutputPath: false,

    /* ===== 智能化扩展字段 ===== */
    scenes: [],                // SMART_SCENES.cad_tools 场景列表
    smartTools: [],            // SMART_CAD_TOOLS 全量推荐工具
    recommendTools: [],        // 按场景过滤后的推荐工具列表
    activeScene: '',           // 当前应用场景 key
    sceneLabel: '',            // 当前应用场景文案
    recommendActive: '',       // 当前高亮的推荐工具 value
    recentList: [],            // 最近使用历史(来自 SmartHistory)

    /** 当前执行工具的 label(用于标题展示) */
    get currentToolLabel() {
      const t = this.tools.find(x => x.key === this.currentTool);
      return t ? t.label : '';
    },

    /** 刷新当前工具的字段配置 + 是否需要输出路径 */
    _refreshCurrentTool() {
      const t = this.tools.find(x => x.key === this.currentTool);
      this.currentFields = t ? t.fields : [];
      this.needsOutputPath = t ? t.needsOutput : false;
    },

    init() {
      // 从全局加载场景/推荐工具静态数据
      this.scenes = window.SMART_SCENES?.cad_tools || [];
      this.smartTools = window.SMART_CAD_TOOLS || [];
      // 默认展示全部推荐工具
      this.recommendTools = [...this.smartTools];
      this._refreshCurrentTool();
      this._resetParams();
      this._refreshRecent();
    },

    selectTool(key) {
      this.currentTool = key;
      this._refreshCurrentTool();
      this._resetParams();
      this.result = null;
      this.$nextTick(() => lucide.createIcons());
    },

    _resetParams() {
      this.params = {};
      this.currentFields.forEach(f => { this.params[f.name] = ''; });
    },

    /** 重置全部（参数 + 输出路径 + 结果,但保留场景/工具选择） */
    resetAll() {
      this._resetParams();
      this.outputPath = '';
      this.result = null;
      Toast.info('已重置');
    },

    async pickOutputPath() {
      if (window.pywebview && window.pywebview.api) {
        const path = await window.pywebview.api.pick_save_path('选择输出路径', '*.dxf;*.dwg');
        if (path) this.outputPath = path;
      } else { Toast.warning('桌面 API 不可用'); }
    },

    async execute() {
      const tool = this.tools.find(x => x.key === this.currentTool);
      if (!tool) return;
      if (tool.needsOutput && !this.outputPath) { Toast.warning('请选择输出路径'); return; }
      this.loading = true;
      this.result = null;
      try {
        const numParams = {};
        Object.entries(this.params).forEach(([k, v]) => {
          if (v !== '' && v !== null) {
            const n = parseFloat(v);
            numParams[k] = (isNaN(n) || String(n) !== String(v)) ? v : n;
          }
        });
        const body = tool.needsOutput ? { params: numParams, output_path: this.outputPath } : { params: numParams };
        this.result = await API.post(tool.endpoint, body);
        Toast.success(tool.label + ' 执行完成');
        // 记录到 SmartHistory
        this._recordHistory(tool.label, numParams);
        this.$nextTick(() => lucide.createIcons());
      } catch (e) { console.error(tool.label + ' 失败:', e); }
      finally { this.loading = false; }
    },

    copyResult() {
      navigator.clipboard.writeText(JSON.stringify(this.result, null, 2))
        .then(() => Toast.success('已复制')).catch(() => Toast.error('复制失败'));
    },

    resultLabel(key) {
      const map = { path: '文件路径', ok: '状态', command: 'CAD 命令',
        model: '模型信息', vertices: '顶点数', faces: '面数',
        issues: '问题', warnings: '警告', recommendations: '建议' };
      const k = String(key);
      return map[k] || k.replace(/_/g, ' ');
    },
    formatResult(value) {
      if (typeof value === 'number') return App.formatNumber(value, 4);
      if (Array.isArray(value)) return value.length + ' 项';
      if (typeof value === 'object' && value !== null) return JSON.stringify(value);
      return String(value ?? '');
    },

    /* ============================================================
     * 智能化方法
     * ============================================================ */

    /** 应用场景模板:联动过滤推荐工具 */
    applyScene(sc) {
      if (!sc) return;
      this.activeScene = sc.key;
      this.sceneLabel = sc.label || '';
      const stage = sc.params?.stage;
      if (stage) {
        this.recommendTools = this.smartTools.filter(t => (t.stage || []).includes(stage));
      } else {
        this.recommendTools = [...this.smartTools];
      }
      this.recommendActive = '';
      this.$nextTick(() => {
        lucide.createIcons();
        Toast.success('已应用「' + sc.label + '」场景,推荐 ' + this.recommendTools.length + ' 个工具');
      });
    },

    /** 点击推荐工具卡片:高亮并提示说明 */
    pickRecommendTool(t) {
      if (!t) return;
      this.recommendActive = t.value;
      Toast.info('推荐工具: ' + t.label + ' — ' + t.desc);
      this.$nextTick(() => lucide.createIcons());
    },

    /** 问 AI 推荐工具:携带当前场景上下文进入 AI 聊天 */
    askAIRecommend() {
      if (!window.SmartAIButton) return;
      const sceneLabel = this.sceneLabel || '';
      const question = sceneLabel
        ? '我正在做' + sceneLabel + '设计,推荐合适的 CAD 工具并说明使用方法和关键参数'
        : '请推荐常用的 CAD 工具并说明使用方法和关键参数';
      SmartAIButton.open('cad_tools', {
        scene: this.activeScene,
        sceneLabel,
        currentTool: this.currentTool,
        params: { ...this.params }
      }, '', question);
    },

    /* ===== 最近使用历史 ===== */

    _recordHistory(toolLabel, numParams) {
      if (!window.SmartHistory) return;
      SmartHistory.record('cad_tools', {
        tool: this.currentTool,
        toolLabel,
        ...numParams,
        output_path: this.outputPath || ''
      });
      this._refreshRecent();
    },

    _refreshRecent() {
      if (!window.SmartHistory) { this.recentList = []; return; }
      this.recentList = SmartHistory.recent('cad_tools', '', 5);
      this.$nextTick(() => lucide.createIcons());
    },

    formatHistoryTime(ts) {
      return window.SmartHistory ? SmartHistory.formatTime(ts) : '';
    },

    /** 回填历史:切换到对应工具并填入参数 */
    refillRecent(it) {
      if (!it || !it.params) return;
      const p = it.params;
      const toolKey = p.tool;
      const t = this.tools.find(x => x.key === toolKey);
      if (!t) { Toast.info('工具 ' + (p.toolLabel || toolKey) + ' 已不可用'); return; }
      this.selectTool(toolKey);
      this.$nextTick(() => {
        // 回填参数(仅填当前工具存在的字段)
        this.currentFields.forEach(f => {
          if (p[f.name] !== undefined && p[f.name] !== null) {
            this.params[f.name] = String(p[f.name]);
          }
        });
        if (p.output_path) this.outputPath = p.output_path;
        Toast.success('已回填历史: ' + (p.toolLabel || t.label));
        lucide.createIcons();
      });
    },

    clearHistory() {
      if (!confirm('确认清空最近使用历史？')) return;
      if (window.SmartHistory) SmartHistory.clear('cad_tools');
      this._refreshRecent();
      Toast.success('历史已清空');
    }
  };
}
window.cadToolsPage = cadToolsPage;
