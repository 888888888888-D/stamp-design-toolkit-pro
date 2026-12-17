/* ============================================================
   Alpine 组件工厂 —— 全局 data 工厂函数
   挂载到 window，供 index.html 和页面 HTML 使用
   ============================================================ */

// 图标映射：page_key → lucide icon name
const PAGE_ICONS = {
  dashboard: 'layout-dashboard',
  engineering: 'calculator',
  progressive_die: 'layers',
  cad_tools: 'pen-tool',
  drawing_management: 'file-image',
  stamping_expert: 'award',
  terminal_design: 'git-branch',
  terminal_toolbox: 'wrench',
  terminal_library: 'library-big',
  furniture_terminal_handbook: 'book-open',
  die_life: 'activity',
  stamping_3d_center: 'box',
  die_3d_center: 'box',
  mold_3d: 'box',
  mold_3d_visualization: 'cube',
  quotation: 'receipt',
  project: 'folder-kanban',
  material: 'package',
  statistics: 'bar-chart-3',
  ai_chat: 'sparkles',
  ai_settings: 'settings-2',
  history: 'history',
  export_center: 'file-down',
  notification_center: 'bell',
  system_admin: 'shield',
  health_check: 'heart-pulse',
  help_center: 'help-circle',
  backup: 'database-backup',
  settings: 'settings'
};

// 分组图标映射：nav_group → lucide icon name（用于顶部水平 Tab 栏）
const GROUP_ICONS = {
  '设计核心': 'pen-tool',
  '高级设计': 'award',
  '0.3散粒插片项目': 'factory',
  '业务管理': 'briefcase',
  'AI 助手': 'sparkles',
  '系统管理': 'settings'
};

// 每个分组的默认页（首次访问该分组时跳转）
const GROUP_DEFAULT_PAGE = {
  '设计核心': 'dashboard',
  '高级设计': 'stamping_expert',
  '业务管理': 'quotation',
  'AI 助手': 'ai_chat',
  '系统管理': 'history'
};

// ============================================================
// appShell —— 应用外壳（侧边栏 + 顶栏 + 路由）
// ============================================================
function appShell() {
  return {
    sidebarCollapsed: false,
    mobileSidebarOpen: false,
    navGroups: [],
    currentPage: 'dashboard',
    currentPageTitle: '仪表盘',
    currentGroup: '设计核心',
    currentGroupIndex: 0,
    unreadCount: 0,
    appVersion: '2.0.0',
    userDataDir: '',
    flaskPort: '',
    currentTime: '',
    _timeTimer: null,
    _loadedScripts: new Set(),
    _loadedPageCSS: new Set(),
    _lastPageInGroup: {},
    _pageLoadId: 0,

    async init() {
      // 加载导航配置
      try {
        const nav = await API.get('/api/nav');
        this.navGroups = (nav?.groups || []).map(g => ({
          ...g,
          icon: GROUP_ICONS[g.group] || 'folder',
          expanded: g.expanded !== false,
          items: (g.items || []).map(it => ({
            ...it,
            icon: PAGE_ICONS[it.key] || 'circle'
          }))
        }));
        // 初始化每分组默认页记忆
        this.navGroups.forEach(g => {
          if (!this._lastPageInGroup[g.group]) {
            this._lastPageInGroup[g.group] = GROUP_DEFAULT_PAGE[g.group] || (g.items[0] && g.items[0].key) || 'dashboard';
          }
        });
      } catch (e) {
        console.error('加载导航失败:', e);
      }

      // 获取桌面信息
      this._loadDesktopInfo();

      // 启动时钟（幂等防护：避免重复 init 叠加定时器）
      this._updateTime();
      if (!this._timeTimer) {
        this._timeTimer = setInterval(() => this._updateTime(), 1000);
      }

      // 路由初始化
      this._initRouter();

      // 渲染图标
      this.$nextTick(() => lucide.createIcons());

      // 加载未读通知数
      this._loadUnreadCount();

      // 响应式自适应：监听窗口断点变化
      this._initResponsive();
    },

    /**
     * 响应式自适应初始化
     * - 在 body 上标记当前断点状态（data-screen="xl|lg|md|sm|xs"）
     * - 窗口缩窄到 ≤1024px 时自动折叠侧边栏，避免遮挡内容
     * - 窗口恢复到 ≥1200px 时自动展开（仅当用户未手动折叠时）
     * - 触发 Alpine 数据变化通知，让页面组件可订阅响应式状态
     */
    _initResponsive() {
      // 断点 → data-screen 标记映射
      const BREAKPOINTS = [
        { name: 'xl', query: '(min-width: 1920px)' },
        { name: 'lg', query: '(min-width: 1200px) and (max-width: 1919px)' },
        { name: 'md', query: '(min-width: 768px) and (max-width: 1199px)' },
        { name: 'sm', query: '(min-width: 481px) and (max-width: 767px)' },
        { name: 'xs', query: '(max-width: 480px)' },
      ];

      // 用户手动折叠标记：toggleSidebar() 中设置，避免自动展开覆盖用户意图
      this._userCollapsed = false;

      // 当前断点检测
      const updateScreen = () => {
        for (const bp of BREAKPOINTS) {
          if (window.matchMedia(bp.query).matches) {
            document.body.setAttribute('data-screen', bp.name);
            this._currentScreen = bp.name;
            break;
          }
        }
      };

      // 侧边栏自动折叠：≤768px 才强制折叠（降低断点避免高 DPI 误触发）
      // ⚠️ 之前是 1024px，但 Windows 150% DPI 下 1440px 物理像素仅 960 CSS 像素，
      //    导致桌面窗口误触发折叠且无法展开。现在仅真正窄屏才自动折叠。
      const sidebarMQ = window.matchMedia('(max-width: 768px)');
      const handleSidebar = (e) => {
        if (e.matches) {
          // 窄屏：强制折叠（不修改 _userCollapsed，便于恢复时还原）
          if (!this.sidebarCollapsed) {
            this.sidebarCollapsed = true;
          }
        } else {
          // 宽屏：若用户未手动折叠，则自动展开
          if (!this._userCollapsed && this.sidebarCollapsed) {
            this.sidebarCollapsed = false;
          }
        }
      };

      // 窄屏 Drawer 关闭：切换到窄屏时自动关闭所有打开的 Drawer
      const drawerMQ = window.matchMedia('(max-width: 768px)');
      const handleDrawer = (e) => {
        if (e.matches) {
          // 窄屏：关闭所有 drawer.open，避免布局错位
          document.querySelectorAll('.drawer.open').forEach(d => d.classList.remove('open'));
          document.querySelectorAll('.drawer-overlay').forEach(o => o.remove());
          // 通知 Alpine 组件 drawerOpen 状态
          document.querySelectorAll('[x-data]').forEach(el => {
            if (el._x_dataStack && el._x_dataStack[0] && 'drawerOpen' in el._x_dataStack[0]) {
              el._x_dataStack[0].drawerOpen = false;
            }
          });
        }
      };

      // 防抖：避免拖拽窗口时频繁触发
      let resizeTimer = null;
      const onResize = () => {
        if (resizeTimer) clearTimeout(resizeTimer);
        resizeTimer = setTimeout(() => {
          updateScreen();
        }, 100);
      };

      // 初始化执行
      updateScreen();
      handleSidebar(sidebarMQ);
      handleDrawer(drawerMQ);

      // 注册监听器（现代浏览器使用 addEventListener，旧版 IE 使用 addListener）
      BREAKPOINTS.forEach(bp => {
        const mql = window.matchMedia(bp.query);
        if (mql.addEventListener) mql.addEventListener('change', updateScreen);
        else if (mql.addListener) mql.addListener(updateScreen);
      });
      if (sidebarMQ.addEventListener) sidebarMQ.addEventListener('change', handleSidebar);
      else if (sidebarMQ.addListener) sidebarMQ.addListener(handleSidebar);
      if (drawerMQ.addEventListener) drawerMQ.addEventListener('change', handleDrawer);
      else if (drawerMQ.addListener) drawerMQ.addListener(handleDrawer);

      // 窗口 resize 兜底（matchMedia 不触发时仍能更新 data-screen）
      window.addEventListener('resize', onResize);
      this._resizeCleanup = () => {
        if (resizeTimer) clearTimeout(resizeTimer);
        window.removeEventListener('resize', onResize);
      };
    },

    /**
     * 切换顶部水平 Tab 分组
     * - 更新 currentGroupIndex / currentGroup
     * - 自动跳转到该分组最后访问的页面（或默认页）
     */
    switchGroup(gIdx) {
      if (gIdx < 0 || gIdx >= this.navGroups.length) return;
      const group = this.navGroups[gIdx];
      if (!group) return;
      this.currentGroupIndex = gIdx;
      this.currentGroup = group.group;
      const targetKey = this._lastPageInGroup[group.group] ||
                        GROUP_DEFAULT_PAGE[group.group] ||
                        (group.items[0] && group.items[0].key) ||
                        'dashboard';
      this.$nextTick(() => lucide.createIcons());
      if (this.currentPage !== targetKey) {
        this.navigate(targetKey);
      }
    },

    /** Sprint 3：组件销毁时清理定时器和事件监听，防止内存泄漏 */
    destroy() {
      if (this._timeTimer) {
        clearInterval(this._timeTimer);
        this._timeTimer = null;
      }
      // 清理响应式 resize 监听
      if (this._resizeCleanup) {
        this._resizeCleanup();
        this._resizeCleanup = null;
      }
    },

    _initRouter() {
      window.addEventListener('hashchange', () => this._handleHashChange());
      this._handleHashChange();
    },

    _handleHashChange() {
      const hash = location.hash.slice(2) || 'dashboard';
      // 初始加载时 currentPage 为默认值，hash 也为默认值，但页面尚未加载，
      // 因此必须无条件触发首次加载（后续 hashchange 事件才做去重判断）
      const isInitial = !this._routerInitialized;
      this._routerInitialized = true;
      if (isInitial || hash !== this.currentPage) {
        this.navigate(hash, true);
      }
    },

    navigate(key, fromHash = false) {
      if (!key) return;
      this.currentPage = key;
      // 极窄屏抽屉模式下，导航后自动收起侧栏
      if (this.mobileSidebarOpen) this.mobileSidebarOpen = false;
      const pageInfo = this._findPage(key);
      if (pageInfo) {
        this.currentPageTitle = pageInfo.label;
        this.currentGroup = pageInfo.group;
        // 同步分组索引（用于顶部水平 Tab 高亮）
        const gIdx = this.navGroups.findIndex(g => g.group === pageInfo.group);
        if (gIdx >= 0) this.currentGroupIndex = gIdx;
        // 记忆该分组最后访问页（settings 独立项不记忆到任何分组）
        if (pageInfo.group !== 'system') {
          this._lastPageInGroup[pageInfo.group] = key;
        }
      }
      if (!fromHash) {
        location.hash = `#/${key}`;
      }
      this._loadPage(key);
      // 关闭命令面板
      const cpEl = document.querySelector('[x-data*="commandPalette"]');
      if (cpEl && cpEl._x_dataStack) cpEl._x_dataStack[0].close();
      // 更新侧边栏图标
      this.$nextTick(() => lucide.createIcons());
    },

    /**
     * 打开 AI 智能助手(携带当前页面上下文)
     * 通过 SmartAIButton 收集当前页面 Alpine 组件的 params 字段,
     * 存入 sessionStorage 后跳转到 ai_chat 页面,AI 聊天页读取并预填上下文。
     */
    openAIAssistant() {
      const pageKey = this.currentPage;
      const pageTitle = this.currentPageTitle;
      let params = {};
      let calcType = '';
      try {
        const view = document.getElementById('view');
        const firstChild = view && view.firstElementChild;
        if (firstChild && firstChild._x_dataStack && firstChild._x_dataStack[0]) {
          const data = firstChild._x_dataStack[0];
          params = data.params ? { ...data.params } : {};
          calcType = data.currentType || data.calcType || data.activeTab || '';
        }
      } catch (e) {
        console.warn('[AI助手] 收集页面参数失败:', e);
      }
      // 清理空值/函数
      Object.keys(params).forEach(k => {
        const v = params[k];
        if (v === null || v === undefined || v === '' || typeof v === 'function') delete params[k];
        else if (typeof v === 'object') params[k] = JSON.stringify(v);
        else params[k] = String(v);
      });
      if (window.SmartAIButton) {
        window.SmartAIButton.open(pageKey, params, calcType, '');
      } else {
        this.navigate('ai_chat');
      }
    },

    /** 页面专用 CSS 映射表（key → CSS 文件路径） */
    _PAGE_CSS_MAP: {
      'terminal_drawings': '/static/css/terminal_drawings.css',
      'progressive_die': '/static/css/progressive_die.css',
    },

    async _loadPage(key) {
      const view = document.getElementById('view');

      // 竞态保护：每次加载递增 ID，过期的加载不再注入 HTML
      this._pageLoadId++;
      const loadId = this._pageLoadId;

      // 🔑 关键修复:在清除 DOM 之前,先显式销毁旧页面所有 Alpine 组件树
      // 否则 Alpine 的反应式 effect 会在 DOM 被清除后仍然运行,
      // 调用 marker.after(newElement) 时 marker 已不存在,报错:
      // "Cannot read properties of undefined (reading 'after')"
      // 此错误在快速切换页面时(1秒内连续点击多个导航项)必然触发。
      this._destroyAlpineTrees(view);

      // 等待一个宏任务周期，确保 Alpine 所有待执行的微任务（x-for effect 等）完成
      // 防止 effect 在 DOM 被清除后仍尝试访问已删除的 marker 节点
      await new Promise(r => setTimeout(r, 0));

      // 竞态检查：如果在 setTimeout 期间有新的 _loadPage 启动，则放弃
      if (loadId !== this._pageLoadId) return;

      view.innerHTML = '<div class="loading-container"><div class="spinner spinner-lg"></div><span>加载中...</span></div>';
      try {
        // 0. 任务四：按需预加载页面依赖的第三方库（Chart/Marked/Purify）
        //    在注入 HTML 前完成，确保页面 init() 调用时 window.Chart/marked/DOMPurify 已就绪
        if (window.App && typeof App.loadPageDeps === 'function') {
          await App.loadPageDeps(key);
        }
        // 1. 先确保页面 JS 已加载（只加载一次，避免 const 重复声明）
        //    必须在注入 HTML 之前完成，否则 Alpine 会因函数未定义而报错
        //    加 ?v= 时间戳破坏浏览器缓存,确保每个会话首次加载拿到最新 JS
        const scriptId = `page-script-${key}`;
        if (!this._loadedScripts.has(scriptId)) {
          await new Promise((resolve) => {
            const script = document.createElement('script');
            script.id = scriptId;
            script.src = `/static/js/pages/${key}.js?v=${Date.now()}`;
            script.onload = () => {
              this._loadedScripts.add(scriptId);
              resolve();
            };
            script.onerror = () => {
              console.warn(`页面 ${key}.js 加载失败，可能未实现`);
              resolve(); // 即使失败也继续，让页面能显示
            };
            document.head.appendChild(script);
          });
        }

        // 1.5 加载页面专用 CSS（生产模式下页面 CSS 不在 bundle 中）
        const cssUrl = this._PAGE_CSS_MAP[key];
        if (cssUrl && !this._loadedPageCSS.has(key)) {
          const link = document.createElement('link');
          link.rel = 'stylesheet';
          link.href = cssUrl + `?v=${Date.now()}`;
          document.head.appendChild(link);
          this._loadedPageCSS.add(key);
        }

        // 竞态检查：如果在 await 期间有新的 _loadPage 启动，则放弃本次注入
        if (loadId !== this._pageLoadId) return;

        // 2. 加载页面 HTML 并注入（此时页面工厂函数已就绪）
        //    Alpine 3.x 的 MutationObserver 会自动初始化新注入的 x-data 节点
        //    cache: 'no-cache' 让浏览器每次都向服务器验证,确保拿到最新 HTML
        //    (避免修改 HTML 后浏览器仍用缓存导致改动不生效)
        const resp = await fetch(`/pages/${key}.html?v=${Date.now()}`, { cache: 'no-cache' });
        if (!resp.ok) throw new Error(`页面 ${key} 加载失败 (${resp.status})`);
        const html = await resp.text();

        // 竞态检查：fetch 完成后再次确认本本次加载是否仍然有效
        if (loadId !== this._pageLoadId) return;

        // 安全销毁：可能有上一轮竞态加载已注入 HTML 但未被清理
        this._destroyAlpineTrees(view);
        view.innerHTML = html;

        // 3. 渲染图标
        setTimeout(() => lucide.createIcons(), 100);
      } catch (err) {
        if (loadId !== this._pageLoadId) return;
        view.innerHTML = `
          <div class="empty-state">
            <i data-lucide="file-question" class="empty-state-icon"></i>
            <div class="empty-state-title">页面加载失败</div>
            <div class="empty-state-desc">${App.escapeHtml(err.message)}</div>
          </div>`;
        lucide.createIcons();
      }
    },

    /**
     * 销毁 view 内所有 Alpine 组件树 —— 在清除 innerHTML 之前调用。
     *
     * 解决快速切换页面时的 Alpine 竞态错误:
     *   "TypeError: Cannot read properties of undefined (reading 'after')"
     *
     * 原理:Alpine 3.x 的反应式 effect 是异步调度的(微任务)。
     * 当 view.innerHTML = '...' 直接清除 DOM 时,旧页面 x-for 的 marker
     * 节点会被移除,但待执行的 effect 仍会尝试调用 marker.after()。
     * 显式调用 Alpine.destroyTree() 可取消所有待执行 effect,避免竞态。
     */
    _destroyAlpineTrees(root) {
      if (!root || !window.Alpine) return;
      try {
        // 1. 显式销毁所有 [x-data] 根节点
        root.querySelectorAll('[x-data]').forEach(el => {
          // 🔑 关键修复：先手动调用组件的 destroy() 方法
          // Alpine.destroyTree() 不会自动调用 destroy()，导致定时器/监听器泄漏
          try {
            const data = Alpine.$data ? Alpine.$data(el) : null;
            if (data && typeof data.destroy === 'function') {
              data.destroy();
            }
          } catch (e) { /* 组件可能无 destroy 方法 */ }
          // 取消所有反应式 effect
          try { Alpine.destroyTree(el); } catch (e) { /* 节点可能已销毁 */ }
        });
        // 2. 兜底:清理所有 [x-for] / [x-if] 模板上挂载的清理函数
        root.querySelectorAll('template[x-for], template[x-if]').forEach(el => {
          if (Array.isArray(el._x_cleanup)) {
            el._x_cleanup.forEach(fn => { try { fn(); } catch (e) {} });
            el._x_cleanup = [];
          }
        });
      } catch (e) {
        console.warn('Alpine 树清理失败:', e);
      }
    },

    _findPage(key) {
      for (const g of this.navGroups) {
        for (const it of g.items) {
          if (it.key === key) return { ...it, group: g.group };
        }
      }
      if (key === 'settings') return { key: 'settings', label: '设置', group: 'system' };
      return null;
    },

    toggleSidebar() {
      this.sidebarCollapsed = !this.sidebarCollapsed;
      // 记录用户手动操作意图，避免响应式自动展开覆盖
      this._userCollapsed = this.sidebarCollapsed;
      this.$nextTick(() => lucide.createIcons());
    },

    // 极窄屏（≤600px）侧栏抽屉切换
    toggleMobileSidebar() {
      this.mobileSidebarOpen = !this.mobileSidebarOpen;
    },

    closeMobileSidebar() {
      this.mobileSidebarOpen = false;
    },

    toggleGroup(idx) {
      this.navGroups[idx].expanded = !this.navGroups[idx].expanded;
    },

    openCommandPalette() {
      const el = document.querySelector('[x-data*="commandPalette"]');
      if (el && el._x_dataStack) {
        el._x_dataStack[0].open = true;
        this.$nextTick(() => el._x_dataStack[0].$refs.input?.focus());
      }
    },

    handleShortcut(e) {
      // Ctrl+B 折叠侧边栏
      if (e.ctrlKey && e.key.toLowerCase() === 'b') {
        e.preventDefault();
        this.toggleSidebar();
      }
      // Ctrl+P 命令面板
      if (e.ctrlKey && e.key.toLowerCase() === 'p') {
        e.preventDefault();
        this.openCommandPalette();
      }
      // Ctrl+Shift+A AI 助手(携带当前页面上下文)
      if (e.ctrlKey && e.shiftKey && e.key.toLowerCase() === 'a') {
        e.preventDefault();
        this.openAIAssistant();
      }
      // Ctrl+, 设置
      if (e.ctrlKey && e.key === ',') {
        e.preventDefault();
        this.navigate('settings');
      }
      // F5 刷新
      if (e.key === 'F5') {
        e.preventDefault();
        this._loadPage(this.currentPage);
      }
      // F11 全屏
      if (e.key === 'F11') {
        e.preventDefault();
        if (window.pywebview && window.pywebview.api) {
          window.pywebview.api.toggle_fullscreen();
        }
      }
    },

    async _loadDesktopInfo() {
      // 获取应用版本
      try {
        if (window.pywebview && window.pywebview.api) {
          this.appVersion = await window.pywebview.api.get_app_version() || '2.0.0';
          this.userDataDir = await window.pywebview.api.get_user_data_dir() || '';
        }
      } catch (e) {
        console.warn('桌面 API 不可用（可能非 PyWebView 环境）');
      }

      // 从 URL 推断 Flask 端口
      try {
        this.flaskPort = window.location.port || '5000';
      } catch (e) {}

      // 如果 userDataDir 为空，尝试从 API 获取
      if (!this.userDataDir) {
        try {
          const params = await API.get('/api/system/params');
          if (params && params.user_data_dir) {
            this.userDataDir = params.user_data_dir;
          }
        } catch (e) {}
      }
    },

    async _loadUnreadCount() {
      try {
        const result = await API.get('/api/system/notifications/unread-count');
        if (result && typeof result.count === 'number') {
          this.unreadCount = result.count;
        } else if (typeof result === 'number') {
          this.unreadCount = result;
        }
      } catch (e) {
        // 静默失败
      }
    },

    _updateTime() {
      const now = new Date();
      const pad = n => n.toString().padStart(2, '0');
      this.currentTime = `${pad(now.getHours())}:${pad(now.getMinutes())}:${pad(now.getSeconds())}`;
    }
  };
}

// ============================================================
// toastStore —— Toast 通知队列
// ============================================================
function toastStore() {
  return {
    toasts: [],
    _seq: 0,
    _timers: {},

    add(type, title, message) {
      const id = ++this._seq;
      const icons = {
        success: 'check-circle',
        warning: 'alert-triangle',
        danger: 'x-circle',
        info: 'info'
      };
      const toast = { id, type, title, message: message || '', icon: icons[type] || 'info' };
      this.toasts.push(toast);
      this._timers[id] = setTimeout(() => this.remove(id), 3500);
      // 渲染图标
      setTimeout(() => lucide.createIcons(), 50);
    },

    success(title, message) { this.add('success', title, message); },
    error(title, message) { this.add('danger', title, message); },
    warning(title, message) { this.add('warning', title, message); },
    info(title, message) { this.add('info', title, message); },

    remove(id) {
      const idx = this.toasts.findIndex(t => t.id === id);
      if (idx >= 0) this.toasts.splice(idx, 1);
      if (this._timers[id]) {
        clearTimeout(this._timers[id]);
        delete this._timers[id];
      }
    },

    pause(t) {
      if (this._timers[t.id]) {
        clearTimeout(this._timers[t.id]);
      }
    },

    resume(t) {
      this._timers[t.id] = setTimeout(() => this.remove(t.id), 2000);
    }
  };
}

// ============================================================
// commandPalette —— 命令面板
// ============================================================
function commandPalette() {
  return {
    open: false,
    query: '',
    selectedIndex: 0,

    get filtered() {
      if (!window.Alpine) return [];
      const shellEl = document.querySelector('[x-data*="appShell"]');
      if (!shellEl || !shellEl._x_dataStack) return [];
      const shell = shellEl._x_dataStack[0];
      const allItems = [];
      shell.navGroups.forEach(g => {
        g.items.forEach(it => allItems.push({ ...it, group: g.group }));
      });
      if (!this.query) return allItems.slice(0, 12);
      const q = this.query.toLowerCase();
      return allItems.filter(it =>
        it.label.toLowerCase().includes(q) ||
        it.key.toLowerCase().includes(q) ||
        it.group.toLowerCase().includes(q)
      ).slice(0, 20);
    },

    close() { this.open = false; this.query = ''; this.selectedIndex = 0; },

    moveDown() {
      if (this.selectedIndex < this.filtered.length - 1) this.selectedIndex++;
    },

    moveUp() {
      if (this.selectedIndex > 0) this.selectedIndex--;
    },

    execute(item) {
      const shellEl = document.querySelector('[x-data*="appShell"]');
      if (shellEl && shellEl._x_dataStack) {
        shellEl._x_dataStack[0].navigate(item.key);
      }
      this.close();
    },

    executeSelected() {
      if (this.filtered[this.selectedIndex]) {
        this.execute(this.filtered[this.selectedIndex]);
      }
    }
  };
}

// ============================================================
// 通用组件工厂（供页面使用）
// ============================================================

// cardData —— 卡片（可折叠）
function cardData(title, subtitle = '', collapsible = true) {
  return {
    title, subtitle, collapsible,
    collapsed: false,
    toggle() { if (this.collapsible) this.collapsed = !this.collapsed; }
  };
}

// modalData —— 模态框
function modalData(title = '') {
  return {
    title, open: false,
    show() { this.open = true; },
    close() { this.open = false; }
  };
}

// tabsData —— 选项卡
function tabsData(items, activeIndex = 0) {
  return {
    items,
    activeIndex,
    get active() { return this.items[this.activeIndex]; },
    switch(idx) { this.activeIndex = idx; }
  };
}

// filterBarData —— 筛选栏
function filterBarData(fields) {
  return {
    fields,
    values: {},
    advancedOpen: false,
    init() {
      this.fields.forEach(f => { this.values[f.name] = f.default || ''; });
    },
    toggleAdvanced() { this.advancedOpen = !this.advancedOpen; },
    reset() {
      this.fields.forEach(f => { this.values[f.name] = f.default || ''; });
    },
    getQuery() {
      const q = {};
      Object.entries(this.values).forEach(([k, v]) => { if (v) q[k] = v; });
      return q;
    }
  };
}

// validatedInputData —— 校验输入
function validatedInputData(value, min, max, name, required = true) {
  return {
    value, min, max, name, required,
    error: '',
    validate() {
      if (this.required && (this.value === '' || this.value === null || this.value === undefined)) {
        this.error = `${this.name}不能为空`;
        return false;
      }
      const num = parseFloat(this.value);
      if (isNaN(num)) {
        this.error = `${this.name}必须是数字`;
        return false;
      }
      if (this.min !== undefined && num < this.min) {
        this.error = `${this.name}不能小于 ${this.min}`;
        return false;
      }
      if (this.max !== undefined && num > this.max) {
        this.error = `${this.name}不能大于 ${this.max}`;
        return false;
      }
      this.error = '';
      return true;
    }
  };
}

// pathSelectorData —— 路径选择器
function pathSelectorData(value = '', mode = 'save', filter = '*.*') {
  return {
    value, mode, filter,
    async pick() {
      if (!window.pywebview || !window.pywebview.api) {
        Toast.warning('桌面 API 不可用', '请在 PyWebView 环境中运行');
        return;
      }
      try {
        let result;
        if (this.mode === 'open') {
          result = await window.pywebview.api.pick_open_path('选择文件', this.filter);
        } else if (this.mode === 'folder') {
          result = await window.pywebview.api.pick_folder('选择目录');
        } else {
          result = await window.pywebview.api.pick_save_path('保存到', this.filter);
        }
        if (result) this.value = result;
      } catch (e) {
        Toast.error('路径选择失败', e.message);
      }
    }
  };
}

// dataTableData —— 数据表（排序 + 分页）
function dataTableData(columns, options = {}) {
  return {
    columns,
    rows: [],
    loading: false,
    sortKey: '',
    sortDir: 'asc',
    page: 1,
    pageSize: options.pageSize || 20,
    total: 0,

    get totalPages() { return Math.max(1, Math.ceil(this.total / this.pageSize)); }
    ,
    get pagedRows() {
      if (!this.rows) return [];
      let sorted = [...this.rows];
      if (this.sortKey) {
        sorted.sort((a, b) => {
          const av = a[this.sortKey], bv = b[this.sortKey];
          if (typeof av === 'number' && typeof bv === 'number') {
            return this.sortDir === 'asc' ? av - bv : bv - av;
          }
          const as = String(av || ''), bs = String(bv || '');
          return this.sortDir === 'asc' ? as.localeCompare(bs) : bs.localeCompare(as);
        });
      }
      return sorted;
    },

    sort(key) {
      if (this.sortKey === key) {
        this.sortDir = this.sortDir === 'asc' ? 'desc' : 'asc';
      } else {
        this.sortKey = key;
        this.sortDir = 'asc';
      }
    },

    nextPage() { if (this.page < this.totalPages) this.page++; },
    prevPage() { if (this.page > 1) this.page--; },
    gotoPage(p) { if (p >= 1 && p <= this.totalPages) this.page = p; },

    setRows(rows, total) {
      this.rows = rows || [];
      this.total = total || this.rows.length;
      this.page = 1;
    }
  };
}

// drawerData —— 抽屉
function drawerData(side = 'right') {
  return {
    side, open: false,
    show() { this.open = true; },
    close() { this.open = false; }
  };
}

// collapsibleGroupData —— 可折叠分组
function collapsibleGroupData(expanded = false) {
  return {
    expanded,
    toggle() { this.expanded = !this.expanded; }
  };
}

// ============================================================
// 注册到 Alpine（在 Alpine 初始化前）
// ============================================================
document.addEventListener('alpine:init', () => {
  // 全局工厂函数已挂载到 window，Alpine 可直接通过 x-data="appShell()" 等方式调用
});
