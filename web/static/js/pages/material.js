/* material 页面 —— 智能化改造版
 * 新增能力:
 *   - 场景模板栏(场景卡片一键应用工况)
 *   - 最近使用历史芯片(本地缓存,一键回填)
 *   - 按工况推荐材料(调 /api/smart/recommend-material)
 *   - 多选对比弹窗(调 /api/smart/compare-materials,带高亮+排名)
 *   - 材料智能解读(调 /api/smart/material-insight)
 *   - AI 浮动按钮(携带上下文进入 AI 聊天)
 */

function materialPage() {
  return {
    list: [],
    keyword: '',
    category: '',
    viewMode: 'card', // 设计文档页面3：卡片视图（默认）/ 表格视图
    selected: null,
    editing: false,
    rightTab: 'detail',
    springTable: [],
    builtinList: [],
    _searchTimer: null,

    /* ===== 智能化扩展字段 ===== */
    scenes: [],
    applications: [],
    categories: [],
    activeScene: '',
    activeApplication: '',
    recommendList: [],         // 工况推荐结果列表
    recommendHint: '',         // 推荐提示文案
    recommendShow: false,      // 是否展示推荐面板
    recentList: [],            // 最近使用历史(来自 SmartHistory)
    insightList: [],           // 材料智能解读列表
    insightHint: '',           // 解读提示文案
    compareSet: new Set(),     // 加入对比的材料名集合(用 Set 触发响应式需手动重赋)
    compareModal: false,       // 对比弹窗开关
    compareResult: {           // 对比结果
      items: [],
      metrics: [],
      ranking: [],
      hint: ''
    },

    /** 材料分类标签文本 */
    categoryLabel(c) {
      const map = {
        steel: '钢材', stainless: '不锈钢', copper: '铜合金', aluminum: '铝合金', spring: '弹簧钢',
        '碳钢': '碳钢', '不锈钢': '不锈钢', '铜合金': '铜合金', '铝合金': '铝合金', '弹簧钢': '弹簧钢',
        '模具钢': '模具钢', '钛合金': '钛合金', '磷青铜': '磷青铜', '镀锡钢带': '镀锡钢带',
        '铜镍硅': '铜镍硅', '紫铜': '紫铜', '通用': '通用'
      };
      return map[c] || c || '其他';
    },
    /** 材料分类图标 */
    categoryIcon(c) {
      const map = {
        steel: 'shield', stainless: 'shield-check', copper: 'circle-dot', aluminum: 'hexagon', spring: 'zap',
        '碳钢': 'shield', '不锈钢': 'shield-check', '铜合金': 'circle-dot', '铝合金': 'hexagon', '弹簧钢': 'zap',
        '模具钢': 'wrench', '钛合金': 'atom', '磷青铜': 'circle-dot', '镀锡钢带': 'layers',
        '铜镍硅': 'circle-dot', '紫铜': 'circle-dot', '通用': 'package'
      };
      return map[c] || 'package';
    },

    async init() {
      // 从全局加载场景/工况/分类静态数据
      this.scenes = window.SMART_SCENES?.material || [];
      this.applications = window.SMART_MATERIAL_APPLICATIONS || [];
      this.categories = window.SMART_MATERIAL_CATEGORIES || [];
      await this.loadList();
      this._refreshRecent();
    },

    destroy() {
      if (this._searchTimer) {
        clearTimeout(this._searchTimer);
        this._searchTimer = null;
      }
    },

    async loadList() {
      try {
        const data = await API.get('/api/material', { category: this.category });
        this.list = this._asArray(data);
      } catch (e) { this.list = []; }
    },

    search() {
      if (this._searchTimer) clearTimeout(this._searchTimer);
      this._searchTimer = setTimeout(async () => {
        if (!this.keyword) { await this.loadList(); return; }
        try {
          const data = await API.get('/api/material/search', { keyword: this.keyword });
          this.list = this._asArray(data);
        } catch (e) {}
      }, 300);
    },

    async viewDetail(m) {
      try {
        const detail = await API.get('/api/material/' + m.id);
        this.selected = detail || m;
      } catch (e) { this.selected = m; }
      this.editing = false;
      this.rightTab = 'detail';
      // 记录到 SmartHistory
      if (window.SmartHistory) {
        SmartHistory.record('material', { name: m.name, category: m.category, ...m });
      }
      this._refreshRecent();
      this.$nextTick(() => lucide.createIcons());
      // 自动加载智能解读(若已切到解读 Tab 也立即更新)
      if (this.rightTab === 'insight') this.loadInsight();
    },

    openCreate() {
      this.selected = { name: '', code: '', category: 'steel', shear_strength: '', tensile_strength: '', density: '', elongation: '', note: '' };
      this.editing = true;
      this.rightTab = 'detail';
      this.$nextTick(() => lucide.createIcons());
    },

    editItem(m) {
      this.selected = { ...m };
      this.editing = true;
      this.rightTab = 'detail';
      this.$nextTick(() => lucide.createIcons());
    },

    async save() {
      if (!this.selected.name) { Toast.warning('请填写材料名称'); return; }
      try {
        const numFields = ['shear_strength', 'tensile_strength', 'density', 'elongation'];
        const payload = { ...this.selected };
        numFields.forEach(f => {
          if (payload[f] !== '' && payload[f] !== null) {
            const n = parseFloat(payload[f]);
            if (!isNaN(n)) payload[f] = n;
          }
        });
        if (this.selected.id) {
          await API.put('/api/material/' + this.selected.id, payload);
          Toast.success('已更新');
        } else {
          const res = await API.post('/api/material', payload);
          if (res && res.id) this.selected.id = res.id;
          Toast.success('已创建');
        }
        this.editing = false;
        await this.loadList();
      } catch (e) { console.error('保存失败:', e); }
    },

    async deleteItem(m) {
      if (!confirm('确认删除材料 "' + (m.name || m.id) + '"？')) return;
      try {
        await API.del('/api/material/' + m.id);
        Toast.success('已删除');
        if (this.selected && this.selected.id === m.id) this.selected = null;
        // 同步移除对比
        if (this.compareSet.has(m.name)) {
          this.compareSet.delete(m.name);
          this.compareSet = new Set(this.compareSet);
        }
        await this.loadList();
      } catch (e) {}
    },

    async importData(event) {
      const file = event.target.files[0];
      if (!file) return;
      try {
        const res = await API.upload('/api/material/import', file);
        Toast.success('导入成功：' + (res && res.count ? res.count + ' 条' : '完成'));
        await this.loadList();
      } catch (e) { console.error('导入失败:', e); }
      event.target.value = '';
    },

    async exportData() {
      try {
        await API.download('/api/material/export', { format: 'excel', filename: 'materials.xlsx' });
        Toast.success('导出成功');
      } catch (e) {}
    },

    async loadSpringTable() {
      if (this.springTable.length > 0) return;
      try {
        const data = await API.get('/api/material/spring-table');
        this.springTable = this._asArray(data);
      } catch (e) { this.springTable = []; }
    },

    async loadBuiltin() {
      if (this.builtinList.length > 0) return;
      try {
        const data = await API.get('/api/material/builtin');
        this.builtinList = this._asArray(data);
      } catch (e) { this.builtinList = []; }
    },

    _asArray(resp) {
      if (Array.isArray(resp)) return resp;
      if (resp && Array.isArray(resp.items)) return resp.items;
      if (resp && Array.isArray(resp.data)) return resp.data;
      return [];
    },

    /* ============================================================
     * 智能化方法
     * ============================================================ */

    /** 应用场景模板(按工况自动联动:application + category) */
    applyScene(sc) {
      if (!sc) return;
      this.activeScene = sc.key;
      // 场景携带 application + category,自动联动筛选
      const params = sc.params || {};
      if (params.application) {
        this.activeApplication = params.application;
        this._fetchRecommend(params.application);
      }
      if (params.category !== undefined) {
        this.category = params.category;
        this.loadList();
      }
      this.$nextTick(() => {
        lucide.createIcons();
        Toast.success('已应用「' + sc.label + '」工况');
      });
    },

    /** 点击工况卡片 */
    pickApplication(value) {
      this.activeApplication = value;
      if (value) {
        this._fetchRecommend(value);
      } else {
        this.recommendShow = false;
      }
      this.$nextTick(() => lucide.createIcons());
    },

    /** 点击分类卡片 */
    pickCategory(value) {
      this.category = value;
      this.loadList();
      this.$nextTick(() => lucide.createIcons());
    },

    /** 调后端获取工况推荐材料 */
    async _fetchRecommend(application) {
      if (!application) {
        this.recommendShow = false;
        return;
      }
      try {
        const data = await API.get('/api/smart/recommend-material', { application });
        this.recommendList = data?.items || [];
        this.recommendHint = data?.hint || `为 ${application} 推荐以下材料`;
        this.recommendShow = this.recommendList.length > 0;
      } catch (e) {
        this.recommendList = [];
        this.recommendShow = false;
      }
      this.$nextTick(() => lucide.createIcons());
    },

    /** 点击推荐项,自动定位到该材料 */
    pickRecommend(r) {
      const m = this.list.find(x => x.name === r.name);
      if (m) {
        this.viewDetail(m);
        Toast.success('已选中推荐材料: ' + r.name);
      } else {
        // 不在当前列表中,提示用户
        Toast.info('材料 ' + r.name + ' 未在材料库中,请先创建');
      }
    },

    /* ===== 最近使用历史 ===== */

    _refreshRecent() {
      if (!window.SmartHistory) { this.recentList = []; return; }
      this.recentList = SmartHistory.recent('material', '', 5);
      this.$nextTick(() => lucide.createIcons());
    },

    formatHistoryTime(ts) {
      return window.SmartHistory ? SmartHistory.formatTime(ts) : '';
    },

    refillRecent(it) {
      if (!it || !it.params) return;
      const name = it.params.name || it.params.material;
      if (!name) return;
      const m = this.list.find(x => x.name === name);
      if (m) {
        this.viewDetail(m);
        Toast.success('已回填到最近材料: ' + name);
      } else {
        Toast.info('材料 ' + name + ' 已不在列表');
      }
    },

    clearHistory() {
      if (!confirm('确认清空最近使用历史？')) return;
      if (window.SmartHistory) SmartHistory.clear('material');
      this._refreshRecent();
      Toast.success('历史已清空');
    },

    /* ===== 智能解读 ===== */

    async loadInsight() {
      if (!this.selected || !this.selected.name) {
        this.insightList = [];
        this.insightHint = '';
        return;
      }
      try {
        const data = await API.get('/api/smart/material-insight', { name: this.selected.name });
        this.insightList = data?.insights || [];
        this.insightHint = data?.hint || '';
      } catch (e) {
        this.insightList = [];
        this.insightHint = '解读加载失败';
      }
      this.$nextTick(() => lucide.createIcons());
    },

    /** 问 AI:携带当前材料上下文跳转到 AI 聊天 */
    askAI() {
      if (!this.selected) return;
      if (window.SmartAIButton) {
        const params = {
          name: this.selected.name,
          category: this.selected.category,
          shear_strength: this.selected.shear_strength,
          tensile_strength: this.selected.tensile_strength,
          density: this.selected.density,
          elongation: this.selected.elongation
        };
        SmartAIButton.open('material', params, '', `请基于材料 ${this.selected.name} 的参数,给出选型建议和工艺注意事项`);
      }
    },

    /* ===== 多选对比 ===== */

    toggleCompare(m) {
      const name = m.name;
      if (!name) return;
      if (this.compareSet.has(name)) {
        this.compareSet.delete(name);
      } else {
        if (this.compareSet.size >= 5) {
          Toast.warning('最多对比 5 种材料');
          return;
        }
        this.compareSet.add(name);
      }
      // 触发 Alpine 响应式(Set 需重新赋值)
      this.compareSet = new Set(this.compareSet);
    },

    async openCompare() {
      if (this.compareSet.size < 2) {
        Toast.warning('请至少选择 2 种材料');
        return;
      }
      const names = Array.from(this.compareSet);
      try {
        const data = await API.post('/api/smart/compare-materials', { names, criteria: {} });
        this.compareResult = {
          items: data?.items || [],
          metrics: data?.metrics || [],
          ranking: data?.ranking || [],
          hint: data?.hint || ''
        };
        this.compareModal = true;
        this.$nextTick(() => lucide.createIcons());
      } catch (e) {
        Toast.error('对比失败: ' + (e?.message || e));
      }
    },

    clearCompare() {
      this.compareSet = new Set();
      this.compareResult = { items: [], metrics: [], ranking: [], hint: '' };
      this.compareModal = false;
    }
  };
}
window.materialPage = materialPage;
