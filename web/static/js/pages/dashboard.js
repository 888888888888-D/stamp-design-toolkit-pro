/* ============================================================
   仪表盘页面 —— dashboardPage()
   深蓝科技风 v4.0
   调用 API：
     GET /api/statistics/dashboard-kpis
     GET /api/system/notifications?limit=5
     GET /api/system/notifications/unread-count
     GET /api/project?limit=5
     GET /api/quotation?limit=5
     GET /api/history/trends?days=30
     GET /api/ai/quick-questions?scenario=mold_design（AI 建议，降级为本地提示）
     GET /api/smart/statistics-insights?days=30（智能预警洞察）
     GET /api/smart/diagnose（系统健康度评分）
   待办事项复用 refresh() 拉取的 this.projects，不单独请求
   智能洞察区：预警 / 待办推荐 / 最近常用 / 系统健康度
   ============================================================ */

function dashboardPage() {
  return {
    loading: true,
    kpis: [],
    trends: [],
    notifications: [],
    projects: [],
    quotations: [],

    // 欢迎横幅
    greeting: '',
    todaySummary: '',
    todayCalcs: 0,
    weekProjects: 0,
    monthQuotes: 0,
    activeDrawings: 0,

    // AI 建议
    aiSuggestion: '',

    // 智能洞察区（预警 / 待办推荐 / 最近常用 / 系统健康度）
    insights: [],            // /api/smart/statistics-insights 返回的洞察列表
    insightsLoading: false,
    todoRecommendations: [], // 基于项目/报价/SmartHistory 推荐的今日待办
    recentPages: [],         // 最近常用页面（来自 SmartHistory 各桶最近记录）
    healthScore: 0,          // 系统健康度评分 0-100
    healthSummary: '',
    healthStatus: 'loading', // loading / healthy / warning / critical
    healthLoading: false,

    // 页面 key → 中文名称映射（用于"最近常用"展示，避免依赖外部 PAGE_NAMES）
    _pageLabels: {
      dashboard: '仪表盘', engineering: '工程计算', stamping_expert: '冲压专家',
      progressive_die: '级进模排样', terminal_toolbox: '端子工具箱', terminal_design: '端子设计',
      die_life: '模具寿命', quotation: '报价管理', project: '项目管理',
      drawing_management: '图纸管理', material: '材料库', ai_chat: 'AI 助手',
      statistics: '统计中心', history: '历史记录', business_integration: '业务集成',
      health_check: '健康检查', settings: '系统设置'
    },

    // 快捷入口（8 个高频功能）
    quickEntries: [
      { key: 'engineering', label: '工程计算', desc: '冲压力/重心/卸料力', icon: 'calculator', color: 'brand' },
      { key: 'stamping_expert', label: '冲压专家', desc: '工艺参数智能推演', icon: 'sparkles', color: 'info' },
      { key: 'progressive_die', label: '级进模排样', desc: '条料排样与工位', icon: 'layers', color: 'success' },
      { key: 'terminal_toolbox', label: '端子工具箱', desc: 'CAD 计算工具集', icon: 'wrench', color: 'warning' },
      { key: 'quotation', label: '报价管理', desc: '快速生成报价单', icon: 'receipt', color: 'danger' },
      { key: 'drawing_management', label: '图纸管理', desc: '图纸库与版本', icon: 'file-image', color: 'info' },
      { key: 'ai_chat', label: 'AI 助手', desc: '智能设计与回弹', icon: 'sparkles', color: 'brand' },
      { key: 'material', label: '材料库', desc: '材料选型与参数', icon: 'database', color: 'success' }
    ],

    // 待办事项
    todos: [],

    _chart: null,
    _timer: null,

    async init() {
      // 立即显示欢迎横幅（不阻塞渲染）
      this._buildGreeting();
      // 同步从 SmartHistory 读取最近常用页面（本地 localStorage，无网络开销）
      this._loadRecentPages();
      // 并行加载 AI 建议（容错降级）
      this._loadAiSuggestion();
      await this.refresh();
      // refresh() 已拉取 this.projects，直接复用构建待办（避免重复请求 /api/project）
      this._buildTodos();
      // 基于项目/报价/SmartHistory 构建今日待办推荐
      this._buildTodoRecommendations();
      // 异步加载智能洞察（预警 + 健康度），不阻塞主流程
      this._loadInsights();
      this._loadHealth();
      this._timer = setInterval(() => this._silentRefresh(), 10000);
    },

    /** 组件销毁时清理定时器和图表，防止内存泄漏 */
    destroy() {
      if (this._timer) {
        clearInterval(this._timer);
        this._timer = null;
      }
      if (this._chart) {
        this._chart.destroy();
        this._chart = null;
      }
    },

    async refresh() {
      this.loading = true;
      try {
        const [kpis, notifs, unread, projects, quotas, trends] = await Promise.all([
          API.get('/api/statistics/dashboard-kpis').catch(() => ({})),
          API.get('/api/system/notifications', { limit: 5 }).catch(() => []),
          API.get('/api/system/notifications/unread-count').catch(() => ({ count: 0 })),
          API.get('/api/project', { limit: 5 }).catch(() => []),
          API.get('/api/quotation', { limit: 5 }).catch(() => []),
          API.get('/api/history/trends', { days: 30 }).catch(() => [])
        ]);

        this.notifications = this._asArray(notifs);
        this.projects = this._asArray(projects);
        this.quotations = this._asArray(quotas);
        this.trends = this._asArray(trends);
        this.kpis = this._buildKpis(kpis || {}, unread);
        this._buildGreeting();  // KPI 加载后刷新当日概览
        this._renderChart();
      } catch (e) {
        console.error('仪表盘加载失败:', e);
      } finally {
        this.loading = false;
        this.$nextTick(() => lucide.createIcons());
      }
    },

    async _silentRefresh() {
      try {
        const [kpis, unread] = await Promise.all([
          API.get('/api/statistics/dashboard-kpis').catch(() => ({})),
          API.get('/api/system/notifications/unread-count').catch(() => ({ count: 0 }))
        ]);
        this.kpis = this._buildKpis(kpis || {}, unread);
        this._buildGreeting();
      } catch (e) { /* 静默 */ }
    },

    _asArray(resp) {
      if (Array.isArray(resp)) return resp;
      if (resp && Array.isArray(resp.items)) return resp.items;
      if (resp && Array.isArray(resp.data)) return resp.data;
      return [];
    },

    /** 构建欢迎横幅的问候语和当日概览数据 */
    _buildGreeting() {
      const hour = new Date().getHours();
      let greet = '晚上好';
      if (hour < 6) greet = '凌晨好';
      else if (hour < 12) greet = '上午好';
      else if (hour < 14) greet = '中午好';
      else if (hour < 18) greet = '下午好';
      this.greeting = `${greet}，工程师！`;

      const date = new Date();
      const weekDay = ['日', '一', '二', '三', '四', '五', '六'][date.getDay()];
      this.todaySummary = `今天是 ${date.getMonth() + 1} 月 ${date.getDate()} 日 星期${weekDay}，祝您工作顺利`;

      // 从 KPI 同步当日概览（KPI 未加载时为 0）
      const findKpi = (key) => (this.kpis.find(k => k.key === key) || {}).value || 0;
      this.todayCalcs = findKpi('calculations');
      this.weekProjects = findKpi('projects');
      this.monthQuotes = findKpi('quotations');
      this.activeDrawings = findKpi('drawings');
    },

    /** 加载 AI 建议（API 失败时降级为本地默认建议） */
    async _loadAiSuggestion() {
      try {
        const resp = await API.get('/api/ai/quick-questions', { scenario: 'mold_design' }).catch(() => null);
        if (resp && resp.suggestion) {
          this.aiSuggestion = resp.suggestion;
        } else if (resp && Array.isArray(resp.questions) && resp.questions.length > 0) {
          this.aiSuggestion = resp.questions[0];
        } else {
          this.aiSuggestion = '今日建议：检查最近 3 个项目的回弹补偿参数，可提升模具寿命 15%。点击"一键应用"打开 AI 助手获取详细方案。';
        }
      } catch (e) {
        this.aiSuggestion = '今日建议：使用 AI 助手优化工艺参数，平均可缩短设计周期 30%。';
      }
    },

    /** 从 this.projects 构建待办事项（复用 refresh() 已拉取的数据，不重复请求） */
    _buildTodos() {
      try {
        const arr = this.projects;
        const priorityMap = [
          { priority: 'danger', label: '紧急' },
          { priority: 'warning', label: '高' },
          { priority: 'info', label: '中' },
          { priority: 'info', label: '中' },
          { priority: 'info', label: '低' }
        ];
        this.todos = arr.slice(0, 5).map((p, i) => {
          const pm = priorityMap[i] || priorityMap[4];
          return {
            id: p.id || (i + 1),
            title: p.name || p.project_name || `项目任务 #${p.id || i + 1}`,
            done: false,
            priority: pm.priority,
            priorityLabel: pm.label,
            due: p.deadline || p.due_date || p.expected_end || '本周内'
          };
        });
      } catch (e) {
        this.todos = [];
      }
    },

    /** 应用 AI 建议（跳转到 AI 助手页） */
    applyAiSuggestion() {
      if (window.App && App.toast) {
        App.toast('info', 'AI 建议', '已应用建议，跳转到 AI 助手面板');
      }
      this.$root.navigate('ai_chat');
      this.aiSuggestion = '';
    },

    /** 关闭 AI 建议卡 */
    dismissAiSuggestion() {
      this.aiSuggestion = '';
    },

    // ============ 智能洞察区方法 ============

    /** 一键刷新所有智能洞察（顶部"刷新洞察"按钮入口） */
    async refreshInsights() {
      this._loadRecentPages();
      this._buildTodoRecommendations();
      await Promise.all([this._loadInsights(), this._loadHealth()]);
      if (window.App && App.toast) {
        App.toast('success', '刷新完成', '智能洞察已更新');
      }
    },

    /** 加载智能预警洞察（/api/smart/statistics-insights） */
    async _loadInsights() {
      this.insightsLoading = true;
      try {
        const data = await API.get('/api/smart/statistics-insights', { days: 30 }).catch(() => null);
        const list = (data && Array.isArray(data.insights)) ? data.insights : [];
        // 按 level 排序：critical > warning > info > success
        const order = { critical: 0, warning: 1, info: 2, success: 3 };
        this.insights = list.sort((a, b) => (order[a.level] || 9) - (order[b.level] || 9));
      } catch (e) {
        this.insights = [];
      } finally {
        this.insightsLoading = false;
        this.$nextTick(() => lucide.createIcons());
      }
    },

    /** 加载系统健康度评分（/api/smart/diagnose） */
    async _loadHealth() {
      this.healthLoading = true;
      try {
        const data = await API.get('/api/smart/diagnose').catch(() => null);
        if (data && typeof data.score === 'number') {
          this.healthScore = data.score;
          this.healthSummary = data.summary || '';
          if (data.score >= 85) this.healthStatus = 'healthy';
          else if (data.score >= 60) this.healthStatus = 'warning';
          else this.healthStatus = 'critical';
        } else {
          this.healthScore = 0;
          this.healthSummary = '诊断接口不可用';
          this.healthStatus = 'critical';
        }
      } catch (e) {
        this.healthScore = 0;
        this.healthSummary = '诊断失败';
        this.healthStatus = 'critical';
      } finally {
        this.healthLoading = false;
        this.$nextTick(() => lucide.createIcons());
      }
    },

    /** 构建今日待办推荐（基于项目/报价状态 + SmartHistory 本地计算记录数） */
    _buildTodoRecommendations() {
      const recs = [];
      try {
        // 1. 报价待审核（status 包含"审"/"review"/"待"）
        const pendingQuotes = this.quotations.filter(q => {
          const s = String(q.status || '').toLowerCase();
          return s.includes('审') || s.includes('review') || s.includes('待') || s.includes('draft') || s.includes('草');
        });
        if (pendingQuotes.length > 0) {
          recs.push({
            key: 'quotes_pending', icon: 'receipt', target: 'quotation',
            title: `${pendingQuotes.length} 个报价待审核`,
            desc: '点击进入报价管理处理',
            count: pendingQuotes.length, badgeClass: 'badge-warning'
          });
        }

        // 2. 项目即将交付（有 deadline/due_date 且本周内）
        const now = new Date();
        const weekLater = new Date(now.getTime() + 7 * 24 * 3600 * 1000);
        const dueProjects = this.projects.filter(p => {
          const d = p.deadline || p.due_date || p.expected_end;
          if (!d) return false;
          const dt = new Date(d);
          return !isNaN(dt.getTime()) && dt >= now && dt <= weekLater;
        });
        if (dueProjects.length > 0) {
          recs.push({
            key: 'projects_due', icon: 'folder-kanban', target: 'project',
            title: `${dueProjects.length} 个项目即将交付`,
            desc: '本周内到期，请关注进度',
            count: dueProjects.length, badgeClass: 'badge-danger'
          });
        }

        // 3. 本地未保存计算记录（SmartHistory 各桶累计条数，localStorage 即未同步）
        const unsavedCount = this._countSmartHistoryItems();
        if (unsavedCount > 0) {
          recs.push({
            key: 'calcs_unsaved', icon: 'calculator', target: 'engineering',
            title: `${unsavedCount} 个计算未保存`,
            desc: '本地暂存记录，建议入库归档',
            count: unsavedCount, badgeClass: 'badge-info'
          });
        }

        // 4. 未读通知兜底（若无以上待办，提示未读通知数）
        if (recs.length === 0) {
          const unread = (this.kpis.find(k => k.key === 'unread') || {}).value || 0;
          if (unread > 0) {
            recs.push({
              key: 'unread_notifs', icon: 'bell', target: 'notification_center',
              title: `${unread} 条未读通知`,
              desc: '点击查看通知中心',
              count: unread, badgeClass: 'badge-info'
            });
          }
        }
      } catch (e) { /* ignore */ }
      this.todoRecommendations = recs;
    },

    /** 从 SmartHistory 各桶统计最近计算记录总数 */
    _countSmartHistoryItems() {
      try {
        if (!window.SmartHistory) return 0;
        const data = SmartHistory._load ? SmartHistory._load() : {};
        let total = 0;
        Object.values(data).forEach(bucket => {
          if (Array.isArray(bucket)) total += bucket.length;
        });
        return total;
      } catch (e) { return 0; }
    },

    /** 从 SmartHistory 读取最近常用页面（按各桶最新记录时间排序，去重 pageKey） */
    _loadRecentPages() {
      try {
        if (!window.SmartHistory) { this.recentPages = []; return; }
        const data = SmartHistory._load ? SmartHistory._load() : {};
        const pageMap = {};  // pageKey → 最新 ts
        Object.keys(data).forEach(bucketKey => {
          const pageKey = bucketKey.split('::')[0];
          const bucket = data[bucketKey] || [];
          if (!bucket.length) return;
          const latestTs = bucket.reduce((mx, it) => Math.max(mx, it.ts || 0), 0);
          if (!pageMap[pageKey] || pageMap[pageKey] < latestTs) {
            pageMap[pageKey] = latestTs;
          }
        });
        const sorted = Object.entries(pageMap)
          .sort((a, b) => b[1] - a[1])
          .slice(0, 5)
          .map(([key, ts]) => ({
            key,
            label: this._pageLabels[key] || key,
            icon: (window.PAGE_ICONS && PAGE_ICONS[key]) || 'file',
            time: SmartHistory.formatTime(ts)
          }));
        this.recentPages = sorted;
      } catch (e) {
        this.recentPages = [];
      }
    },

    /** 洞察 level → 图标 */
    insightIcon(level) {
      const map = { critical: 'alert-octagon', warning: 'alert-triangle', info: 'info', success: 'check-circle' };
      return map[level] || 'bell';
    },

    /** 洞察 level → badge 类 */
    insightBadgeClass(level) {
      const map = { critical: 'badge-danger', warning: 'badge-warning', info: 'badge-info', success: 'badge-success' };
      return map[level] || 'badge-info';
    },

    /** 洞察 level → 中文标签 */
    insightLevelLabel(level) {
      const map = { critical: '严重', warning: '警告', info: '提示', success: '正常' };
      return map[level] || '提示';
    },

    /** 健康度评分 → 颜色类 */
    healthColorClass() {
      if (this.healthStatus === 'healthy') return 'health-good';
      if (this.healthStatus === 'warning') return 'health-warning';
      return 'health-critical';
    },

    /** 健康度评分 → badge 类 */
    healthBadgeClass() {
      if (this.healthStatus === 'healthy') return 'badge-success';
      if (this.healthStatus === 'warning') return 'badge-warning';
      return 'badge-danger';
    },

    /** 健康度评分 → 状态文案 */
    healthStatusLabel() {
      if (this.healthLoading) return '检测中';
      if (this.healthStatus === 'healthy') return '良好';
      if (this.healthStatus === 'warning') return '需关注';
      if (this.healthStatus === 'critical') return '异常';
      return '未知';
    },

    /** 跳转到系统健康检查页 */
    goHealth() {
      if (window.App && typeof App.navigate === 'function') {
        App.navigate('health_check');
      } else {
        location.hash = '#/health_check';
      }
    },

    /** 跳转到指定页面（用于待办推荐/最近常用点击） */
    goTo(target) {
      if (!target) return;
      if (window.App && typeof App.navigate === 'function') {
        App.navigate(target);
      } else {
        location.hash = `#/${target}`;
      }
    },

    /** 切换待办事项状态 */
    toggleTodo(todo) {
      if (todo.done && window.App && App.toast) {
        App.toast('success', '已完成', todo.title);
      }
    },

    _buildKpis(kpis, unread) {
      const projectCount = kpis.projects || kpis.project_count || this.projects.length;
      const quoteCount = kpis.quotations || kpis.quotation_count || this.quotations.length;
      const drawingCount = kpis.drawings || kpis.drawing_count || 0;
      const calcCount = kpis.calculations || kpis.calc_count || 0;
      const unreadCount = (unread && unread.count) || 0;
      const profit = kpis.profit || kpis.monthly_profit || 0;
      return [
        { key: 'projects', label: '进行中项目', value: projectCount, icon: 'folder-kanban', trend: 'up', trendText: '活跃', color: 'brand' },
        { key: 'quotations', label: '报价单数', value: quoteCount, icon: 'receipt', trend: 'up', trendText: '本月', color: 'info' },
        { key: 'drawings', label: '图纸总数', value: drawingCount, icon: 'file-image', trend: 'up', trendText: '累计', color: 'success' },
        { key: 'calculations', label: '计算次数', value: calcCount, icon: 'calculator', trend: 'up', trendText: '累计', color: 'warning' },
        { key: 'unread', label: '未读通知', value: unreadCount, icon: 'bell', trend: unreadCount > 0 ? 'up' : 'flat', trendText: unreadCount > 0 ? '待处理' : '已清', color: 'danger' },
        { key: 'profit', label: '本月利润(元)', value: profit, decimals: 2, icon: 'trending-up', trend: profit >= 0 ? 'up' : 'down', trendText: '本月', color: 'success' }
      ];
    },

    _renderChart() {
      this.$nextTick(() => {
        const canvas = this.$refs.trendCanvas;
        if (!canvas || !canvas.isConnected || !window.Chart) return;
        if (this._chart) { this._chart.destroy(); this._chart = null; }
        if (this.trends.length === 0) return;
        const labels = this.trends.map(t => t.date || t.day || t.label || '');
        const data = this.trends.map(t => t.count || t.value || t.total || 0);
        const ctx = canvas.getContext('2d');
        if (!ctx) return;
        try {
          this._chart = App.createChart(ctx, {
          type: 'line',
          data: {
            labels,
            datasets: [{
              label: '计算次数',
              data,
              borderColor: '#1677ff',
              backgroundColor: 'rgba(22, 119, 255, 0.14)',
              tension: 0.4,
              fill: true,
              pointRadius: 3,
              pointHoverRadius: 5,
              pointBackgroundColor: '#13c2c2',
              borderWidth: 2
            }]
          },
          options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: { legend: { display: false } },
            scales: {
              x: { grid: { color: 'rgba(22, 119, 255, 0.10)' }, ticks: { color: '#8cb3e0', maxTicksLimit: 10 } },
              y: { grid: { color: 'rgba(22, 119, 255, 0.10)' }, ticks: { color: '#8cb3e0' }, beginAtZero: true }
            }
          }
        });
      } catch (e) {
        console.warn('[仪表盘] 图表渲染失败:', e.message);
      }
      });
    },

    notifIcon(type) {
      const map = { info: 'info', success: 'check-circle', warning: 'alert-triangle', danger: 'x-circle', error: 'x-circle' };
      return map[type] || 'bell';
    },

    projectStatusClass(status) {
      const s = String(status || '').toLowerCase();
      if (s.includes('完') || s.includes('done') || s.includes('finish')) return 'success';
      if (s.includes('进') || s.includes('ing') || s.includes('active')) return 'info';
      if (s.includes('待') || s.includes('wait') || s.includes('pause')) return 'warning';
      if (s.includes('取') || s.includes('cancel')) return 'danger';
      return 'info';
    },

    quoteStatusClass(status) {
      const s = String(status || '').toLowerCase();
      if (s.includes('通') || s.includes('approve')) return 'success';
      if (s.includes('审') || s.includes('review')) return 'warning';
      if (s.includes('驳') || s.includes('reject')) return 'danger';
      if (s.includes('草') || s.includes('draft')) return 'info';
      return 'info';
    },

    formatTime(time) {
      if (!time) return '';
      return App.formatRelativeTime(time);
    }
  };
}

window.dashboardPage = dashboardPage;
