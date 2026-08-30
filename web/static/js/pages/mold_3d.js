/* mold_3d 页面 —— 智能化改造版
 * 调用 API:
 *   POST /api/cad/3d/load
 *   POST /api/cad/3d/verify
 * 智能化扩展:
 *   - 场景模板栏(级进模/复合模/拉伸模/装配爆炸图,联动预设视角)
 *   - 预设视角卡片(等轴测/俯视/前视/剖面/爆炸图)
 *   - 一键生成 3D(加载 + 验证,带 loading 状态)
 *   - 最近使用历史(本地缓存,一键回填配置)
 *   - AI 浮动按钮(携带当前配置进入 AI 聊天)
 */

function mold3dPage() {
  return {
    modelPath: '',
    precision: 'standard',
    checks: { interference: true, geometry: true, draft: false, thickness: false },
    modelInfo: null,
    verifyResult: null,
    issues: [],
    recommendations: [],
    loading: false,
    verifying: false,

    /* ===== 智能化扩展字段 ===== */
    scenes: [],                // SMART_SCENES.mold_3d 场景列表
    viewPresets: [],           // SMART_3D_VIEWS 预设视角
    activeScene: '',           // 当前应用场景 key
    sceneLabel: '',            // 当前应用场景文案
    activeView: 'iso',         // 当前预设视角(默认等轴测)
    recentList: [],            // 最近生成历史(来自 SmartHistory)
    generating: false,         // 一键生成 loading

    init() {
      // 从全局加载场景/视角静态数据
      this.scenes = window.SMART_SCENES?.mold_3d || [];
      this.viewPresets = window.SMART_3D_VIEWS || [];
      this._refreshRecent();
    },

    async pickPath() {
      if (window.pywebview && window.pywebview.api) {
        const path = await window.pywebview.api.pick_open_path('选择 3D 模型', '*.step;*.iges;*.stp;*.igs');
        if (path) this.modelPath = path;
      } else {
        Toast.warning('桌面 API 不可用');
      }
    },

    async loadModel() {
      if (!this.modelPath) { Toast.warning('请选择模型文件'); return; }
      this.loading = true;
      this.modelInfo = null;
      try {
        const res = await API.post('/api/cad/3d/load', {
          model_path: this.modelPath,
          params: { precision: this.precision, view: this.activeView }
        });
        this.modelInfo = res;
        Toast.success('模型加载完成');
        // 记录到 SmartHistory
        this._recordHistory('加载模型');
        this.$nextTick(() => lucide.createIcons());
      } catch (e) { console.error('加载失败:', e); }
      finally { this.loading = false; }
    },

    async verifyModel() {
      if (!this.modelPath) { Toast.warning('请先选择模型文件'); return; }
      this.verifying = true;
      this.verifyResult = null;
      this.issues = [];
      this.recommendations = [];
      try {
        const res = await API.post('/api/cad/3d/verify', {
          model_path: this.modelPath,
          params: {
            precision: this.precision,
            view: this.activeView,
            checks: { ...this.checks }
          }
        });
        this.verifyResult = res;
        this.issues = this._asArray(res && (res.issues || res.problems || res.errors));
        this.recommendations = this._asArray(res && (res.recommendations || res.suggestions || res.advice));
        const issueCount = this.issues.length;
        Toast.success(issueCount > 0 ? '验证完成,发现 ' + issueCount + ' 个问题' : '验证通过,未发现问题');
        // 记录到 SmartHistory
        this._recordHistory('验证模型');
        this.$nextTick(() => lucide.createIcons());
      } catch (e) { console.error('验证失败:', e); }
      finally { this.verifying = false; }
    },

    /** 一键生成 3D:顺序执行 加载 → 验证,带 loading 状态 */
    async generate3D() {
      if (!this.modelPath) { Toast.warning('请选择模型文件'); return; }
      this.generating = true;
      try {
        await this.loadModel();
        if (this.modelInfo) {
          await this.verifyModel();
          Toast.success('3D 生成完成:加载 + 验证');
        }
      } catch (e) {
        console.error('一键生成失败:', e);
      } finally {
        this.generating = false;
      }
    },

    infoLabel(key) {
      const map = { vertices: '顶点数', faces: '面数', edges: '边数',
        volume: '体积', surface_area: '表面积', bounding_box: '包围盒',
        material: '材料', units: '单位', format: '格式', size: '文件大小',
        model: '模型信息', name: '名称' };
      const k = String(key);
      return map[k] || k.replace(/_/g, ' ');
    },
    resultLabel(key) {
      const map = { ok: '状态', passed: '通过', failed: '失败',
        interference: '干涉', geometry: '几何', draft: '拔模',
        thickness: '壁厚', score: '评分', duration: '耗时' };
      const k = String(key);
      return map[k] || k.replace(/_/g, ' ');
    },
    formatInfo(value) {
      if (typeof value === 'number') return App.formatNumber(value, 2);
      if (Array.isArray(value)) return value.join(' × ');
      if (typeof value === 'object' && value !== null) return App.formatDisplayValue(value);
      return String(value ?? '');
    },
    formatResult(value) {
      if (typeof value === 'number') return App.formatNumber(value, 4);
      if (Array.isArray(value)) return value.length + ' 项';
      if (typeof value === 'object' && value !== null) return App.formatDisplayValue(value);
      return String(value ?? '');
    },

    _asArray(val) {
      if (!val) return [];
      if (Array.isArray(val)) return val;
      return [val];
    },

    /* ============================================================
     * 智能化方法
     * ============================================================ */

    /** 应用场景模板:联动切换预设视角 */
    applyScene(sc) {
      if (!sc) return;
      this.activeScene = sc.key;
      this.sceneLabel = sc.label || '';
      const params = sc.params || {};
      if (params.view) {
        this.activeView = params.view;
      }
      this.$nextTick(() => {
        lucide.createIcons();
        Toast.success('已应用「' + sc.label + '」场景' + (params.view ? ',已切换视角' : ''));
      });
    },

    /** 切换预设视角 */
    pickView(value) {
      this.activeView = value;
      this.$nextTick(() => lucide.createIcons());
    },

    /** 问 AI:携带当前 3D 配置上下文进入 AI 聊天 */
    askAI() {
      if (!window.SmartAIButton) return;
      const params = {
        modelPath: this.modelPath,
        precision: this.precision,
        checks: { ...this.checks },
        view: this.activeView,
        scene: this.activeScene,
        sceneLabel: this.sceneLabel
      };
      const question = this.verifyResult
        ? '请基于 3D 模具验证结果给出优化建议'
        : '请介绍 3D 模具验证的流程、检查项设置和注意事项';
      SmartAIButton.open('mold_3d', params, '', question);
    },

    /* ===== 最近使用历史 ===== */

    _recordHistory(label) {
      if (!window.SmartHistory) return;
      SmartHistory.record('mold_3d', {
        label: label || '3D 配置',
        modelPath: this.modelPath,
        precision: this.precision,
        view: this.activeView,
        scene: this.activeScene,
        sceneLabel: this.sceneLabel,
        checks: { ...this.checks }
      });
      this._refreshRecent();
    },

    _refreshRecent() {
      if (window.SmartHistory) SmartHistory.refreshInto(this, 'mold_3d', '', 5);
      else this.recentList = [];
      this.$nextTick(() => lucide.createIcons());
    },

    formatHistoryTime(ts) {
      return window.SmartHistory ? SmartHistory.formatTime(ts) : '';
    },

    /** 回填历史:恢复模型路径、精度、视角、检查项 */
    refillRecent(it) {
      if (!it || !it.params) return;
      const p = it.params;
      if (p.modelPath) this.modelPath = p.modelPath;
      if (p.precision) this.precision = p.precision;
      if (p.view) this.activeView = p.view;
      if (p.scene) {
        this.activeScene = p.scene;
        this.sceneLabel = p.sceneLabel || p.scene;
      }
      if (p.checks) this.checks = { ...this.checks, ...p.checks };
      Toast.success('已回填历史: ' + (p.label || '3D 配置'));
      this.$nextTick(() => lucide.createIcons());
    },

    clearHistory() {
      if (!confirm('确认清空最近生成历史？')) return;
      if (window.SmartHistory) SmartHistory.clear('mold_3d');
      this._refreshRecent();
      Toast.success('历史已清空');
    }
  };
}
window.mold3dPage = mold3dPage;
