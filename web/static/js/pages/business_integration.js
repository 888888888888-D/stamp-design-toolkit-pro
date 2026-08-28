/* business_integration 页面 —— 系统集成配置 + 跨模块数据聚合
   新增智能化能力:
     - 场景模板栏(金蝶 ERP / SAP ERP / 本地 MES / WMS 仓储)
     - 集成类型卡片选择(ERP/MES/WMS/CRM)
     - 连接测试(模拟异步 + /api/smart/diagnose 风格)
     - 字段映射表(新增/删除/启停)
     - 集成日志(mock 最近 10 条)
     - AI 配置建议 + SmartHistory 记录
   保留原有聚合调用:
     GET /api/statistics/dashboard-kpis
     GET /api/project
     GET /api/quotation
     GET /api/history/trends
     GET /api/statistics/customers  */

function businessIntegrationPage() {
  return {
    // ---- 原有聚合数据 ----
    kpis: [],
    projects: [],
    quotations: [],
    trends: [],
    customers: [],
    _trendChart: null,
    _custChart: null,

    // ---- 智能化:场景模板 + 集成类型(静态字段,避免 getter 返回新数组)----
    scenes: [],
    integrationTypes: [],
    activeScene: '',

    // ---- 集成配置参数 ----
    params: { integration_type: '', vendor: '', api_version: '', endpoint: '', sync_frequency: 'hourly' },

    // ---- 连接测试 ----
    connectionTesting: false,
    connectionResult: null,

    // ---- 字段映射 ----
    fieldMappings: [],

    // ---- 集成日志(mock)----
    logs: [],

    async init() {
      // 一次性从全局 SMART_* 读取静态数据
      this.scenes = (window.SMART_SCENES && window.SMART_SCENES.business_integration) || [];
      this.integrationTypes = window.SMART_INTEGRATION_TYPES || [];
      this._initDefaultMappings();
      this._initMockLogs();
      await this.refresh();
    },

    destroy() {
      if (this._trendChart) { this._trendChart.destroy(); this._trendChart = null; }
      if (this._custChart) { this._custChart.destroy(); this._custChart = null; }
    },

    /** 初始化默认字段映射 */
    _initDefaultMappings() {
      this.fieldMappings = [
        { source: '物料编码', target: 'material_code', enabled: true },
        { source: '物料名称', target: 'material_name', enabled: true },
        { source: '规格型号', target: 'specification', enabled: true },
        { source: '单位',     target: 'unit',           enabled: true },
        { source: '库存数量', target: 'stock_qty',      enabled: false }
      ];
    },

    /** 初始化 mock 集成日志(最近 10 条) */
    _initMockLogs() {
      const now = Date.now();
      this.logs = [
        { ts: now - 1000 * 60 * 5,       action: '物料同步', status: 'success', msg: '同步 128 条物料记录' },
        { ts: now - 1000 * 60 * 30,      action: '订单推送', status: 'success', msg: '推送 12 条销售订单' },
        { ts: now - 1000 * 60 * 60 * 2,  action: '库存盘点', status: 'warning', msg: '3 条库存差异待确认' },
        { ts: now - 1000 * 60 * 60 * 5,  action: '工单回传', status: 'success', msg: '回传 8 条完工工单' },
        { ts: now - 1000 * 60 * 60 * 8,  action: '连接检测', status: 'success', msg: 'ERP 连接正常' },
        { ts: now - 1000 * 60 * 60 * 24, action: '客户同步', status: 'danger',  msg: 'CRM 鉴权失败,请检查 API Key' },
        { ts: now - 1000 * 60 * 60 * 26, action: 'BOM 同步', status: 'success', msg: '同步 24 条 BOM 记录' },
        { ts: now - 1000 * 60 * 60 * 30, action: '质检回传', status: 'warning', msg: '2 条质检记录格式异常' },
        { ts: now - 1000 * 60 * 60 * 48, action: '入库同步', status: 'success', msg: '同步 56 条入库单' },
        { ts: now - 1000 * 60 * 60 * 50, action: '出库同步', status: 'success', msg: '同步 43 条出库单' }
      ];
    },

    /** 追加一条日志到顶部,保留最近 10 条 */
    _addLog(action, status, msg) {
      this.logs.unshift({ ts: Date.now(), action, status, msg });
      if (this.logs.length > 10) this.logs = this.logs.slice(0, 10);
    },

    /** 跳转到对应业务模块 */
    navigateTo(key) {
      if (window.App && typeof App.navigate === 'function') {
        App.navigate(key);
      } else {
        location.hash = '#/' + key;
      }
    },

    // ============ 智能化:场景模板 ============
    /** 应用场景模板:一键填入集成类型+厂商+API版本,并通过 SceneBarHelper 记录历史 */
    applyScene(sc) {
      if (!sc) return;
      if (window.SceneBarHelper) {
        // SceneBarHelper.apply 会合并 params 并记录 SmartHistory
        this.params = window.SceneBarHelper.apply('business_integration', sc, this.params, '');
      } else if (window.SmartPresets) {
        this.params = window.SmartPresets.applyScene(sc, this.params);
      } else {
        this.params = { ...this.params, ...sc.params };
      }
      this.activeScene = sc.key;
      this.connectionResult = null;
      this.$nextTick(() => { lucide.createIcons(); Toast.success('已应用「' + sc.label + '」场景'); });
    },

    // ============ 集成类型卡片选择 ============
    pickIntegrationType(value) {
      this.params.integration_type = value;
      this.connectionResult = null;
    },

    // ============ 连接测试 ============
    /** 模拟异步调用,1 秒后返回 {ok, msg};优先尝试 /api/smart/diagnose 风格接口 */
    async testConnection() {
      if (!this.params.integration_type) {
        Toast.warning('请先选择集成类型'); return;
      }
      this.connectionTesting = true;
      this.connectionResult = null;
      try {
        let result = null;
        // 优先尝试调用诊断接口(实际可能不存在,失败则走模拟)
        try {
          const data = await API.get('/api/smart/diagnose', {
            integration_type: this.params.integration_type,
            vendor: this.params.vendor,
            api_version: this.params.api_version,
            endpoint: this.params.endpoint
          });
          if (data && (data.ok !== undefined || data.status)) {
            result = {
              ok: data.ok !== false && data.status !== 'fail',
              msg: data.msg || data.message || '连接成功'
            };
          }
        } catch (e) { /* 接口不可用,走模拟 */ }

        // 模拟异步 1 秒返回
        if (!result) {
          await new Promise(r => setTimeout(r, 1000));
          const filled = this.params.vendor && this.params.api_version;
          if (filled) {
            result = {
              ok: true,
              msg: '连接成功:已连通 ' + this.params.vendor + ' ' + this.params.api_version + (this.params.endpoint ? ' (' + this.params.endpoint + ')' : '')
            };
          } else {
            result = { ok: false, msg: '连接失败:缺少厂商或 API 版本信息,请补全配置' };
          }
        }

        this.connectionResult = result;
        this._addLog('连接测试', result.ok ? 'success' : 'danger', result.msg);
        if (result.ok) Toast.success('连接测试成功', result.msg);
        else Toast.error('连接测试失败', result.msg);
      } finally {
        this.connectionTesting = false;
      }
    },

    // ============ 字段映射 ============
    addMapping() {
      this.fieldMappings.push({ source: '', target: '', enabled: true });
    },
    removeMapping(idx) {
      this.fieldMappings.splice(idx, 1);
    },
    toggleMapping(idx) {
      this.fieldMappings[idx].enabled = !this.fieldMappings[idx].enabled;
    },

    // ============ AI 配置建议 ============
    aiSuggest() {
      if (window.SmartAIButton) {
        const params = {
          ...this.params,
          field_mappings: this.fieldMappings.filter(m => m.enabled),
          connection: this.connectionResult
        };
        window.SmartAIButton.open(
          'business_integration',
          params,
          '',
          '请基于以下集成配置给出建议:集成类型=' + (this.params.integration_type || '未选择') + ',厂商=' + (this.params.vendor || '未填写') + ',API版本=' + (this.params.api_version || '未填写')
        );
      } else {
        Toast.warning('AI 助手不可用');
      }
    },

    // ============ 保存配置 ============
    saveConfig() {
      if (!this.params.integration_type) {
        Toast.warning('请先选择集成类型'); return;
      }
      // 记录到 SmartHistory
      if (window.SmartHistory) {
        window.SmartHistory.record('business_integration', {
          ...this.params,
          mappings_count: this.fieldMappings.filter(m => m.enabled).length
        }, '', { source: 'save' });
      }
      this._addLog('保存配置', 'success', '集成配置已保存(' + this.fieldMappings.length + ' 条映射)');
      Toast.success('配置已保存');
    },

    // ============ 日志展示辅助 ============
    formatLogTime(ts) {
      if (window.SmartHistory && typeof window.SmartHistory.formatTime === 'function') {
        return window.SmartHistory.formatTime(ts);
      }
      if (!ts) return '';
      const d = new Date(ts);
      return (d.getMonth() + 1) + '/' + d.getDate() + ' ' + String(d.getHours()).padStart(2, '0') + ':' + String(d.getMinutes()).padStart(2, '0');
    },
    logLabel(s) {
      const map = { success: '成功', warning: '警告', danger: '失败', info: '信息' };
      return map[s] || s || '未知';
    },
    logBadge(s) {
      const map = { success: 'badge-success', warning: 'badge-warning', danger: 'badge-danger', info: 'badge-brand' };
      return map[s] || 'badge-brand';
    },

    // ============ 原有聚合逻辑(保留)============
    async refresh() {
      try {
        const [kpis, projects, quotations, trends, customers] = await Promise.all([
          API.get('/api/statistics/dashboard-kpis'),
          API.get('/api/project', { limit: 8 }),
          API.get('/api/quotation', { limit: 8 }),
          API.get('/api/history/trends', { days: 30 }),
          API.get('/api/statistics/customers')
        ]);
        this.kpis = this._buildKpis(this._asObj(kpis));
        this.projects = this._asArray(projects);
        this.quotations = this._asArray(quotations);
        this.trends = this._asArray(trends);
        this.customers = this._asArray(customers);
        this.$nextTick(() => { this._renderTrend(); this._renderCustomer(); lucide.createIcons(); });
      } catch (e) { console.error('加载失败:', e); }
    },

    _buildKpis(k) {
      return [
        { label: '总销售额', value: this._fmt(k.total_sales || k.sales_total), icon: 'dollar-sign', color: 'kpi-success' },
        { label: '总利润', value: this._fmt(k.total_profit || k.profit), icon: 'trending-up', color: 'kpi-brand' },
        { label: '进行项目', value: k.project_count || k.projects || '-', icon: 'folder-kanban', color: 'kpi-info' },
        { label: '报价单数', value: k.quote_count || k.quotations || '-', icon: 'receipt', color: 'kpi-warning' },
        { label: '客户总数', value: k.customer_count || k.customers || '-', icon: 'users', color: 'kpi-info' },
        { label: '计算总数', value: k.calc_count || k.calculations || '-', icon: 'calculator', color: 'kpi-brand' }
      ];
    },

    _renderTrend() {
      if (!this.$refs.trendCanvas || this.trends.length === 0) return;
      if (this._trendChart) { this._trendChart.destroy(); this._trendChart = null; }
      const ctx = this.$refs.trendCanvas.getContext('2d');
      const labels = this.trends.map((t, i) => t.date || t.day || (i + 1));
      const values = this.trends.map(t => t.count || t.value || 0);
      this._trendChart = App.createChart(ctx, {
        type: 'line',
        data: { labels, datasets: [{ label: '活动趋势', data: values, borderColor: '#1677ff', backgroundColor: 'rgba(22, 119, 255, 0.14)', fill: true, tension: 0.4 }] },
        options: { responsive: true, plugins: { legend: { labels: { color: '#8cb3e0' } } }, scales: { x: { ticks: { color: '#8cb3e0' }, grid: { color: 'rgba(22, 119, 255, 0.10)' } }, y: { ticks: { color: '#8cb3e0' }, grid: { color: 'rgba(22, 119, 255, 0.10)' } } } }
      });
    },

    _renderCustomer() {
      if (!this.$refs.customerCanvas || this.customers.length === 0) return;
      if (this._custChart) { this._custChart.destroy(); this._custChart = null; }
      const ctx = this.$refs.customerCanvas.getContext('2d');
      const labels = this.customers.map(c => c.name || c.customer || '未知');
      const values = this.customers.map(c => c.count || c.value || c.amount || 0);
      this._custChart = App.createChart(ctx, {
        type: 'doughnut',
        data: { labels, datasets: [{ data: values, backgroundColor: ['#1677ff', '#13c2c2', '#52c41a', '#faad14', '#ff4d4f', '#722ed1', '#fa8c16'], centerText: { display: true, label: '客户分布' } }] },
        options: { responsive: true, plugins: { legend: { position: 'right', labels: { color: '#8cb3e0' } } } }
      });
    },

    projectLabel(s) {
      const map = { planning: '规划中', in_progress: '进行中', completed: '已完成', paused: '已暂停' };
      return map[s] || s || '未知';
    },
    projectTag(s) {
      const map = { planning: 'tag-info', in_progress: 'tag-warning', completed: 'tag-success', paused: 'tag-danger' };
      return map[s] || 'tag-info';
    },
    formatMoney(v) {
      if (v === null || v === undefined || v === '') return '-';
      const n = parseFloat(v);
      return isNaN(n) ? '-' : '¥' + n.toFixed(0);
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
window.businessIntegrationPage = businessIntegrationPage;
