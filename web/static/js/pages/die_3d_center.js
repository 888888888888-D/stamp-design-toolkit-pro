/* die_3d_center 页面 —— 统一 3D 仿真中心（5 个 3D 视图标签切换 + 独立新窗口打开） */
function die3dCenterPage() {
  return {
    tabs: [
      { key: 'real',     label: '真实结构3D',    desc: '按图真实结构展示',     url: '/static/die-viewer/real_structure.html', icon: 'factory' },
      { key: 'bom',      label: 'BOM+交互式组装', desc: '完整BOM与分步组装',    url: '/static/die-viewer/bom_assembly.html',   icon: 'puzzle' },
      { key: 'grinding', label: '磨削工艺标注',    desc: '磨削工艺尺寸标注',     url: '/static/die-viewer/grinding.html',        icon: 'ruler' },
      { key: 'wirecut',  label: '线割加工单',      desc: '线切割加工单(带坐标)', url: '/static/die-viewer/wirecut.html',         icon: 'scissors' },
      { key: 'sim',      label: '7工位终极仿真',  desc: '弯曲/拉深/热力/压力',  url: '/static/die-viewer/ultimate_sim.html',    icon: 'play' },
    ],
    activeKey: 'sim',
    loaded: {},
    loading: {},
    reload: {},
    isFullscreen: false,
    _keyHandler: null,
    _fsHandler: null,

    init() {
      this.tabs.forEach((t) => {
        this.loaded[t.key] = false;
        this.loading[t.key] = false;
      });
      // 默认激活终极仿真视图，首次激活才真正加载 iframe
      this.loaded[this.activeKey] = true;
      this.loading[this.activeKey] = true;

      this._keyHandler = (e) => this._onWindowKeydown(e);
      window.addEventListener('keydown', this._keyHandler);
      this._fsHandler = () => { this.isFullscreen = !!document.fullscreenElement; };
      document.addEventListener('fullscreenchange', this._fsHandler);

      this.$nextTick(() => {
        try { lucide.createIcons(); } catch (e) { /* 图标库未就绪时忽略 */ }
        this._syncFrames();
      });
    },

    destroy() {
      if (this._keyHandler) window.removeEventListener('keydown', this._keyHandler);
      if (this._fsHandler) document.removeEventListener('fullscreenchange', this._fsHandler);
      this._keyHandler = null;
      this._fsHandler = null;
    },

    activate(key) {
      if (!this.tabs.some(t => t.key === key)) return;
      if (this.activeKey === key && this.loaded[key]) return;
      this.activeKey = key;
      // 首次激活才加载 iframe 内容（懒加载，避免一次性加载多个 Three.js 场景）
      if (!this.loaded[key]) {
        this.loaded[key] = true;
        this.loading[key] = true;
      }
      this.$nextTick(() => this._syncFrames());
    },

    activeTab() {
      return this.tabs.find(t => t.key === this.activeKey) || this.tabs[this.tabs.length - 1];
    },

    frameSrc(key) {
      if (!this.loaded[key]) return 'about:blank';
      const tab = this.tabs.find(t => t.key === key);
      const rev = this.reload[key];
      return rev ? `${tab.url}?r=${rev}` : tab.url;
    },

    onFrameLoad(key) {
      if (!this.loaded[key]) return;
      this.loading[key] = false;
      this._syncFrames();
    },

    reloadActive() {
      const key = this.activeKey;
      this.reload[key] = (this.reload[key] || 0) + 1;
      this.loading[key] = true;
    },

    toggleFullscreen() {
      const stage = this.$refs.stage;
      if (!stage) return;
      if (document.fullscreenElement) {
        document.exitFullscreen();
      } else if (stage.requestFullscreen) {
        stage.requestFullscreen();
      }
    },

    onTabKeydown(e, index) {
      let next = null;
      if (e.key === 'ArrowRight') next = (index + 1) % this.tabs.length;
      else if (e.key === 'ArrowLeft') next = (index - 1 + this.tabs.length) % this.tabs.length;
      else if (e.key === 'Home') next = 0;
      else if (e.key === 'End') next = this.tabs.length - 1;
      if (next === null) return;
      e.preventDefault();
      this.activate(this.tabs[next].key);
      this.$nextTick(() => {
        const buttons = this.$root.querySelectorAll('.die3d-tab');
        if (buttons[next]) buttons[next].focus();
      });
    },

    _onWindowKeydown(e) {
      const target = e.target;
      if (target && (target.tagName === 'INPUT' || target.tagName === 'TEXTAREA' ||
          target.tagName === 'SELECT' || target.isContentEditable)) return;
      if (e.ctrlKey || e.metaKey || e.altKey) return;
      const num = Number(e.key);
      if (Number.isInteger(num) && num >= 1 && num <= this.tabs.length) {
        e.preventDefault();
        this.activate(this.tabs[num - 1].key);
        return;
      }
      const key = e.key.toLowerCase();
      if (key === 'r') {
        e.preventDefault();
        this.reloadActive();
      } else if (key === 'f') {
        e.preventDefault();
        this.toggleFullscreen();
      }
    },

    _syncFrames() {
      const frames = this.$root.querySelectorAll('iframe[data-view]');
      frames.forEach((frame) => {
        const active = frame.dataset.view === this.activeKey;
        try {
          frame.contentWindow.postMessage({ type: 'die3d-active', active }, window.location.origin);
        } catch (e) { /* iframe 尚未就绪时忽略 */ }
      });
    },
  };
}
