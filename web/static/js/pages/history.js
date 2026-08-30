/* history 页面 —— 调用全部 6 个 /api/history/* 端点
 *
 * 修复要点：
 *   1. 字段映射：后端返回 input_params / results，前端兼容 params / result
 *   2. 计算类型：18 种完整中文映射 + 大小写兼容
 *   3. 图表数据：从 dict 结构提取 items 数组用于渲染
 */

/* 计算类型中英文映射（与 calculation_service.get_calc_types 对齐，大小写不敏感） */
const HISTORY_CALC_TYPE_MAP = {
  punch_force:        { label: '冲裁力',       tag: 'tag-danger'  },
  bending_force:      { label: '弯曲力',       tag: 'tag-warning' },
  bend_force:         { label: '弯曲力',       tag: 'tag-warning' },
  drawing_force:      { label: '拉伸力',       tag: 'tag-info'    },
  draw_force:         { label: '拉伸力',       tag: 'tag-info'    },
  springback:         { label: '回弹预测',     tag: 'tag-success' },
  punch_strength:     { label: '凸模强度校核', tag: 'tag-brand'   },
  die_size:           { label: '凹模尺寸',     tag: 'tag-info'    },
  punch_length:       { label: '凸模长度',     tag: 'tag-info'    },
  spring_selection:   { label: '弹簧选型',     tag: 'tag-brand'   },
  guide_clearance:    { label: '导柱间隙',     tag: 'tag-info'    },
  stripper_thickness: { label: '卸料板厚度',   tag: 'tag-info'    },
  closing_height:     { label: '闭合高度',     tag: 'tag-info'    },
  coining_force:      { label: '压印力',       tag: 'tag-warning' },
  flange_force:       { label: '翻边力',       tag: 'tag-warning' },
  rib_force:          { label: '压筋力',       tag: 'tag-warning' },
  die_life:           { label: '模具寿命',     tag: 'tag-brand'   },
  bend_unfold:        { label: '折弯展开',     tag: 'tag-success' },
  draw_unfold:        { label: '拉伸展开',     tag: 'tag-success' },
  unfold:             { label: '展开计算',     tag: 'tag-success' },
  expression:         { label: '表达式计算',   tag: 'tag-info'    },
  layout:             { label: '排样设计',     tag: 'tag-info'    },
};

function historyPage() {
  return {
    list: [],
    calcTypeFilter: '',
    keyword: '',
    timeRange: 'all',          /* all / today / week / month */
    selected: null,
    drawerOpen: false,
    _charts: {},
    _searchTimer: null,

    /* 分页 */
    pageSize: 20,
    currentPage: 1,

    /* 常用材料 + 图表数据 */
    mostUsedMaterials: [],
    trends: [],
    frequency: [],
    timeDistribution: [],

    /* ===== 智能化增强字段 ===== */
    selectedIds: [],          // 多选历史记录 ID 列表(字符串化,兼容 id/timestamp/created_at)
    similarList: [],          // 相似历史记录(选中某条时调 /api/smart/similar-history 拉取)
    similarLoading: false,    // 相似历史加载中
    recentTypes: [],          // 快速筛选芯片:最近使用过的计算类型(最多 5 个)
    batchBusy: false,         // 批量操作进行中(删除/导出)

    /* ===== 修模记录 Tab 状态(P0 优化项)===== */
    viewTab: 'all',           // 'all' 全部历史 / 'repair' 修模记录
    repairList: [],           // 修模相关历史记录(来自 /api/smart/mold-repair-records)
    repairHint: '修模相关计算记录(模具寿命/凸模强度/导柱间隙/卸料板/回弹等)',
    _repairLoaded: false,     // 修模记录是否已加载(避免重复请求)

    async init() {
      await this.refresh();
    },

    destroy() {
      if (this._searchTimer) {
        clearTimeout(this._searchTimer);
        this._searchTimer = null;
      }
      Object.values(this._charts).forEach(c => { try { c.destroy(); } catch (e) {} });
      this._charts = {};
    },

    async refresh() {
      await Promise.all([
        this.loadList(),
        this.loadMostUsed(),
        this.loadTrends(),
        this.loadFrequency(),
        this.loadTimeDistribution()
      ]);
      // 修模记录按需加载:仅在 viewTab === 'repair' 时加载
      if (this.viewTab === 'repair') {
        await this.loadRepairRecords();
      }
      this.$nextTick(() => { this._renderCharts(); lucide.createIcons(); });
    },

    /* ============================================================
     * 修模记录 Tab(P0 优化项)
     * ============================================================ */

    /** 切换视图 Tab */
    async switchTab(tab) {
      if (this.viewTab === tab) return;
      this.viewTab = tab;
      this.currentPage = 1;
      this.selectedIds = [];
      if (tab === 'repair' && !this._repairLoaded) {
        await this.loadRepairRecords();
      }
      this.$nextTick(() => lucide.createIcons());
    },

    /** 加载修模相关历史记录 */
    async loadRepairRecords() {
      try {
        const data = await API.get('/api/smart/mold-repair-records', { limit: 200 });
        const items = (data && data.items) || [];
        // 字段统一为兼容格式(input_params/results)
        this.repairList = items.map(r => ({
          ...r,
          input_params: r.params || r.input_params || {},
          results: r.results || {},
          calc_type: r.calc_type || r.type || ''
        }));
        this.repairHint = (data && data.hint) || this.repairHint;
        this._repairLoaded = true;
      } catch (e) {
        console.error('加载修模记录失败:', e);
        this.repairList = [];
        Toast.error('加载修模记录失败');
      }
    },

    async loadList() {
      try {
        const data = await API.get('/api/history', { limit: 200, calc_type: this.calcTypeFilter });
        this.list = this._asArray(data);
        this.currentPage = 1;
      } catch (e) { this.list = []; }
      /* 刷新快速筛选芯片(基于当前列表 + SmartHistory 最近使用计算类型) */
      this._refreshRecentTypes();
    },

    async loadMostUsed() {
      try {
        const data = await API.get('/api/history/most-used-materials', { limit: 10 });
        this.mostUsedMaterials = this._asArray(data);
      } catch (e) { this.mostUsedMaterials = []; }
    },

    async loadTrends() {
      try {
        const data = await API.get('/api/history/trends', { days: 30 });
        /* 后端返回 {daily_data, items, by_type, ...}，优先用 items 数组 */
        if (Array.isArray(data)) {
          this.trends = data;
        } else if (data && Array.isArray(data.items)) {
          this.trends = data.items;
        } else if (data && data.daily_data && typeof data.daily_data === 'object') {
          /* 兼容旧结构：将 dict 转为有序数组 */
          this.trends = Object.entries(data.daily_data)
            .map(([date, typeCounts]) => ({
              date,
              count: typeof typeCounts === 'number' ? typeCounts
                   : (typeCounts && typeof typeCounts === 'object' ? Object.values(typeCounts).reduce((a, b) => a + (Number(b) || 0), 0) : 0)
            }))
            .sort((a, b) => String(a.date).localeCompare(String(b.date)));
        } else {
          this.trends = [];
        }
      } catch (e) { this.trends = []; }
    },

    async loadFrequency() {
      try {
        const data = await API.get('/api/history/frequency', { days: 30 });
        /* 后端返回 {total, frequency: {calc_type: {count, percentage}}, items: [...]} */
        if (Array.isArray(data)) {
          this.frequency = data;
        } else if (data && Array.isArray(data.items)) {
          this.frequency = data.items;
        } else if (data && data.frequency && typeof data.frequency === 'object') {
          this.frequency = Object.entries(data.frequency).map(([calc_type, v]) => ({
            calc_type,
            count: (v && v.count) || 0,
            percentage: (v && v.percentage) || 0,
          }));
        } else {
          this.frequency = [];
        }
      } catch (e) { this.frequency = []; }
    },

    async loadTimeDistribution() {
      try {
        const data = await API.get('/api/history/time-distribution', { days: 30 });
        /* 后端返回 {distribution: {hour: count}, items: [{hour, count}]} */
        if (Array.isArray(data)) {
          this.timeDistribution = data;
        } else if (data && Array.isArray(data.items)) {
          this.timeDistribution = data.items;
        } else if (data && data.distribution && typeof data.distribution === 'object') {
          this.timeDistribution = Object.entries(data.distribution)
            .map(([hour, count]) => ({ hour, count: Number(count) || 0 }))
            .sort((a, b) => String(a.hour).localeCompare(String(b.hour)));
        } else {
          this.timeDistribution = [];
        }
      } catch (e) { this.timeDistribution = []; }
    },

    /* ============ 筛选与分页 ============ */

    /** 应用搜索 + 时间范围筛选后的列表（按 viewTab 切换数据源） */
    get filteredList() {
      let arr = (this.viewTab === 'repair') ? this.repairList : this.list;
      /* 关键词搜索（参数摘要/类型） */
      if (this.keyword) {
        const kw = this.keyword.toLowerCase();
        arr = arr.filter(h => {
          const type = (h.calc_type || h.type || '').toLowerCase();
          const typeLabel = this.calcTypeLabel(h.calc_type || h.type).toLowerCase();
          const paramStr = this.formatParams(h.input_params || h.params, true).toLowerCase();
          const resultStr = this.formatResult(h.results || h.result, true).toLowerCase();
          return type.includes(kw) || typeLabel.includes(kw) || paramStr.includes(kw) || resultStr.includes(kw);
        });
      }
      /* 时间范围 */
      if (this.timeRange !== 'all') {
        const now = new Date();
        now.setHours(0, 0, 0, 0);
        const dayMs = 86400000;
        const threshold = this.timeRange === 'today' ? now.getTime()
                       : this.timeRange === 'week'  ? now.getTime() - 7 * dayMs
                       : this.timeRange === 'month' ? now.getTime() - 30 * dayMs
                       : 0;
        arr = arr.filter(h => {
          const t = h.created_at || h.timestamp;
          if (!t) return false;
          return new Date(t).getTime() >= threshold;
        });
      }
      return arr;
    },

    /** 当前页数据 */
    get pagedList() {
      const start = (this.currentPage - 1) * this.pageSize;
      return this.filteredList.slice(start, start + this.pageSize);
    },

    /** 总页数 */
    get totalPages() {
      return Math.max(1, Math.ceil(this.filteredList.length / this.pageSize));
    },

    /** 分页页码数组 */
    get pageNumbers() {
      const total = this.totalPages;
      const cur = this.currentPage;
      const pages = [];
      if (total <= 7) {
        for (let i = 1; i <= total; i++) pages.push(i);
      } else {
        pages.push(1);
        if (cur > 4) pages.push('...');
        const start = Math.max(2, cur - 1);
        const end = Math.min(total - 1, cur + 1);
        for (let i = start; i <= end; i++) pages.push(i);
        if (cur < total - 3) pages.push('...');
        pages.push(total);
      }
      return pages;
    },

    goToPage(p) {
      if (p === '...' || p < 1 || p > this.totalPages) return;
      this.currentPage = p;
    },

    /** 搜索（防抖） */
    onSearch() {
      if (this._searchTimer) clearTimeout(this._searchTimer);
      this._searchTimer = setTimeout(() => {
        this.currentPage = 1;
      }, 200);
    },

    /** 切换时间范围 */
    setTimeRange(r) {
      this.timeRange = r;
      this.currentPage = 1;
    },

    /* ============ 导出 CSV ============ */
    exportHistory() {
      const rows = this.filteredList;
      if (rows.length === 0) {
        Toast.warning('无可导出的记录');
        return;
      }
      this._exportRowsAsCsv(rows, `history_${new Date().toISOString().slice(0, 10)}.csv`);
      Toast.success('已导出 ' + rows.length + ' 条记录');
    },

    /** 将记录数组导出为 CSV 文件(供 exportHistory / batchExport 复用,带 BOM 头确保中文正常) */
    _exportRowsAsCsv(rows, filename) {
      const headers = ['时间', '计算类型', '参数', '结果'];
      const lines = [headers.join(',')];
      rows.forEach(h => {
        const time = this.formatTime(h.created_at || h.timestamp);
        const type = this.calcTypeLabel(h.calc_type || h.type);
        const params = this.formatParams(h.input_params || h.params, true).replace(/"/g, '""');
        const result = this.formatResult(h.results || h.result, true).replace(/"/g, '""');
        lines.push(`"${time}","${type}","${params}","${result}"`);
      });
      const csv = '\uFEFF' + lines.join('\n');
      const blob = new Blob([csv], { type: 'text/csv;charset=utf-8;' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = filename;
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      URL.revokeObjectURL(url);
    },

    /* ============ 清理 / 删除 ============ */
    async clearHistory() {
      if (!confirm('确认清理全部历史记录？此操作不可撤销')) return;
      try {
        await API.del('/api/history');
        Toast.success('已清理');
        await this.refresh();
      } catch (e) {}
    },

    async deleteRecord(h) {
      const id = h.id || h.timestamp;
      if (!id) {
        Toast.warning('该记录无有效 ID，无法删除');
        return;
      }
      if (!confirm('确认删除此条记录？')) return;
      try {
        await API.del('/api/history/' + id);
        Toast.success('已删除');
        this.drawerOpen = false;
        await this.loadList();
      } catch (e) { /* 后端可能不支持单条删除，忽略 */ }
    },

    /* ============ 复用参数 ============ */
    reuseParams(h) {
      try {
        const calcType = (h.calc_type || h.type || '').toLowerCase();
        const params = h.input_params || h.params || {};
        localStorage.setItem('reuseCalcType', calcType);
        localStorage.setItem('reuseCalcParams', JSON.stringify(params));
        Toast.success('参数已复制', '请前往对应计算页面，参数将自动填入');
        if (window.Alpine) {
          const shellEl = document.querySelector('[x-data*="appShell"]');
          if (shellEl && shellEl._x_dataStack) {
            shellEl._x_dataStack[0].navigate('engineering');
          }
        }
      } catch (e) {
        Toast.error('参数复用失败', e.message);
      }
    },

    viewHistory(h) {
      this.selected = h;
      this.drawerOpen = true;
      this.$nextTick(() => lucide.createIcons());
      /* 选中某条历史时,拉取相似历史记录(展示在右侧"相似历史推荐"卡片) */
      this.loadSimilarHistory(h);
    },

    /* ============================================================
       智能化增强:回填到当前页 / 相似历史 / 批量操作 / 快速筛选
       ============================================================ */

    /* ----- 1. 回填到当前页 -----
     * 点击调用 SmartAIButton.applySuggestion(calc_type, params),
     * 并通过 window.dispatchEvent 派发 'history-refill' 事件通知当前计算页
     * (SmartAIButton.applySuggestion 内部已 dispatch 'smart-ai-apply',此处再补一条携带完整历史项的事件)
     */
    applyToCurrentPage(h) {
      if (!h) return;
      const calcType = (h.calc_type || h.type || '').toLowerCase();
      const params = h.input_params || h.params || {};
      try {
        if (window.SmartAIButton && typeof SmartAIButton.applySuggestion === 'function') {
          SmartAIButton.applySuggestion(calcType, params);
        } else {
          /* 兜底:自行 dispatch smart-ai-apply,保证当前页能收到参数 */
          window.dispatchEvent(new CustomEvent('smart-ai-apply', {
            detail: { pageKey: calcType, params }
          }));
        }
        /* 额外派发 history-refill 事件,携带完整历史项,供从计算页跳来的页面监听 */
        window.dispatchEvent(new CustomEvent('history-refill', {
          detail: { calc_type: calcType, params, history: h, source: 'history_page' }
        }));
        Toast.success('已回填到当前页', '如计算页已打开,参数将自动填入');
      } catch (e) {
        Toast.error('回填失败', e.message);
      }
    },

    /* ----- 2. 相似历史推荐 -----
     * 选中某条历史时调用 /api/smart/similar-history 拉取最多 3 条相似记录
     */
    async loadSimilarHistory(item) {
      if (!item) { this.similarList = []; return; }
      const calcType = (item.calc_type || item.type || '').toLowerCase();
      const params = item.input_params || item.params || {};
      this.similarLoading = true;
      try {
        const data = await API.get('/api/smart/similar-history', {
          page: 'history',
          calc_type: calcType,
          params: JSON.stringify(params),
          limit: 3
        });
        this.similarList = this._asArray(data);
      } catch (e) {
        this.similarList = [];
      } finally {
        this.similarLoading = false;
        this.$nextTick(() => { try { lucide.createIcons(); } catch (e) {} });
      }
    },

    /** 相似度百分比文本(后端返回 0~1 的 score) */
    formatScore(score) {
      const s = Number(score) || 0;
      return (s * 100).toFixed(0) + '%';
    },

    /* ----- 3. 批量操作(多选 / 批量删除 / 批量导出) ----- */

    /** 历史记录的唯一 ID(字符串化,兼容 id/timestamp/created_at) */
    _idOf(h) {
      if (!h) return '';
      return String(h.id || h.timestamp || (h.created_at ? String(h.created_at) : '') || '');
    },

    /** 判断某条记录是否已被选中 */
    isSelected(h) {
      const id = this._idOf(h);
      return id ? this.selectedIds.includes(id) : false;
    },

    /** 切换某条记录的选中状态 */
    toggleSelect(h) {
      const id = this._idOf(h);
      if (!id) return;
      const idx = this.selectedIds.indexOf(id);
      if (idx >= 0) {
        this.selectedIds.splice(idx, 1);
      } else {
        this.selectedIds.push(id);
      }
    },

    /** 当前页是否全部选中(用于表头全选复选框) */
    get allOnPageSelected() {
      if (this.pagedList.length === 0) return false;
      return this.pagedList.every(h => this.isSelected(h));
    },

    /** 当前页是否部分选中(用于表头半选视觉态) */
    get someOnPageSelected() {
      return !this.allOnPageSelected && this.pagedList.some(h => this.isSelected(h));
    },

    /** 全选 / 取消全选当前页数据 */
    toggleSelectAllOnPage() {
      const pageIds = this.pagedList.map(h => this._idOf(h)).filter(Boolean);
      if (this.allOnPageSelected) {
        /* 取消当前页所有选中 */
        this.selectedIds = this.selectedIds.filter(id => !pageIds.includes(id));
      } else {
        /* 选中当前页所有 */
        pageIds.forEach(id => {
          if (!this.selectedIds.includes(id)) this.selectedIds.push(id);
        });
      }
    },

    /** 清空全部选择 */
    clearSelection() {
      this.selectedIds = [];
    },

    /** 批量删除已选记录(逐条调 DELETE,兼容后端可能不支持批量接口) */
    async batchDelete() {
      if (this.selectedIds.length === 0) {
        Toast.warning('请先选择要删除的记录');
        return;
      }
      if (!confirm(`确认删除选中的 ${this.selectedIds.length} 条记录？此操作不可撤销`)) return;
      this.batchBusy = true;
      const ids = [...this.selectedIds];
      let okCount = 0, failCount = 0;
      for (const id of ids) {
        try {
          await API.del('/api/history/' + encodeURIComponent(id));
          okCount++;
        } catch (e) {
          failCount++;
        }
      }
      this.batchBusy = false;
      this.selectedIds = [];
      if (okCount > 0) Toast.success('已删除 ' + okCount + ' 条');
      if (failCount > 0) Toast.warning('其中 ' + failCount + ' 条删除失败(可能后端不支持单条删除)');
      await this.loadList();
    },

    /** 批量导出已选记录为 CSV */
    batchExport() {
      if (this.selectedIds.length === 0) {
        Toast.warning('请先选择要导出的记录');
        return;
      }
      const idSet = new Set(this.selectedIds);
      const rows = this.list.filter(h => idSet.has(this._idOf(h)));
      if (rows.length === 0) {
        Toast.warning('未找到选中的记录');
        return;
      }
      this._exportRowsAsCsv(rows, `history_selected_${new Date().toISOString().slice(0, 10)}.csv`);
      Toast.success('已导出 ' + rows.length + ' 条记录');
    },

    /* ----- 4. 快速筛选芯片组 -----
     * 显示最近 5 个使用过的计算类型,优先 SmartHistory.recent('history', '', 5),
     * 不足时回退到当前已加载列表中最近出现的不同计算类型
     */
    _refreshRecentTypes() {
      const seen = new Set();
      const types = [];
      /* (1) 优先从 SmartHistory 本地智能历史提取 calc_type */
      if (window.SmartHistory) {
        try {
          const recs = SmartHistory.recent('history', '', 5);
          recs.forEach(it => {
            const ct = (it.meta && (it.meta.calc_type || it.meta.calcType))
                    || (it.params && (it.params.calc_type || it.params.calcType))
                    || '';
            const key = String(ct).toLowerCase();
            if (key && !seen.has(key)) {
              seen.add(key);
              types.push({ calc_type: key, label: this.calcTypeLabel(key), source: 'recent' });
            }
          });
        } catch (e) { /* ignore */ }
      }
      /* (2) 回退:从当前列表(默认按时间倒序)取最近 5 个不同计算类型 */
      if (types.length < 5 && Array.isArray(this.list)) {
        for (const h of this.list) {
          const ct = (h.calc_type || h.type || '').toLowerCase();
          if (ct && !seen.has(ct)) {
            seen.add(ct);
            types.push({ calc_type: ct, label: this.calcTypeLabel(ct), source: 'list' });
          }
          if (types.length >= 5) break;
        }
      }
      this.recentTypes = types.slice(0, 5);
      this.$nextTick(() => { try { lucide.createIcons(); } catch (e) {} });
    },

    /** 点击快速筛选芯片:切换该计算类型筛选(再次点击同一芯片则取消) */
    applyQuickFilter(calcType) {
      this.calcTypeFilter = (this.calcTypeFilter === calcType) ? '' : calcType;
      this.currentPage = 1;
      this.loadList();
    },

    /* ============ 图表渲染 ============ */
    _renderCharts() {
      this._renderTrend();
      this._renderFreq();
      this._renderTime();
    },

    _renderTrend() {
      if (!this.$refs.trendCanvas || this.trends.length === 0) return;
      if (this._charts.trend) this._charts.trend.destroy();
      const ctx = this.$refs.trendCanvas.getContext('2d');
      const labels = this.trends.map((t, i) => t.date || t.day || (i + 1));
      const values = this.trends.map(t => t.count || t.value || 0);
      this._charts.trend = App.createChart(ctx, {
        type: 'line',
        data: { labels, datasets: [{ label: '计算趋势', data: values, borderColor: '#1677ff', backgroundColor: 'rgba(22, 119, 255, 0.14)', fill: true, tension: 0.4 }] },
        options: this._chartOpts()
      });
    },

    _renderFreq() {
      if (!this.$refs.freqCanvas || this.frequency.length === 0) return;
      if (this._charts.freq) this._charts.freq.destroy();
      const ctx = this.$refs.freqCanvas.getContext('2d');
      const labels = this.frequency.map(f => this.calcTypeLabel(f.calc_type || f.type || f.name || ''));
      const values = this.frequency.map(f => f.count || f.value || 0);
      this._charts.freq = App.createChart(ctx, {
        type: 'bar',
        data: { labels, datasets: [{ label: '计算次数', data: values, backgroundColor: '#13c2c2' }] },
        options: this._chartOpts()
      });
    },

    _renderTime() {
      if (!this.$refs.timeCanvas || this.timeDistribution.length === 0) return;
      if (this._charts.time) this._charts.time.destroy();
      const ctx = this.$refs.timeCanvas.getContext('2d');
      const labels = this.timeDistribution.map(t => t.hour ? t.hour + ':00' : (t.label || ''));
      const values = this.timeDistribution.map(t => t.count || t.value || 0);
      this._charts.time = App.createChart(ctx, {
        type: 'doughnut',
        data: { labels, datasets: [{ data: values, backgroundColor: ['#1677ff', '#13c2c2', '#52c41a', '#faad14', '#ff4d4f', '#722ed1'] }] },
        options: { responsive: true, plugins: { legend: { position: 'right', labels: { color: '#8cb3e0' } } } }
      });
    },

    _chartOpts() {
      return { responsive: true, plugins: { legend: { labels: { color: '#8cb3e0' } } },
        scales: { x: { ticks: { color: '#8cb3e0' }, grid: { color: 'rgba(22, 119, 255, 0.10)' } }, y: { ticks: { color: '#8cb3e0' }, grid: { color: 'rgba(22, 119, 255, 0.10)' } } } };
    },

    /* ============ 格式化辅助 ============ */
    formatTime(t) { return t ? App.formatRelativeTime(t) : ''; },

    /** 取历史记录的参数对象，兼容 input_params / params */
    _getParams(h) {
      if (!h) return null;
      return h.input_params || h.params || h.parameters || null;
    },

    /** 取历史记录的结果对象，兼容 results / result */
    _getResult(h) {
      if (!h) return null;
      return h.results || h.result || null;
    },

    /** 格式化参数摘要，short=true 用于表格列 */
    formatParams(p, short) {
      if (!p) return '-';
      if (typeof p === 'string') return short ? p.slice(0, 30) + (p.length > 30 ? '...' : '') : p;
      if (typeof p === 'number') return String(p);
      if (typeof p === 'object') {
        const entries = Object.entries(p)
          .filter(([k]) => !['_id', 'id', 'created_at'].includes(k))
          .filter(([, v]) => v !== null && v !== undefined && v !== '');
        if (entries.length === 0) return '-';
        if (short) {
          return entries.slice(0, 3).map(([k, v]) => `${this._paramLabel(k)}=${this._formatValue(v)}`).join(', ')
                 + (entries.length > 3 ? '...' : '');
        }
        return entries.map(([k, v]) => `${this._paramLabel(k)}: ${this._formatValue(v)}`).join('，');
      }
      return '-';
    },

    /** 格式化结果，short=true 用于表格列 */
    formatResult(r, short) {
      if (!r) return '-';
      if (typeof r === 'number') return App.formatNumber(r, 2);
      if (typeof r === 'string') return short ? r.slice(0, 30) + (r.length > 30 ? '...' : '') : r;
      if (typeof r === 'object') {
        const entries = Object.entries(r).filter(([k]) => !['error'].includes(k));
        if (entries.length === 0) return '-';
        if (short) {
          /* 优先展示主结果字段 */
          const mainKeys = ['main_result', 'punch_force', 'bend_force', 'draw_force', 'force', 'unfolded_length', 'springback', 'life', 'cycles'];
          const mainEntry = entries.find(([k]) => mainKeys.includes(k));
          if (mainEntry) {
            return `${this._resultLabel(mainEntry[0])}=${this._formatValue(mainEntry[1])}`;
          }
          return entries.slice(0, 2).map(([k, v]) => `${this._resultLabel(k)}: ${this._formatValue(v)}`).join('，');
        }
        return entries.map(([k, v]) => `${this._resultLabel(k)}: ${this._formatValue(v)}`).join('，');
      }
      return '-';
    },

    /** 详情抽屉：输入参数键值对列表 */
    paramEntries() {
      const p = this.selected ? (this.selected.input_params || this.selected.params) : null;
      if (!p || typeof p !== 'object') return [];
      return Object.entries(p)
        .filter(([k, v]) => !['_id', 'id', 'created_at'].includes(k) && v !== null && v !== undefined && v !== '')
        .map(([k, v]) => [this._paramLabel(k), this._formatValue(v)]);
    },

    /** 详情抽屉：计算结果键值对列表（标准结构优先主结果） */
    resultEntries() {
      const r = this.selected ? (this.selected.results || this.selected.result) : null;
      if (!r || typeof r !== 'object') return [];
      const flat = [];
      if (r.main_result !== undefined && r.main_result !== null) {
        flat.push([r.main_label || '计算结果',
          `${this._formatValue(r.main_result)}${r.main_unit ? ' ' + r.main_unit : ''}`]);
      }
      if (r.auxiliary && typeof r.auxiliary === 'object') {
        Object.entries(r.auxiliary).forEach(([k, v]) => {
          if (v !== null && v !== undefined && v !== '') flat.push([this._resultLabel(k), this._formatValue(v)]);
        });
      }
      Object.entries(r).forEach(([k, v]) => {
        if (['error', 'main_result', 'main_label', 'main_unit', 'auxiliary'].includes(k)) return;
        if (v === null || v === undefined || v === '') return;
        if (typeof v === 'object') {
          Object.entries(v).forEach(([k2, v2]) => {
            if (v2 !== null && v2 !== undefined && v2 !== '') flat.push([this._resultLabel(k2), this._formatValue(v2)]);
          });
        } else {
          flat.push([this._resultLabel(k), this._formatValue(v)]);
        }
      });
      return flat;
    },

    _formatValue(v) {
      if (typeof v === 'number') {
        return Number.isInteger(v) ? String(v) : App.formatNumber(v, 2);
      }
      if (v === null || v === undefined) return '-';
      return String(v);
    },

    /** 参数键中文映射(优先全局 PARAM_LABELS,未命中显示"·"避免暴露英文) */
    _paramLabel(key) {
      const k = String(key);
      // 优先使用全局 PARAM_LABELS(由 smart_presets.js 统一维护)
      if (window.PARAM_LABELS && PARAM_LABELS[k]) return PARAM_LABELS[k];
      // 本地兜底补充(历史页面特有字段)
      const localMap = {
        t: '参数', parameters: '参数', calc_type: '计算类型'
      };
      return localMap[k] || '·';
    },

    /** 结果键中文映射(优先全局 PARAM_LABELS,未命中显示"·"避免暴露英文) */
    _resultLabel(key) {
      const k = String(key);
      // 优先使用全局 PARAM_LABELS(由 smart_presets.js 统一维护)
      if (window.PARAM_LABELS && PARAM_LABELS[k]) return PARAM_LABELS[k];
      // 本地兜底补充(历史页面特有字段)
      const localMap = {
        volume: '体积', error: '错误', parameters: '参数'
      };
      return localMap[k] || '·';
    },

    /** 计算类型显示名（大小写不敏感） */
    calcTypeLabel(t) {
      if (!t) return '-';
      const key = String(t).toLowerCase();
      const entry = HISTORY_CALC_TYPE_MAP[key];
      if (entry) return entry.label;
      return String(t);
    },

    /** 计算类型标签样式（大小写不敏感） */
    calcTypeTagClass(t) {
      if (!t) return 'tag-info';
      const key = String(t).toLowerCase();
      const entry = HISTORY_CALC_TYPE_MAP[key];
      return entry ? entry.tag : 'tag-info';
    },

    _asArray(resp) {
      if (Array.isArray(resp)) return resp;
      if (resp && Array.isArray(resp.items)) return resp.items;
      if (resp && Array.isArray(resp.data)) return resp.data;
      return [];
    }
  };
}
window.historyPage = historyPage;
