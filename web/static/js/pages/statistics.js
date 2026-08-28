/* statistics 页面 —— 调用全部 6 个 /api/statistics/* 端点 */

function statisticsPage() {
  return {
    currentTab: '',
    dateStart: '',
    dateEnd: '',
    advancedCollapsed: true,
    chartType: 'line',
    groupBy: 'month',
    kpis: { sales: [], profit: [], customers: [], products: [], calc: [] },
    data: { sales: [], profit: [], customers: [], products: [], calc: [] },
    _chart: null,

    // 智能化相关状态
    period: 30,            // 周期：7 / 30 / 90 天
    insights: [],          // 智能洞察列表（来自 /api/smart/statistics-insights）
    anomalies: [],         // 异常识别结果（本地统计算法）
    insightsLoading: false,
    exporting: false,

    chartTitles: {
      sales: '销售趋势', profit: '利润分析',
      customers: '客户分布', products: '产品分布', calc: '计算频率'
    },

    async init() {
      // 初始化默认周期为 30 天，并同步日期范围
      this._applyPeriodDates(this.period);
      await this.refresh();
    },

    destroy() {
      if (this._chart) { this._chart.destroy(); this._chart = null; }
    },

    /* 静态字段（避免 getter 每次返回新数组导致 Alpine x-for anchor 丢失） */
    currentKpis: [],
    currentData: [],
    currentColumns: [],

    async refresh() {
      const params = { start: this.dateStart, end: this.dateEnd };
      try {
        const [kpis, sales, profit, customers, products, calc] = await Promise.all([
          API.get('/api/statistics/dashboard-kpis'),
          API.get('/api/statistics/sales', params),
          API.get('/api/statistics/profit', params),
          API.get('/api/statistics/customers'),
          API.get('/api/statistics/products'),
          API.get('/api/statistics/calc')
        ]);
        this.kpis = this._buildKpis(kpis, sales, profit, customers, products, calc);
        this.data = { sales: this._asArray(sales), profit: this._asArray(profit),
          customers: this._asArray(customers), products: this._asArray(products),
          calc: this._asArray(calc) };
        if (!this.currentTab) this.switchTab('sales');
        else {
          this._refreshCurrentTab();
          this._renderChart();
        }
        // 数据加载完成后识别异常点
        this.detectAnomalies();
      } catch (e) { console.error('统计加载失败:', e); }
      // 智能洞察独立加载（失败不影响主流程）
      this.loadInsights();
    },

    /** 切换周期：同步日期范围并重新加载所有图表与洞察 */
    async switchPeriod(days) {
      this.period = days;
      this._applyPeriodDates(days);
      await this.refresh();
    },

    /** 根据周期天数同步 dateStart / dateEnd（最近 N 天） */
    _applyPeriodDates(days) {
      const end = new Date();
      const start = new Date(end.getTime() - days * 24 * 3600 * 1000);
      this.dateStart = start.toISOString().slice(0, 10);
      this.dateEnd = end.toISOString().slice(0, 10);
    },

    /** 加载智能洞察：调用 /api/smart/statistics-insights */
    async loadInsights() {
      this.insightsLoading = true;
      try {
        const data = await API.get('/api/smart/statistics-insights', { days: this.period });
        this.insights = this._asArray(data);
      } catch (e) {
        console.error('智能洞察加载失败:', e);
        this.insights = [];
      } finally {
        this.insightsLoading = false;
        this.$nextTick(() => { if (window.lucide) lucide.createIcons(); });
      }
    },

    /**
     * 异常识别：基于当前已加载的图表数据，识别突增/突降点
     * 算法：对 sales 与 calc 序列计算均值与标准差，偏离阈值即标记
     */
    detectAnomalies() {
      const anomalies = [];
      const sources = [
        { key: 'calc', label: '计算频率' },
        { key: 'sales', label: '销售趋势' }
      ];
      for (const src of sources) {
        const arr = this.data[src.key] || [];
        if (arr.length < 3) continue;
        const nums = arr.map(d => {
          for (const k in d) { if (typeof d[k] === 'number') return d[k]; }
          return 0;
        });
        const labels = arr.map((d, i) => d.name || d.label || d.date || d.month || (i + 1));
        const mean = nums.reduce((a, b) => a + b, 0) / nums.length;
        const variance = nums.reduce((a, b) => a + (b - mean) ** 2, 0) / nums.length;
        const std = Math.sqrt(variance);
        // 阈值取均值 50% 或 1.5 倍标准差中的较大者，避免低方差误报
        const threshold = Math.max(mean * 0.5, std * 1.5);
        if (threshold <= 0) continue;
        for (let i = 0; i < nums.length; i++) {
          const v = nums[i];
          if (Math.abs(v - mean) > threshold) {
            const direction = v > mean ? '突增' : '突降';
            const pct = mean > 0 ? ((v - mean) / mean * 100).toFixed(1) : '0';
            anomalies.push({
              label: `${src.label} · ${labels[i]}`,
              type: direction,
              desc: `数值 ${App.formatNumber(v, 2)}，偏离均值 ${pct}%（均值 ${App.formatNumber(mean, 2)}）`
            });
          }
        }
      }
      this.anomalies = anomalies;
    },

    /** 导出 markdown 报告：拉取最新洞察 + 当前数据，组合为 .md 文件下载 */
    async exportReport() {
      this.exporting = true;
      try {
        // 若本地无洞察，先拉取一次
        let insights = this.insights;
        if (insights.length === 0) {
          const data = await API.get('/api/smart/statistics-insights', { days: this.period });
          insights = this._asArray(data);
          this.insights = insights;
        }
        const md = this._buildMarkdownReport(insights);
        const blob = new Blob([md], { type: 'text/markdown;charset=utf-8' });
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `统计报告_${this.period}天_${new Date().toISOString().slice(0, 10)}.md`;
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
        URL.revokeObjectURL(url);
        if (window.Toast) Toast.success('报告已导出');
      } catch (e) {
        console.error('导出报告失败:', e);
        if (window.Toast) Toast.error('导出失败');
      } finally {
        this.exporting = false;
      }
    },

    /** 构建 markdown 报告内容 */
    _buildMarkdownReport(insights) {
      const lines = [];
      lines.push('# 统计分析报告');
      lines.push('');
      lines.push(`> 周期：最近 ${this.period} 天  `);
      lines.push(`> 生成时间：${new Date().toLocaleString('zh-CN')}`);
      lines.push('');
      lines.push('## 一、KPI 概览');
      lines.push('');
      for (const tab of ['sales', 'profit', 'customers', 'products', 'calc']) {
        lines.push(`### ${this.chartTitles[tab]}`);
        const kpiArr = this.kpis[tab] || [];
        if (kpiArr.length === 0) { lines.push('- 暂无数据'); lines.push(''); continue; }
        for (const k of kpiArr) {
          lines.push(`- **${k.label}**：${k.value}`);
        }
        lines.push('');
      }
      lines.push('## 二、智能洞察');
      lines.push('');
      if (!insights || insights.length === 0) {
        lines.push('- 暂无洞察');
      } else {
        for (const ins of insights) {
          const lvl = (ins.level || 'info').toUpperCase();
          lines.push(`- **[${lvl}] ${ins.title || ''}**：${ins.desc || ''}`);
        }
      }
      lines.push('');
      lines.push('## 三、异常识别');
      lines.push('');
      if (this.anomalies.length === 0) {
        lines.push('- 未识别到异常波动');
      } else {
        for (const an of this.anomalies) {
          lines.push(`- **${an.label}**（${an.type}）：${an.desc}`);
        }
      }
      lines.push('');
      lines.push('---');
      lines.push('*本报告由模具冲压设计辅助工具自动生成*');
      return lines.join('\n');
    },

    /** 洞察 level → lucide 图标名 */
    insightIcon(level) {
      const map = { danger: 'alert-circle', warning: 'alert-triangle', success: 'check-circle', info: 'info' };
      return map[level] || 'lightbulb';
    },
    /** 洞察 level → badge class */
    insightBadgeClass(level) {
      const map = { danger: 'badge-danger', warning: 'badge-warning', success: 'badge-success', info: 'badge-info' };
      return map[level] || 'badge-info';
    },
    /** 洞察 level → 中文文本 */
    insightLevelText(level) {
      const map = { danger: '严重', warning: '警告', success: '正常', info: '提示' };
      return map[level] || (level || '提示');
    },

    /** 刷新当前 tab 对应的 KPI / 数据 / 列定义（避免 getter 返回新数组） */
    _refreshCurrentTab() {
      this.currentKpis = this.kpis[this.currentTab] || [];
      this.currentData = this.data[this.currentTab] || [];
      this.currentColumns = this.currentData.length > 0 ? Object.keys(this.currentData[0]) : [];
    },

    _buildKpis(kpis, sales, profit, customers, products, calc) {
      const k = this._asObj(kpis);
      return {
        sales: [
          { label: '总销售额', value: this._fmt(k.total_sales || k.sales_total), icon: 'dollar-sign', color: 'kpi-success' },
          { label: '订单数', value: k.order_count || k.orders || '-', icon: 'shopping-cart', color: 'kpi-info' },
          { label: '平均订单额', value: this._fmt(k.avg_order), icon: 'trending-up', color: 'kpi-brand' }
        ],
        profit: [
          { label: '总利润', value: this._fmt(k.total_profit || k.profit), icon: 'dollar-sign', color: 'kpi-success' },
          { label: '利润率', value: (k.profit_margin || k.margin) ? (k.profit_margin || k.margin) + '%' : '-', icon: 'percent', color: 'kpi-brand' },
          { label: '成本', value: this._fmt(k.total_cost || k.cost), icon: 'trending-down', color: 'kpi-warning' }
        ],
        customers: [
          { label: '客户总数', value: k.customer_count || k.customers || '-', icon: 'users', color: 'kpi-info' },
          { label: '活跃客户', value: k.active_customers || '-', icon: 'user-check', color: 'kpi-success' },
          { label: '新增客户', value: k.new_customers || '-', icon: 'user-plus', color: 'kpi-brand' }
        ],
        products: [
          { label: '产品种类', value: k.product_count || k.products || '-', icon: 'box', color: 'kpi-info' },
          { label: '热销产品', value: k.top_product || '-', icon: 'award', color: 'kpi-brand' },
          { label: '库存预警', value: k.low_stock || '-', icon: 'alert-triangle', color: 'kpi-warning' }
        ],
        calc: [
          { label: '计算总数', value: k.calc_count || k.calculations || '-', icon: 'calculator', color: 'kpi-info' },
          { label: '今日计算', value: k.today_calc || '-', icon: 'calendar', color: 'kpi-brand' },
          { label: '常用类型', value: k.top_calc_type || '-', icon: 'star', color: 'kpi-success' }
        ]
      };
    },

    switchTab(tab) {
      this.currentTab = tab;
      this._refreshCurrentTab();
      this.$nextTick(() => { this._renderChart(); lucide.createIcons(); });
    },

    /** 重新渲染图表（图表类型切换时调用） */
    rerenderChart() {
      this.$nextTick(() => { this._renderChart(); lucide.createIcons(); });
    },

    /* chartTitle 保留 getter（返回字符串，不返回数组，安全） */
    get chartTitle() { return this.chartTitles[this.currentTab] || ''; },

    _renderChart() {
      if (!this.$refs.chartCanvas || this.currentData.length === 0) return;
      if (this._chart) { this._chart.destroy(); this._chart = null; }
      const ctx = this.$refs.chartCanvas.getContext('2d');
      const data = this.currentData;
      const labels = data.map((d, i) => d.name || d.label || d.month || d.date || (i + 1));
      const valueKey = Object.keys(data[0]).find(k => typeof data[0][k] === 'number') || 'value';
      const values = data.map(d => d[valueKey] || 0);

      const isPie = ['customers', 'products'].includes(this.currentTab);
      // 饼图保持 doughnut；折线/柱状/面积根据 chartType 切换
      const actualType = isPie ? 'doughnut' : (this.chartType === 'bar' ? 'bar' : 'line');
      const isArea = !isPie && this.chartType === 'area';
      this._chart = App.createChart(ctx, {
        type: actualType,
        data: {
          labels,
          datasets: [{
            label: this.chartTitle,
            data: values,
            borderColor: '#1677ff',
            backgroundColor: isPie ? ['#1677ff', '#13c2c2', '#52c41a', '#faad14', '#ff4d4f', '#722ed1'] : (isArea ? 'rgba(22, 119, 255, 0.30)' : (actualType === 'bar' ? 'rgba(22, 119, 255, 0.55)' : 'rgba(22, 119, 255, 0.14)')),
            fill: isArea || !isPie ? isArea : false,
            tension: 0.4,
            borderWidth: 2,
            // 环形图中心文字（设计文档 4.2）
            centerText: isPie ? { display: true, label: this.chartTitle } : undefined
          }]
        },
        options: {
          responsive: true,
          plugins: { legend: { labels: { color: '#8cb3e0' } } },
          scales: isPie ? {} : {
            x: { ticks: { color: '#8cb3e0' }, grid: { color: 'rgba(22, 119, 255, 0.10)' } },
            y: { ticks: { color: '#8cb3e0' }, grid: { color: 'rgba(22, 119, 255, 0.10)' } }
          }
        }
      });
    },

    formatCell(v) {
      if (typeof v === 'number') return App.formatNumber(v, 2);
      if (v === null || v === undefined) return '-';
      return String(v);
    },
    _fmt(v) { return (v === null || v === undefined) ? '-' : App.formatNumber(v, 2); },
    _asArray(resp) {
      if (Array.isArray(resp)) return resp;
      if (resp && Array.isArray(resp.items)) return resp.items;
      if (resp && Array.isArray(resp.data)) return resp.data;
      return [];
    },
    _asObj(resp) { return (resp && typeof resp === 'object') ? resp : {}; }
  };
}
window.statisticsPage = statisticsPage;
