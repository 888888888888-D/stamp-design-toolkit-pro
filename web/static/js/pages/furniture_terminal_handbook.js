/* furniture_terminal_handbook 页面 —— 小家具专用端子选型与设计手册
 *
 * 调用 API（/api/furniture_terminal/*）：
 *   GET /meta                   手册元信息与统计
 *   GET /series                 全部系列概览
 *   GET /series/<id>            系列详情
 *   GET /design_points          全部设计要点
 *   GET /strip_layouts          全部料带排版
 *   GET /special_designs        全部特殊端子结构
 *   GET /die_materials          模具材料建议
 *   GET /assemblies             装配示意
 *   GET /bom                    完整 BOM
 *   GET /topology               系统拓扑
 *   GET /quality                质量标准
 *   GET /search?q=keyword       联合搜索
 *
 * 8 个 Tab：选型 / 设计 / 排版 / 模具 / 装配 / BOM / 拓扑 / 质量
 */

function furnitureTerminalHandbookPage() {
  return {
    /* ===== 状态 ===== */
    loading: false,
    activeTab: 'series',
    searchKeyword: '',
    _searchTimer: null,
    _loadedTabs: new Set(),

    /* ===== 数据 ===== */
    meta: { version: '1.0', applicable_fields: [], chapters: [], stats: {} },
    stats: { total_series: 0, total_terminals: 0, total_bom_items: 0 },
    seriesList: [],
    seriesFilter: '',
    designPoints: [],
    stripLayouts: [],
    specialDesigns: [],
    dieMaterials: {},
    assemblies: [],
    bomList: [],
    bomFilter: '',
    topology: {},
    quality: { standards: [], common_issues: [] },

    /* ===== 搜索结果 ===== */
    searchResults: { terminals: [], bom: [], count: 0 },

    /* ===== 详情抽屉 ===== */
    detailOpen: false,
    detailData: null,
    detailType: 'series', // 'series' | 'bom'

    /* ===== 图纸查看器 ===== */
    drawingViewerOpen: false,
    drawingViewerData: null,

    /* ===== Tab 定义 ===== */
    tabs: [
      { key: 'series',    label: '端子选型', icon: 'layers',          desc: '7 大系列端子全名录',     count: null },
      { key: 'design',    label: '设计要点', icon: 'ruler',            desc: '各系列详细设计参数',     count: null },
      { key: 'strip',     label: '料带排版', icon: 'layout-template',  desc: '高速冲压料带排版图',     count: null },
      { key: 'mold',      label: '模具材料', icon: 'hammer',           desc: '模具材料与热处理',       count: null },
      { key: 'assembly',  label: '装配示意', icon: 'workflow',         desc: '端子装配与特殊结构',     count: null },
      { key: 'bom',       label: 'BOM 清单', icon: 'list-checks',      desc: '全系列完整 BOM 物料',    count: null },
      { key: 'topology',  label: '系统拓扑', icon: 'share-2',          desc: '智能小家具连接拓扑',     count: null },
      { key: 'quality',   label: '质量标准', icon: 'badge-check',      desc: '压接质量与常见问题',     count: null },
    ],

    /* ===== BOM 系列分组（硬编码与数据源同步） ===== */
    bomSeriesGroups: ['110', '187', '205', '250', '312', '375', '辅助'],
    get bomFilterChips() {
      return (this.bomSeriesGroups || []).map((g, i) => ({ key: g, label: g }));
    },

    /* ============================================================
       生命周期
       ============================================================ */
    async init() {
      await this.loadMeta();
      await this.loadAll();
    },

    destroy() {
      if (this._searchTimer) {
        clearTimeout(this._searchTimer);
        this._searchTimer = null;
      }
    },

    /* ============================================================
       数据加载
       ============================================================ */
    async loadMeta() {
      try {
        const data = await API.get('/api/furniture_terminal/meta');
        this.meta = {
          version: data.version || '1.0',
          applicable_fields: data.applicable_fields || [],
          chapters: data.chapters || [],
          stats: data.stats || {},
        };
        this.stats = data.stats || this.stats;
      } catch (e) {
        console.error('[furniture_handbook] 加载元信息失败:', e);
      }
    },

    async loadAll() {
      this.loading = true;
      // 并行加载全部 Tab 数据（一次性加载，后续切换 Tab 无延迟）
      const tasks = [
        this.loadSeries(),
        this.loadDesignPoints(),
        this.loadStripLayouts(),
        this.loadSpecialDesigns(),
        this.loadDieMaterials(),
        this.loadAssemblies(),
        this.loadBom(),
        this.loadTopology(),
        this.loadQuality(),
      ];
      await Promise.allSettled(tasks);
      this.loading = false;
      // 更新 Tab 计数
      this._updateTabCounts();
    },

    async loadSeries() {
      try {
        const data = await API.get('/api/furniture_terminal/series');
        this.seriesList = data.series || [];
      } catch (e) {
        console.error('[furniture_handbook] 加载系列失败:', e);
        this.seriesList = [];
      }
    },

    async loadDesignPoints() {
      try {
        const data = await API.get('/api/furniture_terminal/design_points');
        this.designPoints = data.items || [];
      } catch (e) {
        console.error('[furniture_handbook] 加载设计要点失败:', e);
        this.designPoints = [];
      }
    },

    async loadStripLayouts() {
      try {
        const data = await API.get('/api/furniture_terminal/strip_layouts');
        this.stripLayouts = data.layouts || [];
      } catch (e) {
        console.error('[furniture_handbook] 加载排版方案失败:', e);
        this.stripLayouts = [];
      }
    },

    async loadSpecialDesigns() {
      try {
        const data = await API.get('/api/furniture_terminal/special_designs');
        this.specialDesigns = data.items || [];
      } catch (e) {
        console.error('[furniture_handbook] 加载特殊端子结构失败:', e);
        this.specialDesigns = [];
      }
    },

    async loadDieMaterials() {
      try {
        this.dieMaterials = await API.get('/api/furniture_terminal/die_materials');
      } catch (e) {
        console.error('[furniture_handbook] 加载模具材料失败:', e);
        this.dieMaterials = {};
      }
    },

    async loadAssemblies() {
      try {
        const data = await API.get('/api/furniture_terminal/assemblies');
        this.assemblies = data.items || [];
      } catch (e) {
        console.error('[furniture_handbook] 加载装配示意失败:', e);
        this.assemblies = [];
      }
    },

    async loadBom() {
      try {
        const data = await API.get('/api/furniture_terminal/bom');
        this.bomList = data.items || [];
      } catch (e) {
        console.error('[furniture_handbook] 加载 BOM 失败:', e);
        this.bomList = [];
      }
    },

    async loadTopology() {
      try {
        this.topology = await API.get('/api/furniture_terminal/topology');
      } catch (e) {
        console.error('[furniture_handbook] 加载拓扑失败:', e);
        this.topology = {};
      }
    },

    async loadQuality() {
      try {
        this.quality = await API.get('/api/furniture_terminal/quality');
      } catch (e) {
        console.error('[furniture_handbook] 加载质量标准失败:', e);
        this.quality = { standards: [], common_issues: [] };
      }
    },

    _updateTabCounts() {
      const map = {
        series: this.seriesList.length,
        design: this.designPoints.length,
        strip: this.stripLayouts.length,
        assembly: this.assemblies.length,
        bom: this.bomList.length,
      };
      this.tabs.forEach(t => {
        t.count = map[t.key] !== undefined ? map[t.key] : null;
      });
    },

    /* ============================================================
       Tab 切换
       ============================================================ */
    switchTab(key) {
      if (this.activeTab === key) return;
      this.activeTab = key;
      this._loadedTabs.add(key);
      // 切换 Tab 时重新渲染图标（Tab 内可能含动态图标）
      this.$nextTick(() => {
        if (window.lucide) lucide.createIcons();
      });
    },

    /* ============================================================
       搜索
       ============================================================ */
    onSearch() {
      if (this._searchTimer) clearTimeout(this._searchTimer);
      this._searchTimer = setTimeout(() => this._doSearch(), 300);
    },

    async _doSearch() {
      const kw = (this.searchKeyword || '').trim();
      if (!kw) {
        this.searchResults = { terminals: [], bom: [], count: 0 };
        return;
      }
      try {
        const data = await API.get(`/api/furniture_terminal/search?q=${encodeURIComponent(kw)}`);
        this.searchResults = {
          terminals: data.terminals || [],
          bom: data.bom || [],
          count: data.count || 0,
        };
      } catch (e) {
        console.error('[furniture_handbook] 搜索失败:', e);
        if (window.Toast) Toast.error('搜索失败');
      }
    },

    clearSearch() {
      this.searchKeyword = '';
      this.searchResults = { terminals: [], bom: [], count: 0 };
    },

    /* ============================================================
       跳转：搜索结果 → 对应 Tab + 详情
       ============================================================ */
    async jumpToTerminal(t) {
      this.clearSearch();
      this.activeTab = 'series';
      await this.$nextTick();
      if (t.series_id) {
        await this.openSeriesDetail(t.series_id);
      }
    },

    async jumpToBom(b) {
      this.clearSearch();
      this.activeTab = 'bom';
      await this.$nextTick();
      this.openBomDetail(b);
    },

    jumpToChapter(idx) {
      // 章节 → Tab 映射（手册 9 章 → 8 Tab，章节 4 合并到装配 Tab）
      const map = ['series', 'design', 'strip', 'assembly', 'mold', 'assembly', 'bom', 'topology', 'quality'];
      const target = map[idx] || 'series';
      this.switchTab(target);
    },

    /* ============================================================
       计算属性：筛选
       ============================================================ */
    get filteredSeries() {
      if (!this.seriesFilter) return this.seriesList;
      return this.seriesList.filter(s => s.id === this.seriesFilter);
    },

    get filteredBom() {
      if (!this.bomFilter) return this.bomList;
      return this.bomList.filter(b => b.series === this.bomFilter);
    },

    /* ============================================================
       详情抽屉
       ============================================================ */
    async openSeriesDetail(seriesId) {
      this.detailOpen = true;
      this.detailType = 'series';
      this.detailData = null;
      try {
        const data = await API.get(`/api/furniture_terminal/series/${seriesId}`);
        this.detailData = data;
      } catch (e) {
        console.error('[furniture_handbook] 加载系列详情失败:', e);
        if (window.Toast) Toast.error('加载系列详情失败');
        this.detailOpen = false;
      }
    },

    openBomDetail(b) {
      this.detailOpen = true;
      this.detailType = 'bom';
      this.detailData = { ...b };
    },

    closeDetail() {
      this.detailOpen = false;
      setTimeout(() => { this.detailData = null; }, 250);
    },

    viewDrawing(d) {
      this.drawingViewerData = { ...d };
      this.drawingViewerOpen = true;
    },

    goToDrawingLibrary(detailData) {
      let seriesId = '';
      if (detailData && detailData.code) {
        const m = String(detailData.code).match(/^(\d{3})/);
        if (m) seriesId = m[1];
      }
      if (detailData && detailData.insert_width_mm) {
        const w = detailData.insert_width_mm;
        const map = { 2.8: '110', 4.75: '187', 5.2: '205', 6.35: '250', 7.92: '312', 9.5: '375' };
        for (const k in map) {
          if (Math.abs(parseFloat(w) - parseFloat(k)) < 0.01) {
            seriesId = map[k];
            break;
          }
        }
      }
      try {
        if (seriesId) {
          sessionStorage.setItem('terminal_drawings_filter', JSON.stringify({ series: seriesId }));
        }
      } catch (e) {}
      this.closeDetail();
      if (window.App && App.navigate) {
        App.navigate('terminal_drawings');
      } else {
        location.hash = '#/terminal_drawings';
      }
    },

    closeDrawingViewer() {
      this.drawingViewerOpen = false;
      setTimeout(() => { this.drawingViewerData = null; }, 200);
    },

    useInDesign() {
      if (!this.detailData || this.detailType !== 'bom') return;
      try {
        const ctx = {
          terminal_code: this.detailData.code,
          terminal_name: this.detailData.name,
          series: this.detailData.series,
          material: this.detailData.material || '',
          plating: this.detailData.plating || '',
          wire_range: this.detailData.wire_range || '',
          thickness: this.detailData.thickness || '',
        };
        sessionStorage.setItem('terminal_design_preset', JSON.stringify(ctx));
      } catch (e) {
        console.warn('sessionStorage 写入失败', e);
      }
      this.closeDetail();
      if (window.App && App.navigate) {
        App.navigate('terminal_design');
      } else {
        location.hash = '#/terminal_design';
      }
    },

    /* ============================================================
       UI 辅助函数
       ============================================================ */

    /** 颜色 → CSS 类 */
    colorClass(color) {
      if (!color) return '';
      const c = String(color).toLowerCase();
      if (c.includes('红') || c.includes('red')) return 'dot-red';
      if (c.includes('蓝') || c.includes('blue')) return 'dot-blue';
      if (c.includes('黄') || c.includes('yellow')) return 'dot-yellow';
      if (c.includes('绿') || c.includes('green')) return 'dot-green';
      if (c.includes('黑') || c.includes('black')) return 'dot-black';
      if (c.includes('灰') || c.includes('gray')) return 'dot-gray';
      if (c.includes('透明')) return 'dot-clear';
      return 'dot-default';
    },

    /** 尺寸字段名 → 中文 */
    dimensionLabel(key) {
      const map = {
        insert_width_mm: '插片宽度(mm)',
        insert_width_tolerance_mm: '宽度公差(mm)',
        thickness_mm: '料厚(mm)',
        thickness_tolerance_mm: '料厚公差(mm)',
        total_length_mm: '总长度(mm)',
        total_length_tolerance_mm: '长度公差(mm)',
        lock_bump_height_mm: '锁扣凸高(mm)',
        shoulder_width_mm: '定位肩宽(mm)',
        shoulder_distance_from_front_mm: '肩距前端(mm)',
        lock_distance_from_front_mm: '锁扣距前端(mm)',
        lock_height_mm: '锁扣高(mm)',
        lock_height_tolerance_mm: '锁扣高公差(mm)',
        lock_width_mm: '锁扣宽(mm)',
        lock_chamfer_mm: '锁扣倒角',
        head_chamfer: '头部倒角',
        core_slot_width_mm: '线芯槽宽(mm)',
        insulation_slot_width_mm: '绝缘皮槽宽(mm)',
        anti_skid_rib_height_mm: '防滑筋高(mm)',
        flag_bend_inner_radius_mm: '旗形折弯内角R(mm)',
        flag_bend_distance_mm: '折弯点距压接区(mm)',
        flag_bend_radius_mm: '旗形折弯R(mm)',
        head_width_mm: '头部宽(mm)',
      };
      return map[key] || key;
    },

    /** 格式化尺寸值（数字加单位提示） */
    formatDim(val) {
      if (val === null || val === undefined || val === '') return '—';
      return String(val);
    },
  };
}

/* ============================================================
   小家具端子手册页专用样式（作用域：.furniture-handbook-page）
   ============================================================ */
(function injectStyles() {
  if (document.getElementById('furniture-handbook-styles')) return;
  const style = document.createElement('style');
  style.id = 'furniture-handbook-styles';
  style.textContent = `
  .furniture-handbook-page {
    display: flex;
    flex-direction: column;
    gap: 12px;
    height: 100%;
  }

  /* ====== 页头 ====== */
  .furniture-handbook-page .page-header {
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
    gap: 16px;
    padding: 16px 20px;
    background: var(--bg-card, #1a2030);
    border: 1px solid var(--border-color, #2a3142);
    border-radius: var(--radius-md, 8px);
  }
  .furniture-handbook-page .page-header-title {
    display: flex;
    gap: 12px;
    align-items: flex-start;
  }
  .furniture-handbook-page .page-header-title > [data-lucide] {
    width: 24px; height: 24px;
    color: var(--primary, #3b82f6);
    flex-shrink: 0;
    margin-top: 2px;
  }
  .furniture-handbook-page .page-header-title h1 {
    margin: 0 0 4px 0;
    font-size: 18px;
    font-weight: 600;
    color: var(--text-primary, #e5e7eb);
  }
  .furniture-handbook-page .page-header-subtitle {
    display: flex;
    gap: 8px;
    align-items: center;
    font-size: 12px;
    color: var(--text-tertiary, #6b7280);
  }
  .furniture-handbook-page .version-tag {
    background: var(--primary-bg, rgba(59, 130, 246, 0.15));
    color: var(--primary, #3b82f6);
    padding: 1px 8px;
    border-radius: 10px;
    font-size: 11px;
    font-weight: 600;
  }
  .furniture-handbook-page .page-header-actions {
    display: flex;
    gap: 8px;
    align-items: center;
  }

  /* ====== 搜索框 ====== */
  .furniture-handbook-page .search-box {
    position: relative;
    display: flex;
    align-items: center;
    background: var(--bg-elevated, #1e2533);
    border: 1px solid var(--border-color, #2a3142);
    border-radius: var(--radius-md, 6px);
    padding: 0 10px;
    height: 32px;
    min-width: 320px;
    transition: border-color 0.2s;
  }
  .furniture-handbook-page .search-box:focus-within {
    border-color: var(--primary, #3b82f6);
  }
  .furniture-handbook-page .search-box [data-lucide] {
    width: 14px; height: 14px;
    color: var(--text-tertiary, #6b7280);
    flex-shrink: 0;
  }
  .furniture-handbook-page .search-input {
    flex: 1;
    background: transparent;
    border: none;
    outline: none;
    color: var(--text-primary, #e5e7eb);
    font-size: var(--fs-13, 13px);
    padding: 0 8px;
    height: 100%;
  }
  .furniture-handbook-page .search-clear {
    background: transparent;
    border: none;
    color: var(--text-tertiary);
    cursor: pointer;
    padding: 2px;
    display: flex;
    align-items: center;
  }
  .furniture-handbook-page .search-clear [data-lucide] { width: 12px; height: 12px; }

  /* ====== 适用领域横幅 ====== */
  .furniture-handbook-page .applicable-banner {
    display: flex;
    align-items: center;
    gap: 8px;
    padding: 10px 16px;
    background: var(--bg-card, #1a2030);
    border: 1px solid var(--border-color, #2a3142);
    border-left: 3px solid var(--primary, #3b82f6);
    border-radius: var(--radius-md, 8px);
    font-size: 12px;
    color: var(--text-secondary, #9ca3af);
    flex-wrap: wrap;
  }
  .furniture-handbook-page .applicable-banner [data-lucide] {
    width: 14px; height: 14px;
    color: var(--primary, #3b82f6);
  }
  .furniture-handbook-page .banner-label {
    color: var(--text-tertiary, #6b7280);
    margin-right: 4px;
  }
  .furniture-handbook-page .banner-tag {
    background: var(--bg-elevated, rgba(255,255,255,0.04));
    color: var(--text-secondary, #9ca3af);
    padding: 2px 8px;
    border-radius: 4px;
    font-size: 11px;
  }

  /* ====== Tab 导航（紧凑下划线风格） ====== */
  .furniture-handbook-page .handbook-tabs {
    display: flex;
    gap: 4px;
    padding: 0 4px;
    margin-top: 8px;
    background: var(--bg-card, #1a2030);
    border: 1px solid var(--border-color, #2a3142);
    border-radius: var(--radius-md, 8px);
    overflow-x: auto;
    flex-shrink: 0;
    -webkit-mask-image: linear-gradient(to right, #000 calc(100% - 32px), transparent 100%);
    mask-image: linear-gradient(to right, #000 calc(100% - 32px), transparent 100%);
  }
  .furniture-handbook-page .handbook-tab {
    display: flex;
    align-items: center;
    gap: 6px;
    padding: 10px 14px;
    background: transparent;
    border: none;
    border-bottom: 2px solid transparent;
    color: var(--text-secondary, #9ca3af);
    font-size: 13px;
    cursor: pointer;
    white-space: nowrap;
    transition: all 0.2s;
    position: relative;
  }
  .furniture-handbook-page .handbook-tab:hover {
    color: var(--text-primary, #e5e7eb);
    background: var(--bg-hover, rgba(59, 130, 246, 0.05));
  }
  .furniture-handbook-page .handbook-tab.active {
    color: var(--primary, #3b82f6);
    border-bottom-color: var(--primary, #3b82f6);
    font-weight: 500;
  }
  .furniture-handbook-page .handbook-tab [data-lucide] {
    width: 14px; height: 14px;
    flex-shrink: 0;
  }
  .furniture-handbook-page .tab-count {
    background: var(--bg-muted, rgba(255,255,255,0.06));
    color: var(--text-tertiary);
    font-size: 10px;
    padding: 1px 6px;
    border-radius: 8px;
    min-width: 18px;
    text-align: center;
  }
  .furniture-handbook-page .handbook-tab.active .tab-count {
    background: var(--primary, #3b82f6);
    color: #fff;
  }

  /* ====== 搜索结果浮层 ====== */
  .furniture-handbook-page .search-result-panel {
    background: var(--bg-card, #1a2030);
    border: 1px solid var(--primary, #3b82f6);
    border-radius: var(--radius-md, 8px);
    overflow: hidden;
    flex-shrink: 0;
  }
  .furniture-handbook-page .search-result-header {
    display: flex;
    align-items: center;
    gap: 8px;
    padding: 10px 16px;
    background: var(--primary-bg, rgba(59, 130, 246, 0.1));
    color: var(--primary, #3b82f6);
    font-size: 13px;
    font-weight: 500;
  }
  .furniture-handbook-page .search-result-header [data-lucide] { width: 14px; height: 14px; }
  .furniture-handbook-page .search-result-header button { margin-left: auto; }
  .furniture-handbook-page .search-result-body {
    padding: 12px 16px;
    display: flex;
    flex-direction: column;
    gap: 16px;
    max-height: 280px;
    overflow-y: auto;
  }
  .furniture-handbook-page .search-section-title {
    display: flex;
    align-items: center;
    gap: 6px;
    font-size: 12px;
    color: var(--text-tertiary);
    margin-bottom: 8px;
    font-weight: 500;
  }
  .furniture-handbook-page .search-section-title [data-lucide] { width: 12px; height: 12px; }
  .furniture-handbook-page .search-section-items {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
    gap: 8px;
  }
  .furniture-handbook-page .search-item {
    padding: 8px 10px;
    background: var(--bg-elevated, rgba(255,255,255,0.02));
    border: 1px solid var(--border-color, #2a3142);
    border-radius: var(--radius-sm, 4px);
    cursor: pointer;
    transition: all 0.15s;
  }
  .furniture-handbook-page .search-item:hover {
    border-color: var(--primary, #3b82f6);
    background: var(--bg-hover, rgba(59, 130, 246, 0.05));
  }
  .furniture-handbook-page .search-item-name {
    font-size: 13px;
    color: var(--text-primary, #e5e7eb);
    font-weight: 500;
    margin-bottom: 4px;
  }
  .furniture-handbook-page .search-item-meta {
    display: flex;
    gap: 6px;
    align-items: center;
    flex-wrap: wrap;
    font-size: 11px;
    color: var(--text-tertiary);
  }

  /* ====== Tab 内容区（独立滚动） ====== */
  .furniture-handbook-page .handbook-content {
    flex: 1;
    overflow-y: auto;
    background: var(--bg-card, #1a2030);
    border: 1px solid var(--border-color, #2a3142);
    border-radius: var(--radius-md, 8px);
    padding: 16px 16px 32px;
    min-height: 0;
  }
  .furniture-handbook-page .tab-panel {
    animation: fadeIn 0.2s ease;
  }
  @keyframes fadeIn {
    from { opacity: 0; transform: translateY(4px); }
    to { opacity: 1; transform: translateY(0); }
  }

  /* ====== Tab 工具栏 ====== */
  .furniture-handbook-page .tab-panel-toolbar {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 12px;
    margin-bottom: 12px;
    padding-bottom: 10px;
    border-bottom: 1px solid var(--border-color, #2a3142);
  }
  .furniture-handbook-page .toolbar-left {
    display: flex;
    align-items: center;
    gap: 8px;
  }
  .furniture-handbook-page .toolbar-title {
    font-size: 14px;
    font-weight: 600;
    color: var(--text-primary, #e5e7eb);
  }
  .furniture-handbook-page .series-filter {
    display: flex;
    gap: 4px;
    flex-wrap: wrap;
  }
  .furniture-handbook-page .filter-chip {
    padding: 4px 10px;
    background: var(--bg-elevated, rgba(255,255,255,0.04));
    border: 1px solid var(--border-color, #2a3142);
    border-radius: 12px;
    color: var(--text-secondary, #9ca3af);
    font-size: 12px;
    cursor: pointer;
    transition: all 0.15s;
  }
  .furniture-handbook-page .filter-chip:hover {
    color: var(--text-primary, #e5e7eb);
    border-color: var(--primary, #3b82f6);
  }
  .furniture-handbook-page .filter-chip.active {
    background: var(--primary, #3b82f6);
    color: #fff;
    border-color: var(--primary, #3b82f6);
  }

  /* ====== Tab 1: 系列卡片 ====== */
  .furniture-handbook-page .series-grid {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(320px, 1fr));
    gap: 12px;
  }
  .furniture-handbook-page .series-card {
    background: var(--bg-elevated, rgba(255,255,255,0.02));
    border: 1px solid var(--border-color, #2a3142);
    border-radius: var(--radius-md, 6px);
    padding: 14px;
    cursor: pointer;
    transition: all 0.2s;
    display: flex;
    flex-direction: column;
    gap: 12px;
  }
  .furniture-handbook-page .series-card:hover {
    border-color: var(--primary, #3b82f6);
    transform: translateY(-1px);
    box-shadow: 0 4px 12px rgba(59, 130, 246, 0.12);
  }
  .furniture-handbook-page .series-card-header {
    display: flex;
    align-items: center;
    gap: 12px;
  }
  .furniture-handbook-page .series-card-id {
    width: 48px; height: 48px;
    background: var(--primary-bg, rgba(59, 130, 246, 0.15));
    color: var(--primary, #3b82f6);
    border-radius: var(--radius-md, 6px);
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 14px;
    font-weight: 700;
    flex-shrink: 0;
  }
  .furniture-handbook-page .series-card-title { flex: 1; min-width: 0; }
  .furniture-handbook-page .series-card-name {
    font-size: 14px;
    font-weight: 600;
    color: var(--text-primary, #e5e7eb);
    margin-bottom: 2px;
  }
  .furniture-handbook-page .series-card-subtitle {
    font-size: 12px;
    color: var(--text-tertiary, #6b7280);
  }
  .furniture-handbook-page .series-card-arrow {
    color: var(--text-tertiary, #6b7280);
    transition: transform 0.2s;
  }
  .furniture-handbook-page .series-card:hover .series-card-arrow {
    color: var(--primary, #3b82f6);
    transform: translateX(2px);
  }
  .furniture-handbook-page .series-card-body {
    display: flex;
    flex-direction: column;
    gap: 6px;
  }
  .furniture-handbook-page .series-card-row {
    display: flex;
    justify-content: space-between;
    font-size: 12px;
    line-height: 1.5;
  }
  .furniture-handbook-page .series-card-row .row-label {
    color: var(--text-tertiary, #6b7280);
    flex-shrink: 0;
  }
  .furniture-handbook-page .series-card-row .row-value {
    color: var(--text-secondary, #9ca3af);
    text-align: right;
    max-width: 65%;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  /* ====== Tab 2: 设计要点 ====== */
  .furniture-handbook-page .design-grid {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(380px, 1fr));
    gap: 12px;
  }
  .furniture-handbook-page .design-card {
    background: var(--bg-elevated, rgba(255,255,255,0.02));
    border: 1px solid var(--border-color, #2a3142);
    border-radius: var(--radius-md, 6px);
    overflow: hidden;
  }
  .furniture-handbook-page .design-card-header {
    display: flex;
    align-items: center;
    gap: 8px;
    padding: 12px 14px;
    background: var(--bg-elevated, rgba(255,255,255,0.04));
    border-bottom: 1px solid var(--border-color, #2a3142);
  }
  .furniture-handbook-page .design-card-header [data-lucide] {
    width: 16px; height: 16px;
    color: var(--primary, #3b82f6);
  }
  .furniture-handbook-page .design-card-title {
    font-size: 14px;
    font-weight: 600;
    color: var(--text-primary, #e5e7eb);
  }
  .furniture-handbook-page .design-card-body {
    padding: 14px;
    display: flex;
    flex-direction: column;
    gap: 16px;
  }
  .furniture-handbook-page .design-sub-label {
    font-size: 12px;
    color: var(--text-tertiary, #6b7280);
    margin-bottom: 6px;
    font-weight: 500;
  }
  .furniture-handbook-page .design-list {
    list-style: none;
    padding: 0;
    margin: 0;
  }
  .furniture-handbook-page .design-list li {
    display: flex;
    align-items: flex-start;
    gap: 8px;
    padding: 4px 0;
    font-size: 12px;
    color: var(--text-secondary, #9ca3af);
    line-height: 1.5;
  }
  .furniture-handbook-page .list-bullet {
    width: 12px; height: 12px;
    color: var(--success, #10b981);
    flex-shrink: 0;
    margin-top: 2px;
  }
  .furniture-handbook-page .dim-grid {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(180px, 1fr));
    gap: 4px 12px;
  }
  .furniture-handbook-page .dim-row {
    display: flex;
    justify-content: space-between;
    font-size: 12px;
    padding: 2px 0;
  }
  .furniture-handbook-page .dim-label {
    color: var(--text-tertiary, #6b7280);
  }
  .furniture-handbook-page .dim-value {
    color: var(--text-secondary, #9ca3af);
    font-family: 'Consolas', monospace;
  }
  .furniture-handbook-page .material-text {
    font-size: 12px;
    color: var(--text-secondary, #9ca3af);
    padding: 6px 10px;
    background: var(--bg-elevated, rgba(255,255,255,0.03));
    border-radius: var(--radius-sm, 4px);
  }
  .furniture-handbook-page .material-tags {
    display: flex;
    flex-direction: column;
    gap: 4px;
  }
  .furniture-handbook-page .material-tag-item {
    display: flex;
    justify-content: space-between;
    padding: 4px 10px;
    background: var(--bg-elevated, rgba(255,255,255,0.03));
    border-radius: var(--radius-sm, 4px);
    font-size: 12px;
  }
  .furniture-handbook-page .material-name {
    color: var(--text-primary, #e5e7eb);
    font-weight: 500;
  }
  .furniture-handbook-page .material-feature {
    color: var(--text-tertiary, #6b7280);
  }

  /* ====== Tab 3: 料带排版 ====== */
  .furniture-handbook-page .strip-grid {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(420px, 1fr));
    gap: 12px;
  }
  .furniture-handbook-page .strip-card {
    background: var(--bg-elevated, rgba(255,255,255,0.02));
    border: 1px solid var(--border-color, #2a3142);
    border-radius: var(--radius-md, 6px);
    overflow: hidden;
  }
  .furniture-handbook-page .strip-card-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 12px 14px;
    background: var(--bg-elevated, rgba(255,255,255,0.04));
    border-bottom: 1px solid var(--border-color, #2a3142);
    gap: 12px;
    flex-wrap: wrap;
  }
  .furniture-handbook-page .strip-card-title {
    display: flex;
    align-items: center;
    gap: 8px;
    font-size: 13px;
    font-weight: 600;
    color: var(--text-primary, #e5e7eb);
  }
  .furniture-handbook-page .strip-card-title [data-lucide] {
    width: 16px; height: 16px;
    color: var(--primary, #3b82f6);
  }
  .furniture-handbook-page .strip-card-meta {
    display: flex;
    gap: 6px;
  }
  .furniture-handbook-page .strip-card-body {
    padding: 14px;
    display: flex;
    flex-direction: column;
    gap: 14px;
  }
  .furniture-handbook-page .strip-params {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(140px, 1fr));
    gap: 6px 12px;
  }
  .furniture-handbook-page .param-row {
    display: flex;
    justify-content: space-between;
    font-size: 12px;
    padding: 2px 0;
  }
  .furniture-handbook-page .param-label {
    color: var(--text-tertiary, #6b7280);
  }
  .furniture-handbook-page .param-value {
    color: var(--text-secondary, #9ca3af);
    font-family: 'Consolas', monospace;
  }
  .furniture-handbook-page .stations-label,
  .furniture-handbook-page .kd-label,
  .furniture-handbook-page .ascii-label {
    font-size: 12px;
    color: var(--text-tertiary, #6b7280);
    margin-bottom: 8px;
    font-weight: 500;
  }
  .furniture-handbook-page .stations-flow {
    display: flex;
    flex-direction: column;
    gap: 6px;
  }
  .furniture-handbook-page .station-node {
    display: flex;
    gap: 10px;
    align-items: flex-start;
    padding: 6px 10px;
    background: var(--bg-elevated, rgba(255,255,255,0.03));
    border-radius: var(--radius-sm, 4px);
    border-left: 2px solid var(--primary, #3b82f6);
  }
  .furniture-handbook-page .station-num {
    width: 22px; height: 22px;
    background: var(--primary, #3b82f6);
    color: #fff;
    border-radius: 50%;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 11px;
    font-weight: 600;
    flex-shrink: 0;
  }
  .furniture-handbook-page .station-info { flex: 1; }
  .furniture-handbook-page .station-name {
    font-size: 12px;
    color: var(--text-primary, #e5e7eb);
    font-weight: 500;
    margin-bottom: 2px;
  }
  .furniture-handbook-page .station-desc {
    font-size: 11px;
    color: var(--text-tertiary, #6b7280);
    line-height: 1.4;
  }
  .furniture-handbook-page .kd-grid {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(220px, 1fr));
    gap: 4px 12px;
  }
  .furniture-handbook-page .kd-row {
    display: flex;
    justify-content: space-between;
    font-size: 11px;
    padding: 2px 0;
  }
  .furniture-handbook-page .kd-key {
    color: var(--text-tertiary, #6b7280);
    font-family: 'Consolas', monospace;
  }
  .furniture-handbook-page .kd-val {
    color: var(--text-secondary, #9ca3af);
    font-family: 'Consolas', monospace;
  }
  .furniture-handbook-page .ascii-content {
    background: var(--bg-elevated, rgba(0,0,0,0.3));
    border: 1px solid var(--border-color, #2a3142);
    border-radius: var(--radius-sm, 4px);
    padding: 10px;
    font-family: 'Consolas', 'Courier New', monospace;
    font-size: 11px;
    color: var(--text-secondary, #9ca3af);
    line-height: 1.5;
    white-space: pre-wrap;
    overflow-x: auto;
    margin: 0;
  }

  /* ====== Tab 4: 模具材料 ====== */
  .furniture-handbook-page .mold-sections {
    display: flex;
    flex-direction: column;
    gap: 12px;
  }
  .furniture-handbook-page .mold-card {
    background: var(--bg-elevated, rgba(255,255,255,0.02));
    border: 1px solid var(--border-color, #2a3142);
    border-radius: var(--radius-md, 6px);
    overflow: hidden;
  }
  .furniture-handbook-page .mold-card-header {
    display: flex;
    align-items: center;
    gap: 8px;
    padding: 12px 14px;
    background: var(--bg-elevated, rgba(255,255,255,0.04));
    border-bottom: 1px solid var(--border-color, #2a3142);
    font-size: 14px;
    font-weight: 600;
    color: var(--text-primary, #e5e7eb);
  }
  .furniture-handbook-page .mold-card-header [data-lucide] {
    width: 16px; height: 16px;
    color: var(--primary, #3b82f6);
  }
  .furniture-handbook-page .mold-card-body { padding: 14px; }

  /* 通用表格样式 */
  .furniture-handbook-page .mold-table,
  .furniture-handbook-page .bom-table,
  .furniture-handbook-page .quality-table {
    width: 100%;
    border-collapse: collapse;
    font-size: 12px;
  }
  .furniture-handbook-page .mold-table thead th,
  .furniture-handbook-page .bom-table thead th,
  .furniture-handbook-page .quality-table thead th {
    text-align: left;
    padding: 8px 10px;
    background: var(--bg-elevated, rgba(255,255,255,0.04));
    color: var(--text-tertiary, #6b7280);
    font-weight: 500;
    font-size: 11px;
    border-bottom: 1px solid var(--border-color, #2a3142);
    white-space: nowrap;
    position: sticky;
    top: 0;
    z-index: 1;
  }
  .furniture-handbook-page .mold-table tbody td,
  .furniture-handbook-page .quality-table tbody td {
    padding: 8px 10px;
    color: var(--text-secondary, #9ca3af);
    border-bottom: 1px solid var(--border-color, #2a3142);
    vertical-align: middle;
  }
  .furniture-handbook-page .mold-table tbody tr:hover,
  .furniture-handbook-page .quality-table tbody tr:hover {
    background: var(--bg-hover, rgba(59, 130, 246, 0.05));
  }
  .furniture-handbook-page .col-part { min-width: 160px; }
  .furniture-handbook-page .col-material { min-width: 140px; color: var(--text-primary, #e5e7eb) !important; }
  .furniture-handbook-page .col-hardness { min-width: 100px; font-family: 'Consolas', monospace; }
  .furniture-handbook-page .col-applicable { min-width: 120px; }

  .furniture-handbook-page .mold-tip {
    display: flex;
    align-items: center;
    gap: 8px;
    margin-top: 10px;
    padding: 8px 12px;
    background: rgba(250, 173, 20, 0.08);
    border-left: 3px solid var(--warning, #faad14);
    border-radius: var(--radius-sm, 4px);
    font-size: 12px;
    color: var(--warning, #faad14);
  }
  .furniture-handbook-page .mold-tip [data-lucide] { width: 14px; height: 14px; flex-shrink: 0; }

  .furniture-handbook-page .formula-box {
    display: flex;
    align-items: center;
    gap: 10px;
    padding: 10px 14px;
    background: var(--bg-elevated, rgba(0,0,0,0.3));
    border: 1px solid var(--border-color, #2a3142);
    border-radius: var(--radius-sm, 4px);
    margin-bottom: 12px;
  }
  .furniture-handbook-page .formula-label {
    font-size: 11px;
    color: var(--text-tertiary);
    padding: 2px 8px;
    background: var(--primary-bg, rgba(59, 130, 246, 0.15));
    color: var(--primary, #3b82f6);
    border-radius: 4px;
    font-weight: 600;
  }
  .furniture-handbook-page .formula-value {
    font-family: 'Consolas', monospace;
    font-size: 13px;
    color: var(--text-primary, #e5e7eb);
  }
  .furniture-handbook-page .formula-grid {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(260px, 1fr));
    gap: 6px 12px;
  }
  .furniture-handbook-page .formula-row {
    display: flex;
    justify-content: space-between;
    padding: 4px 0;
    font-size: 12px;
    border-bottom: 1px dashed var(--border-color, #2a3142);
  }
  .furniture-handbook-page .formula-key {
    color: var(--text-tertiary, #6b7280);
  }
  .furniture-handbook-page .formula-val {
    color: var(--text-secondary, #9ca3af);
    text-align: right;
  }

  .furniture-handbook-page .treatment-grid {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(220px, 1fr));
    gap: 8px;
  }
  .furniture-handbook-page .treatment-item {
    padding: 10px 12px;
    background: var(--bg-elevated, rgba(255,255,255,0.03));
    border: 1px solid var(--border-color, #2a3142);
    border-radius: var(--radius-sm, 4px);
  }
  .furniture-handbook-page .treatment-name {
    font-size: 13px;
    font-weight: 500;
    color: var(--primary, #3b82f6);
    margin-bottom: 4px;
  }
  .furniture-handbook-page .treatment-purpose {
    font-size: 12px;
    color: var(--text-secondary, #9ca3af);
  }

  /* ====== Tab 5: 装配示意 ====== */
  .furniture-handbook-page .assembly-grid {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(380px, 1fr));
    gap: 12px;
    margin-bottom: 20px;
  }
  .furniture-handbook-page .assembly-card {
    background: var(--bg-elevated, rgba(255,255,255,0.02));
    border: 1px solid var(--border-color, #2a3142);
    border-radius: var(--radius-md, 6px);
    overflow: hidden;
  }
  .furniture-handbook-page .assembly-card-header {
    padding: 12px 14px;
    background: var(--bg-elevated, rgba(255,255,255,0.04));
    border-bottom: 1px solid var(--border-color, #2a3142);
  }
  .furniture-handbook-page .assembly-title-wrap {
    display: flex;
    gap: 10px;
    align-items: flex-start;
  }
  .furniture-handbook-page .assembly-title-wrap [data-lucide] {
    width: 18px; height: 18px;
    color: var(--primary, #3b82f6);
    flex-shrink: 0;
    margin-top: 2px;
  }
  .furniture-handbook-page .assembly-title {
    font-size: 14px;
    font-weight: 600;
    color: var(--text-primary, #e5e7eb);
    margin-bottom: 2px;
  }
  .furniture-handbook-page .assembly-scenario {
    font-size: 12px;
    color: var(--text-tertiary, #6b7280);
  }
  .furniture-handbook-page .assembly-card-body { padding: 14px; }
  .furniture-handbook-page .assembly-steps {
    list-style: none;
    padding: 0;
    margin: 0;
    counter-reset: step;
  }
  .furniture-handbook-page .step-item {
    display: flex;
    gap: 10px;
    align-items: flex-start;
    padding: 8px 0;
    font-size: 13px;
    color: var(--text-secondary, #9ca3af);
    line-height: 1.5;
    border-bottom: 1px dashed var(--border-color, #2a3142);
  }
  .furniture-handbook-page .step-item:last-child { border-bottom: none; }
  .furniture-handbook-page .step-num {
    width: 22px; height: 22px;
    background: var(--primary-bg, rgba(59, 130, 246, 0.15));
    color: var(--primary, #3b82f6);
    border-radius: 50%;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 11px;
    font-weight: 600;
    flex-shrink: 0;
  }
  .furniture-handbook-page .step-text { flex: 1; }

  .furniture-handbook-page .special-design-section { margin-top: 8px; }
  .furniture-handbook-page .section-divider {
    display: flex;
    align-items: center;
    gap: 12px;
    margin: 16px 0 12px 0;
    color: var(--text-tertiary, #6b7280);
    font-size: 13px;
    font-weight: 500;
  }
  .furniture-handbook-page .section-divider::before,
  .furniture-handbook-page .section-divider::after {
    content: '';
    flex: 1;
    height: 1px;
    background: var(--border-color, #2a3142);
  }
  .furniture-handbook-page .special-grid {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(320px, 1fr));
    gap: 12px;
  }
  .furniture-handbook-page .special-card {
    background: var(--bg-elevated, rgba(255,255,255,0.02));
    border: 1px solid var(--border-color, #2a3142);
    border-left: 3px solid var(--primary, #3b82f6);
    border-radius: var(--radius-md, 6px);
    overflow: hidden;
  }
  .furniture-handbook-page .special-card-header {
    display: flex;
    align-items: center;
    gap: 8px;
    padding: 10px 14px;
    font-size: 13px;
    font-weight: 600;
    color: var(--text-primary, #e5e7eb);
  }
  .furniture-handbook-page .special-card-header [data-lucide] {
    width: 14px; height: 14px;
    color: var(--primary, #3b82f6);
  }
  .furniture-handbook-page .special-card-body { padding: 0 14px 12px 14px; }
  .furniture-handbook-page .special-list {
    list-style: none;
    padding: 0;
    margin: 0;
  }
  .furniture-handbook-page .special-list li {
    display: flex;
    align-items: flex-start;
    gap: 8px;
    padding: 4px 0;
    font-size: 12px;
    color: var(--text-secondary, #9ca3af);
    line-height: 1.5;
  }

  /* ====== Tab 6: BOM 表格 ====== */
  .furniture-handbook-page .bom-table-wrap {
    overflow-x: auto;
    border: 1px solid var(--border-color, #2a3142);
    border-radius: var(--radius-md, 6px);
    max-height: calc(100vh - 320px);
    overflow-y: auto;
  }
  .furniture-handbook-page .bom-table tbody tr {
    border-bottom: 1px solid var(--border-color, #2a3142);
    cursor: pointer;
    transition: background 0.15s;
  }
  .furniture-handbook-page .bom-table tbody tr:hover {
    background: var(--bg-hover, rgba(59, 130, 246, 0.05));
  }
  .furniture-handbook-page .bom-table td {
    padding: 8px 10px;
    color: var(--text-secondary, #9ca3af);
    vertical-align: middle;
    white-space: nowrap;
  }
  .furniture-handbook-page .bom-table .col-code {
    font-family: 'Consolas', monospace;
    color: var(--primary, #3b82f6);
    font-size: 11px;
  }
  .furniture-handbook-page .bom-table .col-name {
    color: var(--text-primary, #e5e7eb);
    font-weight: 500;
    min-width: 180px;
  }
  .furniture-handbook-page .bom-table .col-insulation,
  .furniture-handbook-page .bom-table .col-housing {
    max-width: 160px;
    overflow: hidden;
    text-overflow: ellipsis;
  }
  .furniture-handbook-page .bom-table .col-color {
    display: flex;
    align-items: center;
    gap: 4px;
  }

  /* 颜色圆点 */
  .furniture-handbook-page .color-dot {
    display: inline-block;
    width: 10px; height: 10px;
    border-radius: 50%;
    border: 1px solid var(--border-color, #2a3142);
    flex-shrink: 0;
  }
  .furniture-handbook-page .color-dot.dot-red { background: #ef4444; }
  .furniture-handbook-page .color-dot.dot-blue { background: #3b82f6; }
  .furniture-handbook-page .color-dot.dot-yellow { background: #facc15; }
  .furniture-handbook-page .color-dot.dot-green { background: #10b981; }
  .furniture-handbook-page .color-dot.dot-black { background: #1f2937; }
  .furniture-handbook-page .color-dot.dot-gray { background: #6b7280; }
  .furniture-handbook-page .color-dot.dot-clear { background: transparent; border-style: dashed; }
  .furniture-handbook-page .color-dot.dot-default { background: var(--bg-muted); }

  /* ====== Tab 7: 系统拓扑 ====== */
  .furniture-handbook-page .topology-container {
    display: flex;
    flex-direction: column;
    gap: 12px;
  }
  .furniture-handbook-page .topology-level {
    background: var(--bg-elevated, rgba(255,255,255,0.02));
    border: 1px solid var(--border-color, #2a3142);
    border-left: 3px solid var(--primary, #3b82f6);
    border-radius: var(--radius-md, 6px);
    overflow: hidden;
  }
  .furniture-handbook-page .level-header {
    display: flex;
    align-items: center;
    gap: 10px;
    padding: 10px 14px;
    background: var(--bg-elevated, rgba(255,255,255,0.04));
    border-bottom: 1px solid var(--border-color, #2a3142);
  }
  .furniture-handbook-page .level-num {
    width: 32px; height: 32px;
    background: var(--primary, #3b82f6);
    color: #fff;
    border-radius: var(--radius-sm, 4px);
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 12px;
    font-weight: 700;
    flex-shrink: 0;
  }
  .furniture-handbook-page .level-title {
    font-size: 14px;
    font-weight: 600;
    color: var(--text-primary, #e5e7eb);
  }
  .furniture-handbook-page .level-body {
    padding: 12px 14px;
    display: flex;
    flex-direction: column;
    gap: 10px;
  }
  .furniture-handbook-page .level-desc {
    font-size: 13px;
    color: var(--text-secondary, #9ca3af);
    line-height: 1.5;
  }
  .furniture-handbook-page .level-terminals,
  .furniture-handbook-page .level-outputs {
    display: flex;
    flex-direction: column;
    gap: 8px;
  }
  .furniture-handbook-page .terminals-label {
    font-size: 11px;
    color: var(--text-tertiary);
    margin-right: 6px;
  }
  .furniture-handbook-page .level-terminals {
    display: flex;
    align-items: center;
    flex-wrap: wrap;
    gap: 4px;
  }
  .furniture-handbook-page .terminal-tag {
    background: var(--primary-bg, rgba(59, 130, 246, 0.12));
    color: var(--primary, #3b82f6);
    padding: 2px 8px;
    border-radius: 4px;
    font-size: 11px;
  }
  .furniture-handbook-page .output-item {
    padding: 8px 10px;
    background: var(--bg-elevated, rgba(255,255,255,0.03));
    border-radius: var(--radius-sm, 4px);
    border-left: 2px solid var(--primary, #3b82f6);
  }
  .furniture-handbook-page .output-header {
    display: flex;
    gap: 8px;
    align-items: baseline;
    margin-bottom: 6px;
    flex-wrap: wrap;
  }
  .furniture-handbook-page .output-name {
    font-size: 12px;
    font-weight: 600;
    color: var(--text-primary, #e5e7eb);
  }
  .furniture-handbook-page .output-desc {
    font-size: 12px;
    color: var(--text-secondary, #9ca3af);
    flex: 1;
  }
  .furniture-handbook-page .output-terminals {
    display: flex;
    gap: 4px;
    flex-wrap: wrap;
  }

  /* ====== Tab 8: 质量标准 ====== */
  .furniture-handbook-page .quality-sections {
    display: flex;
    flex-direction: column;
    gap: 12px;
  }
  .furniture-handbook-page .quality-card {
    background: var(--bg-elevated, rgba(255,255,255,0.02));
    border: 1px solid var(--border-color, #2a3142);
    border-radius: var(--radius-md, 6px);
    overflow: hidden;
  }
  .furniture-handbook-page .quality-card-header {
    display: flex;
    align-items: center;
    gap: 8px;
    padding: 12px 14px;
    background: var(--bg-elevated, rgba(255,255,255,0.04));
    border-bottom: 1px solid var(--border-color, #2a3142);
    font-size: 14px;
    font-weight: 600;
    color: var(--text-primary, #e5e7eb);
  }
  .furniture-handbook-page .quality-card-header [data-lucide] {
    width: 16px; height: 16px;
    color: var(--primary, #3b82f6);
  }
  .furniture-handbook-page .quality-card-body { padding: 14px; }
  .furniture-handbook-page .quality-table-wrap {
    overflow-x: auto;
  }
  .furniture-handbook-page .col-item { min-width: 120px; color: var(--text-primary, #e5e7eb) !important; font-weight: 500; }
  .furniture-handbook-page .col-standard { min-width: 320px; }
  .furniture-handbook-page .col-method { min-width: 100px; }

  .furniture-handbook-page .issues-grid {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(320px, 1fr));
    gap: 12px;
  }
  .furniture-handbook-page .issue-card {
    background: var(--bg-elevated, rgba(255,255,255,0.03));
    border: 1px solid var(--border-color, #2a3142);
    border-left: 3px solid var(--warning, #faad14);
    border-radius: var(--radius-md, 6px);
    overflow: hidden;
  }
  .furniture-handbook-page .issue-header {
    display: flex;
    align-items: center;
    gap: 8px;
    padding: 10px 12px;
    font-size: 13px;
    font-weight: 600;
    color: var(--warning, #faad14);
  }
  .furniture-handbook-page .issue-header [data-lucide] {
    width: 14px; height: 14px;
    flex-shrink: 0;
  }
  .furniture-handbook-page .issue-body { padding: 0 12px 12px 12px; }
  .furniture-handbook-page .issue-row {
    display: flex;
    gap: 8px;
    padding: 6px 0;
    font-size: 12px;
    border-bottom: 1px dashed var(--border-color, #2a3142);
  }
  .furniture-handbook-page .issue-row:last-child { border-bottom: none; }
  .furniture-handbook-page .issue-label {
    width: 36px;
    flex-shrink: 0;
    color: var(--text-tertiary);
    font-weight: 500;
  }
  .furniture-handbook-page .issue-value {
    flex: 1;
    color: var(--text-secondary, #9ca3af);
    line-height: 1.5;
  }
  .furniture-handbook-page .issue-value.solution {
    color: var(--success, #10b981);
  }

  /* ====== 章节目录 ====== */
  .furniture-handbook-page .chapters-grid {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(320px, 1fr));
    gap: 12px;
  }
  .furniture-handbook-page .chapter-card {
    display: flex;
    align-items: center;
    gap: 12px;
    padding: 14px;
    background: var(--bg-elevated, rgba(255,255,255,0.02));
    border: 1px solid var(--border-color, #2a3142);
    border-radius: var(--radius-md, 6px);
    cursor: pointer;
    transition: all 0.2s;
  }
  .furniture-handbook-page .chapter-card:hover {
    border-color: var(--primary, #3b82f6);
    transform: translateX(2px);
  }
  .furniture-handbook-page .chapter-num {
    font-size: 11px;
    color: var(--primary, #3b82f6);
    background: var(--primary-bg, rgba(59, 130, 246, 0.12));
    padding: 4px 8px;
    border-radius: 4px;
    font-weight: 600;
    flex-shrink: 0;
  }
  .furniture-handbook-page .chapter-title {
    flex: 1;
    font-size: 13px;
    color: var(--text-primary, #e5e7eb);
    font-weight: 500;
  }
  .furniture-handbook-page .chapter-arrow {
    width: 16px; height: 16px;
    color: var(--text-tertiary);
    transition: transform 0.2s;
  }
  .furniture-handbook-page .chapter-card:hover .chapter-arrow {
    color: var(--primary, #3b82f6);
    transform: translateX(4px);
  }

  /* ====== 详情抽屉 ====== */
  .furniture-handbook-page .detail-drawer-backdrop {
    position: fixed;
    inset: 0;
    background: rgba(0, 0, 0, 0.5);
    z-index: 1000;
  }
  .furniture-handbook-page .detail-drawer {
    position: fixed;
    top: 0; right: 0; bottom: 0;
    width: 520px;
    max-width: 90vw;
    background: var(--bg-card, #1a2030);
    border-left: 1px solid var(--border-color, #2a3142);
    box-shadow: -8px 0 24px rgba(0, 0, 0, 0.3);
    z-index: 1001;
    display: flex;
    flex-direction: column;
    overflow: hidden;
  }
  .furniture-handbook-page .detail-enter-start,
  .furniture-handbook-page .detail-leave-end {
    transform: translateX(100%);
    opacity: 0;
  }
  .furniture-handbook-page .detail-enter-end,
  .furniture-handbook-page .detail-leave-start {
    transform: translateX(0);
    opacity: 1;
  }
  .furniture-handbook-page .detail-content {
    display: flex;
    flex-direction: column;
    height: 100%;
    overflow: hidden;
  }
  .furniture-handbook-page .detail-header {
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
    padding: 16px 20px;
    border-bottom: 1px solid var(--border-color, #2a3142);
    flex-shrink: 0;
  }
  .furniture-handbook-page .detail-header-title {
    display: flex;
    gap: 12px;
    align-items: flex-start;
    flex: 1;
    min-width: 0;
  }
  .furniture-handbook-page .detail-icon {
    width: 40px; height: 40px;
    border-radius: var(--radius-md, 6px);
    background: var(--primary-bg, rgba(59, 130, 246, 0.15));
    color: var(--primary, #3b82f6);
    display: flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
  }
  .furniture-handbook-page .detail-icon [data-lucide] { width: 20px; height: 20px; }
  .furniture-handbook-page .detail-title-text { flex: 1; min-width: 0; }
  .furniture-handbook-page .detail-title-text h2 {
    font-size: 16px;
    color: var(--text-primary, #e5e7eb);
    margin: 0 0 4px 0;
    font-weight: 600;
  }
  .furniture-handbook-page .detail-breadcrumb {
    display: flex;
    align-items: center;
    gap: 4px;
    font-size: 11px;
    color: var(--text-tertiary, #6b7280);
  }
  .furniture-handbook-page .breadcrumb-sep { width: 10px; height: 10px; }
  .furniture-handbook-page .breadcrumb-item.current { color: var(--primary, #3b82f6); }

  .furniture-handbook-page .detail-body {
    flex: 1;
    overflow-y: auto;
    padding: 16px 20px;
  }
  .furniture-handbook-page .detail-section {
    margin-bottom: 20px;
  }
  .furniture-handbook-page .detail-section-title {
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
  .furniture-handbook-page .detail-section-title [data-lucide] {
    width: 14px; height: 14px;
    color: var(--primary, #3b82f6);
  }
  .furniture-handbook-page .detail-section-body {
    display: flex;
    flex-direction: column;
    gap: 8px;
  }
  .furniture-handbook-page .detail-row {
    display: flex;
    gap: 12px;
    font-size: 13px;
    line-height: 1.5;
  }
  .furniture-handbook-page .detail-label {
    width: 90px;
    flex-shrink: 0;
    color: var(--text-tertiary, #6b7280);
  }
  .furniture-handbook-page .detail-value {
    flex: 1;
    color: var(--text-secondary, #9ca3af);
    word-break: break-word;
    display: flex;
    align-items: center;
    gap: 4px;
  }
  .furniture-handbook-page .detail-value.mono {
    font-family: 'Consolas', monospace;
    color: var(--primary, #3b82f6);
  }

  .furniture-handbook-page .terminal-mini-list {
    display: grid;
    grid-template-columns: 1fr;
    gap: 8px;
  }
  .furniture-handbook-page .terminal-mini-card {
    padding: 10px 12px;
    background: var(--bg-elevated, rgba(255,255,255,0.03));
    border: 1px solid var(--border-color, #2a3142);
    border-radius: var(--radius-sm, 4px);
    border-left: 2px solid var(--primary, #3b82f6);
  }
  .furniture-handbook-page .tmc-name {
    font-size: 13px;
    color: var(--text-primary, #e5e7eb);
    font-weight: 500;
    margin-bottom: 4px;
  }
  .furniture-handbook-page .tmc-meta {
    display: flex;
    gap: 6px;
    align-items: center;
    flex-wrap: wrap;
    font-size: 11px;
    color: var(--text-tertiary);
    margin-bottom: 4px;
  }
  .furniture-handbook-page .tmc-purpose {
    font-size: 12px;
    color: var(--text-secondary, #9ca3af);
    margin-bottom: 4px;
    line-height: 1.4;
  }
  .furniture-handbook-page .tmc-app {
    display: flex;
    align-items: center;
    gap: 4px;
    font-size: 11px;
    color: var(--text-tertiary, #6b7280);
  }
  .furniture-handbook-page .tmc-app [data-lucide] {
    width: 10px; height: 10px;
    flex-shrink: 0;
  }

  .furniture-handbook-page .detail-footer {
    padding: 12px 20px;
    border-top: 1px solid var(--border-color, #2a3142);
    display: flex;
    justify-content: flex-end;
    gap: 8px;
    flex-shrink: 0;
  }
  .furniture-handbook-page .detail-loading {
    flex: 1;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    gap: 12px;
    color: var(--text-tertiary);
    font-size: 13px;
  }

  /* ====== 响应式 ====== */
  @media (max-width: 1024px) {
    .furniture-handbook-page .series-grid,
    .furniture-handbook-page .design-grid,
    .furniture-handbook-page .strip-grid,
    .furniture-handbook-page .assembly-grid,
    .furniture-handbook-page .special-grid,
    .furniture-handbook-page .chapters-grid {
      grid-template-columns: 1fr;
    }
    .furniture-handbook-page .search-box { min-width: 200px; }
    .furniture-handbook-page .page-header {
      flex-direction: column;
      align-items: stretch;
    }
  }
  @media (max-width: 640px) {
    .furniture-handbook-page .handbook-tab {
      padding: 8px 10px;
      font-size: 12px;
    }
    .furniture-handbook-page .handbook-tab span:not(.tab-count) {
      max-width: 60px;
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
    }
    .furniture-handbook-page .detail-drawer { width: 100vw; }
  }
  `;
  document.head.appendChild(style);
})();
