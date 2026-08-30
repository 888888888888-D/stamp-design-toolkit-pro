/* terminal_design 页面 —— 调用 API:
   POST /api/cad/punch-die
   POST /api/ai/analyze-drawing
   GET  /api/drawing?category=terminal
   POST /api/ai/cad-command

   智能化改造:
   - 顶部场景模板栏(5 种端子类型,SMART_SCENES.terminal_design)
   - 最近使用芯片条(SmartHistory.recent)
   - 端子类型卡片选择(SMART_TERMINAL_TYPES,替代材料 input)
   - 材料联动回填强度(SmartPresets.getMaterialFill)
   - AI 智能分析按钮(SmartAIButton.open) */

function terminalDesignPage() {
  return {
    // 参数字段(对齐后端 + 场景模板字段)
    params: {
      terminal_type: '', material: '', thickness: '', width: '',
      bend_count: '', force: '', tensile_strength: '', shear_strength: '',
      voltage: '', current: '', process_route: ''
    },
    drawings: [],
    selectedDrawing: null,
    result: null,
    aiAnalysis: '',
    cadCommand: '',
    commandIntent: '',
    generating: false,
    analyzing: false,

    // 智能化状态
    scenes: [],
    terminalTypes: [],
    processRoutes: [],
    recentList: [],
    activeScene: '',
    materialLinked: false,

    async init() {
      // 一次性从全局读取静态数据,避免 getter 每次返回新数组导致 x-for anchor 丢失
      this.scenes = (window.SMART_SCENES && window.SMART_SCENES.terminal_design) || [];
      this.terminalTypes = window.SMART_TERMINAL_TYPES || [];
      this.processRoutes = window.SMART_PROCESS_ROUTES || [];
      // 预热材料库缓存(供场景模板/卡片选择联动回填强度)
      try { if (window.SmartPresets) await SmartPresets.loadMaterials(); } catch (e) {}
      // 加载最近使用历史
      this._refreshRecent();
      // 加载图纸列表
      await this.loadDrawings();
    },

    /** 刷新最近使用列表(从 SmartHistory 读取) */
    _refreshRecent() {
      if (window.SmartHistory) SmartHistory.refreshInto(this, 'terminal_design', '', 5);
      else this.recentList = [];
      this.$nextTick(() => lucide.createIcons());
    },

    async loadDrawings() {
      try {
        const data = await API.get('/api/drawing', { category: 'terminal', limit: 50 });
        this.drawings = this._asArray(data);
      } catch (e) { this.drawings = []; }
    },

    selectDrawing(d) {
      this.selectedDrawing = d;
      this.$nextTick(() => lucide.createIcons());
    },

    /** 应用场景模板:用 SceneBarHelper 合并 params 并记录历史 */
    applyScene(sc) {
      if (!sc) return;
      this.params = window.SceneBarHelper
        ? SceneBarHelper.apply('terminal_design', sc, this.params, '')
        : SmartPresets.applyScene(sc, this.params);
      this.activeScene = sc.key;
      this.result = null;
      this.materialLinked = false;
      // 若场景含材料,触发联动回填强度
      if (sc.params && sc.params.material) this._linkMaterial(String(sc.params.material));
      this._refreshRecent();
      this.$nextTick(() => { lucide.createIcons(); Toast.success('已应用「' + sc.label + '」场景参数'); });
    },

    /** 端子类型卡片选择:设置 terminal_type,并从场景模板中查找对应材料回填 */
    pickTerminalType(t) {
      if (!t) return;
      this.params.terminal_type = t.value;
      this.activeScene = t.value;
      // 从场景模板中查找对应端子类型的典型材料
      const sc = this.scenes.find(s => s.key === t.value);
      if (sc && sc.params && sc.params.material) {
        this.params.material = String(sc.params.material);
      }
      this.onMaterialChange();
      this.$nextTick(() => lucide.createIcons());
    },

    /** 工艺路线卡片选择:设置 process_route,并联动端子类型筛选提示 */
    pickRoute(r) {
      if (!r) return;
      this.params.process_route = r.value;
      this.$nextTick(() => {
        lucide.createIcons();
        const labels = { automatic: '连绕量产', manual: '散粒手工', solder: '焊板式', inline: '对插组装' };
        Toast.success('已选择工艺路线: ' + (labels[r.value] || r.label));
      });
    },

    /** 材料变更:调用 SmartPresets.getMaterialFill 联动回填强度并合并到 params */
    onMaterialChange() {
      this.materialLinked = false;
      if (this.params.material) this._linkMaterial(this.params.material);
    },

    _linkMaterial(name) {
      if (!window.SmartPresets) return;
      const fill = SmartPresets.getMaterialFill(name);
      if (fill && Object.keys(fill).length > 0) {
        // 合并强度字段到 params(不覆盖用户已填的非空值时仍以材料库为准)
        Object.entries(fill).forEach(([k, v]) => { this.params[k] = v; });
        this.materialLinked = true;
      }
    },

    /** 点击最近使用芯片:回填参数 */
    applyRecent(h) {
      if (!h || !h.params) return;
      this.params = Object.assign({}, this._defaultParams(), h.params);
      this.activeScene = (h.meta && h.meta.sceneKey) || '';
      this.result = null;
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

    /** 重置表单到默认值 */
    resetForm() {
      this.params = this._defaultParams();
      this.result = null;
      this.aiAnalysis = '';
      this.cadCommand = '';
      this.commandIntent = '';
      this.activeScene = '';
      this.materialLinked = false;
      this.$nextTick(() => lucide.createIcons());
    },

    _defaultParams() {
      return {
        terminal_type: '', material: '', thickness: '', width: '',
        bend_count: '', force: '', tensile_strength: '', shear_strength: '',
        voltage: '', current: ''
      };
    },

    /** AI 智能分析:携带当前页面上下文跳转 AI 聊天页 */
    aiAnalyze() {
      if (window.SmartAIButton) {
        SmartAIButton.open('terminal_design', this.params, '');
        Toast.info('已携带参数跳转 AI 分析');
      } else {
        Toast.warning('AI 模块未加载');
      }
    },

    async generate() {
      if (!this.params.material || !this.params.thickness) {
        Toast.warning('请填写材料和料厚'); return;
      }
      this.generating = true;
      this.result = null;
      try {
        const numParams = {};
        Object.entries(this.params).forEach(([k, v]) => {
          if (v !== '' && v !== null && v !== undefined) {
            const n = parseFloat(v);
            numParams[k] = isNaN(n) ? v : n;
          }
        });
        if (this.selectedDrawing) numParams.drawing_id = this.selectedDrawing.id;
        this.result = await API.post('/api/cad/punch-die', { params: numParams });
        Toast.success('模具生成完成');
        // 记录参数使用到 SmartHistory
        if (window.SmartHistory) {
          SmartHistory.record('terminal_design', this.params, '', { source: 'generate' });
        }
        this._refreshRecent();
        this.$nextTick(() => lucide.createIcons());
      } catch (e) { console.error('生成失败:', e); }
      finally { this.generating = false; }
    },

    async analyzeAI() {
      if (!this.selectedDrawing) {
        Toast.warning('请先选择端子图纸'); return;
      }
      this.analyzing = true;
      this.aiAnalysis = '';
      try {
        const res = await API.post('/api/ai/analyze-drawing', { drawing_id: this.selectedDrawing.id });
        this.aiAnalysis = this._extractText(res);
        Toast.success('AI 分析完成');
        this.$nextTick(() => lucide.createIcons());
      } catch (e) { console.error('AI 分析失败:', e); }
      finally { this.analyzing = false; }
    },

    async genCommand() {
      if (!this.commandIntent) { Toast.warning('请输入命令意图'); return; }
      try {
        const res = await API.post('/api/ai/cad-command', { intent: this.commandIntent });
        this.cadCommand = (res && res.command) || (typeof res === 'string' ? res : App.formatDisplayValue(res));
        Toast.success('CAD 命令已生成');
      } catch (e) { console.error('命令生成失败:', e); }
    },

    _extractText(res) {
      if (!res) return '';
      if (typeof res === 'string') return res;
      if (res.analysis) return res.analysis;
      if (res.report) return res.report;
      if (res.content) return res.content;
      if (res.result) return typeof res.result === 'string' ? res.result : App.formatDisplayValue(res.result);
      return App.formatDisplayValue(res);
    },

    renderAI() {
      if (!this.aiAnalysis) return '';
      let html;
      if (window.marked) {
        try { html = window.marked.parse(this.aiAnalysis); }
        catch (e) { html = this.aiAnalysis; }
      } else {
        html = String(this.aiAnalysis).replace(/\n/g, '<br>');
      }
      // XSS 防御：marked 输出经 DOMPurify 消毒
      return App.sanitizeHtml(html);
    },

    copyResult() {
      navigator.clipboard.writeText(JSON.stringify(this.result, null, 2))
        .then(() => Toast.success('已复制')).catch(() => Toast.error('复制失败'));
    },

    resultLabel(key) {
      const k = String(key);
      // 优先用本页 map,其次用全局 PARAM_LABELS,未命中显示"·"避免暴露英文
      const localMap = {
        path: '文件路径', ok: '状态', command: 'CAD 命令',
        punch: '凸模', die: '凹模', clearance: '间隙', force: '冲压力',
        material: '材料', thickness: '料厚', layout: '排样图',
        terminal_type: '端子类型', width: '端子宽度', bend_count: '弯曲次数',
        tensile_strength: '抗拉强度', shear_strength: '抗剪强度',
        voltage: '电压', current: '电流'
      };
      return localMap[k] || (window.PARAM_LABELS && PARAM_LABELS[k]) || '·';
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
window.terminalDesignPage = terminalDesignPage;
