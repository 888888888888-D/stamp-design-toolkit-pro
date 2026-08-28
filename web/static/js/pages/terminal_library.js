/* terminal_library 页面 —— 端子库浏览
 *
 * 调用 API：
 *   GET /api/terminal/library                          端子库全量分类树
 *   GET /api/terminal/library/<category_id>            指定大类详情
 *   GET /api/terminal/library/<category_id>/<tid>      指定端子详情
 *   GET /api/terminal/search?q=keyword                 端子关键字搜索
 *
 * 功能：
 *   - 左栏大类导航树（点击切换右侧端子列表）
 *   - 右栏端子卡片网格 / 列表视图切换
 *   - 顶部关键字搜索（debounce 300ms）
 *   - 详情抽屉（含基础信息/性能参数/模具要点/常见缺陷）
 *   - "用此端子设计" → 跳转端子设计页并预填端子类型
 */

function terminalLibraryPage() {
  return {
    /* ===== 状态 ===== */
    loading: false,
    categories: [],
    stats: { totalCategories: 0, totalTerminals: 0 },
    selectedCategoryId: '',
    viewMode: 'grid',  // grid | list
    searchKeyword: '',
    _searchTimer: null,
    _allTerminals: [],  // 全量端子（用于本地筛选）

    /* ===== 详情抽屉 ===== */
    detailOpen: false,
    detailData: null,
    _detailLoading: false,

    /* ====== 生命周期 ====== */
    async init() {
      await this.loadLibrary();
    },

    destroy() {
      if (this._searchTimer) {
        clearTimeout(this._searchTimer);
        this._searchTimer = null;
      }
    },

    /* ====== 数据加载 ====== */
    async loadLibrary() {
      this.loading = true;
      try {
        const data = await API.get('/api/terminal/library');
        this.categories = data.categories || [];
        this.stats = {
          totalCategories: data.total_categories || 0,
          totalTerminals: data.total_terminals || 0,
        };
        // 构建全量端子索引（用于搜索）
        this._allTerminals = [];
        this.categories.forEach(cat => {
          (cat.children || []).forEach(t => {
            this._allTerminals.push({ ...t, category_id: cat.id });
          });
        });
      } catch (e) {
        console.error('[terminal_library] 加载端子库失败:', e);
        this.categories = [];
        this._allTerminals = [];
        if (window.Toast) Toast.error('端子库加载失败');
      } finally {
        this.loading = false;
      }
    },

    /* ====== 大类筛选 ====== */
    selectCategory(catId) {
      this.selectedCategoryId = catId || '';
      // 切换分类时清空搜索
      if (this.searchKeyword) {
        this.searchKeyword = '';
      }
    },

    expandAll() {
      // 当前布局下分类树本身是展开的，这里做无操作占位
      if (window.Toast) Toast.info('分类已全部展开');
    },

    /* ====== 搜索 ====== */
    onSearch() {
      if (this._searchTimer) clearTimeout(this._searchTimer);
      this._searchTimer = setTimeout(() => this._doSearch(), 300);
    },

    async _doSearch() {
      const kw = (this.searchKeyword || '').trim();
      if (!kw) {
        return;
      }
      // 关键字搜索时清空大类筛选（避免双重过滤冲突）
      this.selectedCategoryId = '';
      // 本地全量数据中模糊匹配（性能足够，52条数据）
      const lower = kw.toLowerCase();
      // 已通过 _allTerminals 在本地完成匹配
    },

    clearSearch() {
      this.searchKeyword = '';
    },

    /* ====== 计算属性 ====== */
    get filteredTerminals() {
      // 优先级：搜索关键字 > 大类筛选 > 全部
      const kw = (this.searchKeyword || '').trim().toLowerCase();
      if (kw) {
        return this._allTerminals.filter(t => {
          const searchable = [
            t.name, t.spec, t.material, t.thickness,
            t.rated_current, t.rated_voltage, t.surface_treatment,
            t.stamping_process, t.category_name
          ].join(' ').toLowerCase();
          return searchable.includes(kw);
        });
      }
      if (this.selectedCategoryId) {
        const cat = this.categories.find(c => c.id === this.selectedCategoryId);
        return cat ? (cat.children || []) : [];
      }
      return this._allTerminals;
    },

    get currentCategoryTitle() {
      if (this.searchKeyword) return `搜索结果: "${this.searchKeyword}"`;
      if (!this.selectedCategoryId) return '全部端子';
      const cat = this.categories.find(c => c.id === this.selectedCategoryId);
      return cat ? cat.name : '全部端子';
    },

    /* ====== 详情抽屉 ====== */
    async openDetail(t) {
      this.detailOpen = true;
      this.detailData = null;
      this._detailLoading = true;
      try {
        // 调用详情 API 拿完整字段
        const data = await API.get(
          `/api/terminal/library/${t.category_id}/${t.id}`
        );
        this.detailData = data;
      } catch (e) {
        console.error('[terminal_library] 加载端子详情失败:', e);
        // 退化为卡片摘要数据
        this.detailData = { ...t };
        if (window.Toast) Toast.warning('部分详情加载失败，仅显示摘要');
      } finally {
        this._detailLoading = false;
      }
    },

    closeDetail() {
      this.detailOpen = false;
      // 延迟清空，避免过渡动画期间出现空白
      setTimeout(() => { this.detailData = null; }, 250);
    },

    /* ====== 跳转设计 ====== */
    designWithThis() {
      if (!this.detailData) return;
      // 通过 sessionStorage 携带端子参数到设计页
      try {
        const ctx = {
          terminal_type: this.detailData.id,
          terminal_name: this.detailData.name,
          material: this.detailData.material || '',
          thickness: this.detailData.thickness || '',
          spec: this.detailData.spec || '',
        };
        sessionStorage.setItem('terminal_design_preset', JSON.stringify(ctx));
      } catch (e) {
        console.warn('sessionStorage 写入失败', e);
      }
      // 关闭抽屉并跳转
      this.closeDetail();
      if (window.App && App.navigate) {
        App.navigate('terminal_design');
      } else {
        location.hash = '#/terminal_design';
      }
    },

    /* ====== UI 辅助 ====== */
    categoryIcon(catId) {
      const map = {
        power_input: 'plug-zap',
        quick_connect: 'zap',
        crimp_terminal: 'link',
        spring_contact: 'waves',
        pcb_solder: 'circuit-board',
        function_special: 'wrench',
        structure_conductive: 'frame',
        harness_connector: 'cable',
      };
      return map[catId] || 'folder';
    },

    terminalIcon(t) {
      // 根据端子 id 推断图标
      const id = (t.id || '').toLowerCase();
      if (id.includes('power') || id.includes('insert')) return 'plug-zap';
      if (id.includes('faston') || id.includes('quick')) return 'zap';
      if (id.includes('crimp')) return 'link';
      if (id.includes('spring') || id.includes('contact')) return 'waves';
      if (id.includes('pcb') || id.includes('solder') || id.includes('pin')) return 'circuit-board';
      if (id.includes('earth') || id.includes('ground')) return 'shield-check';
      if (id.includes('water') || id.includes('seal')) return 'droplets';
      if (id.includes('high') || id.includes('temp')) return 'flame';
      if (id.includes('motor') || id.includes('switch')) return 'toggle-right';
      if (id.includes('lock')) return 'lock';
      return 'square-dot';
    },

    performanceLabel(key) {
      const map = {
        rated_current: '额定电流',
        rated_voltage: '额定电压',
        planarity: '平面度',
        contact_resistance: '接触电阻',
        earth_contact_resistance: '接地电阻',
        insertion_force: '插人力',
        withdrawal_force: '拔出力',
        temperature_rise: '温升',
        insertion_life: '插拔寿命',
        insulation_resistance: '绝缘电阻',
        withstanding_voltage: '耐压',
        pull_force: '拉脱力',
        operating_force: '操作力',
        deflection: '挠度',
        normal_force: '正压力',
        current_capacity: '载流能力',
      };
      return map[key] || key;
    },
  };
}

/* ============================================================
   端子库浏览页专用样式（作用域：.terminal-library-page）
   ============================================================ */
(function injectStyles() {
  if (document.getElementById('terminal-library-styles')) return;
  const style = document.createElement('style');
  style.id = 'terminal-library-styles';
  style.textContent = `
  .terminal-library-page .library-layout {
    display: grid;
    grid-template-columns: 280px 1fr;
    gap: 16px;
    align-items: start;
  }
  .terminal-library-page .library-sidebar {
    position: sticky;
    top: 16px;
    max-height: calc(100vh - 140px);
    overflow-y: auto;
  }
  .terminal-library-page .library-main { min-width: 0; }

  /* 搜索框 */
  .terminal-library-page .search-box {
    position: relative;
    display: flex;
    align-items: center;
    background: var(--bg-elevated, #1e2533);
    border: 1px solid var(--border-color, #2a3142);
    border-radius: var(--radius-md, 6px);
    padding: 0 10px;
    height: 32px;
    min-width: 280px;
    transition: border-color 0.2s;
  }
  .terminal-library-page .search-box:focus-within {
    border-color: var(--primary, #3b82f6);
  }
  .terminal-library-page .search-box [data-lucide] {
    width: 14px; height: 14px;
    color: var(--text-tertiary, #6b7280);
    flex-shrink: 0;
  }
  .terminal-library-page .search-input {
    flex: 1;
    background: transparent;
    border: none;
    outline: none;
    color: var(--text-primary, #e5e7eb);
    font-size: var(--fs-13, 13px);
    padding: 0 8px;
    height: 100%;
  }
  .terminal-library-page .search-clear {
    background: transparent;
    border: none;
    color: var(--text-tertiary);
    cursor: pointer;
    padding: 2px;
    display: flex;
    align-items: center;
    justify-content: center;
  }
  .terminal-library-page .search-clear [data-lucide] { width: 12px; height: 12px; }

  /* 视图切换 */
  .terminal-library-page .view-switcher {
    display: inline-flex;
    background: var(--bg-elevated, #1e2533);
    border: 1px solid var(--border-color, #2a3142);
    border-radius: var(--radius-md, 6px);
    padding: 2px;
    gap: 2px;
  }
  .terminal-library-page .view-switcher .btn-icon.active {
    background: var(--primary, #3b82f6);
    color: #fff;
  }

  /* 大类导航树 */
  .terminal-library-page .category-tree {
    padding: 8px;
  }
  .terminal-library-page .category-item {
    display: flex;
    align-items: center;
    gap: 8px;
    padding: 8px 10px;
    border-radius: var(--radius-sm, 4px);
    cursor: pointer;
    color: var(--text-secondary, #9ca3af);
    font-size: var(--fs-13, 13px);
    transition: all 0.15s;
    user-select: none;
  }
  .terminal-library-page .category-item:hover {
    background: var(--bg-hover, rgba(59, 130, 246, 0.08));
    color: var(--text-primary, #e5e7eb);
  }
  .terminal-library-page .category-item.active {
    background: var(--primary-bg, rgba(59, 130, 246, 0.15));
    color: var(--primary, #3b82f6);
    font-weight: 500;
  }
  .terminal-library-page .category-item [data-lucide] {
    width: 14px; height: 14px;
    flex-shrink: 0;
  }
  .terminal-library-page .category-name { flex: 1; }
  .terminal-library-page .category-count {
    background: var(--bg-muted, rgba(255,255,255,0.06));
    color: var(--text-tertiary);
    font-size: 11px;
    padding: 1px 6px;
    border-radius: 10px;
    min-width: 20px;
    text-align: center;
  }
  .terminal-library-page .category-item.active .category-count {
    background: var(--primary, #3b82f6);
    color: #fff;
  }
  .terminal-library-page .category-meta {
    padding: 8px 12px 12px 32px;
    border-left: 2px solid var(--primary, #3b82f6);
    margin-left: 16px;
    margin-bottom: 8px;
    background: var(--bg-elevated, rgba(255,255,255,0.02));
  }
  .terminal-library-page .category-code {
    font-size: 11px;
    color: var(--text-tertiary);
    margin-bottom: 4px;
    font-family: monospace;
  }
  .terminal-library-page .category-desc {
    font-size: 12px;
    color: var(--text-secondary);
    line-height: 1.5;
    margin-bottom: 8px;
  }
  .terminal-library-page .category-apps {
    display: flex;
    flex-wrap: wrap;
    gap: 4px;
    align-items: center;
  }
  .terminal-library-page .category-apps-label {
    font-size: 11px;
    color: var(--text-tertiary);
    margin-right: 4px;
  }

  /* 网格视图 */
  .terminal-library-page .terminal-grid {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(260px, 1fr));
    gap: 12px;
  }
  .terminal-library-page .terminal-card {
    background: var(--bg-elevated, rgba(255,255,255,0.02));
    border: 1px solid var(--border-color, #2a3142);
    border-radius: var(--radius-md, 6px);
    padding: 12px;
    cursor: pointer;
    transition: all 0.2s;
    display: flex;
    flex-direction: column;
    gap: 10px;
  }
  .terminal-library-page .terminal-card:hover {
    border-color: var(--primary, #3b82f6);
    transform: translateY(-1px);
    box-shadow: 0 4px 12px rgba(59, 130, 246, 0.12);
  }
  .terminal-library-page .terminal-card-header {
    display: flex;
    gap: 10px;
    align-items: flex-start;
  }
  .terminal-library-page .terminal-card-icon {
    width: 32px; height: 32px;
    border-radius: var(--radius-sm, 4px);
    background: var(--primary-bg, rgba(59, 130, 246, 0.12));
    color: var(--primary, #3b82f6);
    display: flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
  }
  .terminal-library-page .terminal-card-icon [data-lucide] { width: 16px; height: 16px; }
  .terminal-library-page .terminal-card-title { flex: 1; min-width: 0; }
  .terminal-library-page .terminal-card-name {
    font-size: var(--fs-13, 13px);
    font-weight: 500;
    color: var(--text-primary, #e5e7eb);
    line-height: 1.4;
    margin-bottom: 2px;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }
  .terminal-library-page .terminal-card-spec {
    font-size: 11px;
    color: var(--text-tertiary, #6b7280);
    line-height: 1.3;
  }
  .terminal-library-page .terminal-card-body {
    display: flex;
    flex-direction: column;
    gap: 4px;
  }
  .terminal-library-page .terminal-card-row {
    display: flex;
    justify-content: space-between;
    font-size: 12px;
    line-height: 1.4;
  }
  .terminal-library-page .terminal-card-row .row-label {
    color: var(--text-tertiary, #6b7280);
    flex-shrink: 0;
  }
  .terminal-library-page .terminal-card-row .row-value {
    color: var(--text-secondary, #9ca3af);
    text-align: right;
    max-width: 60%;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }
  .terminal-library-page .terminal-card-footer {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding-top: 8px;
    border-top: 1px solid var(--border-color, #2a3142);
  }
  .terminal-library-page .terminal-card-arrow {
    color: var(--text-tertiary, #6b7280);
    transition: transform 0.2s;
  }
  .terminal-library-page .terminal-card:hover .terminal-card-arrow {
    color: var(--primary, #3b82f6);
    transform: translateX(2px);
  }

  /* 列表视图 */
  .terminal-library-page .terminal-table {
    width: 100%;
    border-collapse: collapse;
    font-size: var(--fs-13, 13px);
  }
  .terminal-library-page .terminal-table thead th {
    text-align: left;
    padding: 10px 12px;
    background: var(--bg-elevated, rgba(255,255,255,0.02));
    color: var(--text-tertiary, #6b7280);
    font-weight: 500;
    font-size: 12px;
    border-bottom: 1px solid var(--border-color, #2a3142);
    white-space: nowrap;
  }
  .terminal-library-page .terminal-table tbody tr {
    border-bottom: 1px solid var(--border-color, #2a3142);
    cursor: pointer;
    transition: background 0.15s;
  }
  .terminal-library-page .terminal-table tbody tr:hover {
    background: var(--bg-hover, rgba(59, 130, 246, 0.05));
  }
  .terminal-library-page .terminal-table td {
    padding: 10px 12px;
    color: var(--text-secondary, #9ca3af);
    vertical-align: middle;
  }
  .terminal-library-page .terminal-table .col-name {
    display: flex;
    align-items: center;
    gap: 6px;
    color: var(--text-primary, #e5e7eb);
    font-weight: 500;
  }
  .terminal-library-page .terminal-table .row-icon {
    width: 14px; height: 14px;
    color: var(--primary, #3b82f6);
    flex-shrink: 0;
  }
  .terminal-library-page .terminal-table .col-action [data-lucide] {
    width: 14px; height: 14px;
    color: var(--text-tertiary);
  }
  .terminal-library-page .terminal-table .col-material,
  .terminal-library-page .terminal-table .col-thickness,
  .terminal-library-page .terminal-table .col-current {
    white-space: nowrap;
  }

  /* 骨架屏 */
  .terminal-library-page .skeleton-grid {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(260px, 1fr));
    gap: 12px;
  }
  .terminal-library-page .skeleton-card {
    background: var(--bg-elevated, rgba(255,255,255,0.02));
    border: 1px solid var(--border-color, #2a3142);
    border-radius: var(--radius-md, 6px);
    padding: 12px;
    height: 140px;
  }
  .terminal-library-page .skeleton-line {
    height: 12px;
    background: linear-gradient(90deg, var(--bg-muted, rgba(255,255,255,0.04)) 25%, var(--bg-hover, rgba(255,255,255,0.08)) 50%, var(--bg-muted, rgba(255,255,255,0.04)) 75%);
    background-size: 200% 100%;
    animation: skeleton-shimmer 1.5s infinite;
    border-radius: 4px;
    margin-bottom: 8px;
  }
  .terminal-library-page .skeleton-title { width: 60%; height: 16px; margin-bottom: 12px; }
  .terminal-library-page .skeleton-short { width: 40%; }
  @keyframes skeleton-shimmer {
    0% { background-position: 200% 0; }
    100% { background-position: -200% 0; }
  }

  /* ============== 详情抽屉 ============== */
  .terminal-library-page .detail-drawer-backdrop {
    position: fixed;
    inset: 0;
    background: rgba(0, 0, 0, 0.5);
    z-index: 1000;
  }
  .terminal-library-page .detail-drawer {
    position: fixed;
    top: 0; right: 0; bottom: 0;
    width: 480px;
    max-width: 90vw;
    background: var(--bg-card, #1a2030);
    border-left: 1px solid var(--border-color, #2a3142);
    box-shadow: -8px 0 24px rgba(0, 0, 0, 0.3);
    z-index: 1001;
    display: flex;
    flex-direction: column;
    overflow: hidden;
  }
  .terminal-library-page .detail-enter-start,
  .terminal-library-page .detail-leave-end {
    transform: translateX(100%);
    opacity: 0;
  }
  .terminal-library-page .detail-enter-end,
  .terminal-library-page .detail-leave-start {
    transform: translateX(0);
    opacity: 1;
  }
  .terminal-library-page .detail-content {
    display: flex;
    flex-direction: column;
    height: 100%;
    overflow: hidden;
  }
  .terminal-library-page .detail-header {
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
    padding: 16px 20px;
    border-bottom: 1px solid var(--border-color, #2a3142);
    flex-shrink: 0;
  }
  .terminal-library-page .detail-header-title {
    display: flex;
    gap: 12px;
    align-items: flex-start;
    flex: 1;
    min-width: 0;
  }
  .terminal-library-page .detail-icon {
    width: 40px; height: 40px;
    border-radius: var(--radius-md, 6px);
    background: var(--primary-bg, rgba(59, 130, 246, 0.15));
    color: var(--primary, #3b82f6);
    display: flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
  }
  .terminal-library-page .detail-icon [data-lucide] { width: 20px; height: 20px; }
  .terminal-library-page .detail-title-text { flex: 1; min-width: 0; }
  .terminal-library-page .detail-title-text h2 {
    font-size: 16px;
    color: var(--text-primary, #e5e7eb);
    margin: 0 0 4px 0;
    font-weight: 600;
  }
  .terminal-library-page .detail-breadcrumb {
    display: flex;
    align-items: center;
    gap: 4px;
    font-size: 11px;
    color: var(--text-tertiary, #6b7280);
  }
  .terminal-library-page .breadcrumb-sep { width: 10px; height: 10px; }
  .terminal-library-page .breadcrumb-item.current { color: var(--primary, #3b82f6); }

  .terminal-library-page .detail-body {
    flex: 1;
    overflow-y: auto;
    padding: 16px 20px;
  }
  .terminal-library-page .detail-section {
    margin-bottom: 20px;
  }
  .terminal-library-page .detail-section-title {
    display: flex;
    align-items: center;
    gap: 8px;
    font-size: 13px;
    font-weight: 600;
    color: var(--text-primary, #e5e7eb);
    margin-bottom: 10px;
    padding-bottom: 6px;
    border-bottom: 1px solid var(--border-color, #2a3142);
  }
  .terminal-library-page .detail-section-title [data-lucide] {
    width: 14px; height: 14px;
    color: var(--primary, #3b82f6);
  }
  .terminal-library-page .detail-section-body {
    display: flex;
    flex-direction: column;
    gap: 8px;
  }
  .terminal-library-page .detail-row {
    display: flex;
    gap: 12px;
    font-size: 13px;
    line-height: 1.5;
  }
  .terminal-library-page .detail-label {
    width: 90px;
    flex-shrink: 0;
    color: var(--text-tertiary, #6b7280);
  }
  .terminal-library-page .detail-value {
    flex: 1;
    color: var(--text-secondary, #9ca3af);
    word-break: break-word;
  }
  .terminal-library-page .detail-list {
    list-style: none;
    padding: 0;
    margin: 0;
  }
  .terminal-library-page .detail-list li {
    display: flex;
    align-items: flex-start;
    gap: 8px;
    padding: 6px 0;
    font-size: 13px;
    color: var(--text-secondary, #9ca3af);
    line-height: 1.5;
  }
  .terminal-library-page .detail-list .list-bullet {
    width: 14px; height: 14px;
    color: var(--success, #10b981);
    flex-shrink: 0;
    margin-top: 2px;
  }
  .terminal-library-page .defect-tags {
    display: flex;
    flex-wrap: wrap;
    gap: 6px;
  }

  .terminal-library-page .detail-footer {
    padding: 12px 20px;
    border-top: 1px solid var(--border-color, #2a3142);
    display: flex;
    justify-content: flex-end;
    gap: 8px;
    flex-shrink: 0;
  }
  .terminal-library-page .detail-loading {
    flex: 1;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    gap: 12px;
    color: var(--text-tertiary);
    font-size: 13px;
  }

  /* 响应式 */
  @media (max-width: 1024px) {
    .terminal-library-page .library-layout {
      grid-template-columns: 1fr;
    }
    .terminal-library-page .library-sidebar {
      position: static;
      max-height: none;
    }
  }
  @media (max-width: 640px) {
    .terminal-library-page .terminal-grid {
      grid-template-columns: 1fr;
    }
    .terminal-library-page .detail-drawer {
      width: 100vw;
    }
  }
  `;
  document.head.appendChild(style);
})();
