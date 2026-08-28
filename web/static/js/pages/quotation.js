/* quotation 页面 —— 调用全部 14 个 /api/quotation/* 端点 + 智能化增强 */

function quotationPage() {
  return {
    list: [],
    keyword: '',
    statusFilter: '',
    drawerOpen: false,
    selected: null,
    editing: false,
    templates: [],
    calcLoading: false,
    _searchTimer: null,

    // ===== 智能化扩展字段 =====
    scenes: [],            // 报价场景模板（4 种：汽车端子/连接器/家电支架/精密件）
    complexityOptions: [], // 复杂度卡片（3 种：简单件/中等件/复杂件）
    activeScene: '',       // 当前选中的场景 key
    similarQuotes: [],     // 相似历史报价（Drawer 顶部卡片条）
    costDetail: null,      // 自动测算成本明细
    costLoading: false,    // 成本测算加载中
    // 材料卡片选择 + 料厚快选
    materialKeyword: '',   // 材料搜索关键词
    filteredMaterials: [], // 过滤后的材料列表
    materialLinked: false, // 材料联动回填强度状态
    thicknessChips: [],    // 料厚快选芯片

    async init() {
      // 一次性读取全局 SMART_* 静态数据，避免 getter 每次返回新数组导致 x-for anchor 丢失
      this.scenes = (window.SMART_SCENES && window.SMART_SCENES.quotation) || [];
      this.complexityOptions = window.SMART_QUOTE_COMPLEXITY || [];
      this.thicknessChips = window.SMART_THICKNESS || [];
      // 预热材料库缓存(供卡片选择联动回填)
      try { if (window.SmartPresets) await SmartPresets.loadMaterials(); } catch (e) {}
      this.onMaterialKeywordChange();
      await Promise.all([this.loadList(), this.loadTemplates()]);
    },

    destroy() {
      if (this._searchTimer) {
        clearTimeout(this._searchTimer);
        this._searchTimer = null;
      }
    },

    async loadList() {
      try {
        const data = await API.get('/api/quotation', { limit: 100, status: this.statusFilter });
        this.list = this._asArray(data);
      } catch (e) { this.list = []; }
    },

    async loadTemplates() {
      try {
        const data = await API.get('/api/quotation/templates');
        this.templates = this._asArray(data);
      } catch (e) { this.templates = []; }
    },

    search() {
      if (this._searchTimer) clearTimeout(this._searchTimer);
      this._searchTimer = setTimeout(async () => {
        await this.loadList();
        if (this.keyword) {
          const q = this.keyword.toLowerCase();
          this.list = this.list.filter(item =>
            JSON.stringify(item).toLowerCase().includes(q)
          );
        }
      }, 300);
    },

    openCreate() {
      this.selected = {
        customer: '', product: '', quantity: 1, material: '', thickness: '',
        weight: '', material_cost: '', total_price: '', status: 'draft',
        template_id: '', complexity: 'medium', product_type: ''
      };
      this.editing = true;
      this.drawerOpen = true;
      this.activeScene = '';
      this.costDetail = null;
      this.similarQuotes = [];
      this.$nextTick(() => lucide.createIcons());
      // 新建时无客户/产品，加载相似历史（为空，留待填写后可手动刷新）
      this.loadSimilar(this.selected.customer, this.selected.product);
    },

    async viewDetail(q) {
      try {
        const detail = await API.get('/api/quotation/' + q.id);
        this.selected = { complexity: 'medium', ...(detail || q) };
      } catch (e) { this.selected = { complexity: 'medium', ...q }; }
      this.editing = false;
      this.drawerOpen = true;
      this.activeScene = '';
      this.costDetail = null;
      this.similarQuotes = [];
      this.$nextTick(() => lucide.createIcons());
    },

    editItem(q) {
      this.selected = { complexity: 'medium', ...q };
      this.editing = true;
      this.drawerOpen = true;
      this.activeScene = '';
      this.costDetail = null;
      this.similarQuotes = [];
      this.$nextTick(() => lucide.createIcons());
      // 编辑时加载相似历史报价
      this.loadSimilar(this.selected.customer, this.selected.product);
    },

    /** 加载相似历史报价：调用 /api/smart/similar-quotations */
    async loadSimilar(customer, product) {
      if (!customer && !product) { this.similarQuotes = []; return; }
      try {
        const data = await API.get('/api/smart/similar-quotations', {
          customer: customer || '', product: product || '', limit: 3
        });
        this.similarQuotes = this._asArray(data);
      } catch (e) { this.similarQuotes = []; }
    },

    /** 一键复制历史报价参数到当前表单 */
    applySimilarQuote(sq) {
      if (!sq) return;
      const fields = ['customer', 'product', 'material', 'thickness', 'weight',
                      'quantity', 'material_cost', 'total_price', 'complexity', 'product_type'];
      fields.forEach(f => {
        if (sq[f] !== undefined && sq[f] !== null && sq[f] !== '') {
          this.selected[f] = sq[f];
        }
      });
      this.$nextTick(() => {
        lucide.createIcons();
        Toast.success('已复制历史报价参数');
      });
    },

    /** 应用场景模板：一键填入材料+料厚+重量+数量+复杂度 */
    applyScene(scene) {
      if (!scene) return;
      this.selected = window.SceneBarHelper.apply('quotation', scene, this.selected, '');
      this.activeScene = scene.key;
      this.costDetail = null;
      this.$nextTick(() => {
        lucide.createIcons();
        Toast.success('已应用「' + scene.label + '」场景参数');
      });
    },

    /** 选择复杂度卡片 */
    pickComplexity(value) {
      this.selected.complexity = value;
    },

    /** 材料关键词变化时刷新过滤列表 */
    onMaterialKeywordChange() {
      if (!window.SmartPresets || !SmartPresets._materialsCache) {
        this.filteredMaterials = [];
        return;
      }
      const kw = (this.materialKeyword || '').toLowerCase().trim();
      const all = SmartPresets._materialsCache || [];
      if (!kw) {
        // 默认展示前 12 个常用材料
        this.filteredMaterials = all.slice(0, 12);
      } else {
        this.filteredMaterials = all.filter(m => {
          const name = (m.name || m.code || '').toLowerCase();
          const cat = (m.category || '').toLowerCase();
          return name.includes(kw) || cat.includes(kw);
        }).slice(0, 20);
      }
    },

    /** 选中材料卡片:回填到表单并联动强度 */
    pickMaterial(m) {
      if (!m || !this.selected) return;
      const name = m.name || m.code;
      this.selected.material = name;
      this.materialKeyword = name;
      // 联动回填强度字段(若报价单有 shear_strength/tensile_strength 字段)
      this.materialLinked = false;
      if (window.SmartPresets) {
        const fill = SmartPresets.getMaterialFill(name);
        if (fill && Object.keys(fill).length > 0) {
          Object.entries(fill).forEach(([k, v]) => { this.selected[k] = v; });
          this.materialLinked = true;
        }
      }
      this.$nextTick(() => lucide.createIcons());
    },

    /** 料厚快选 */
    pickThickness(v) {
      if (!this.selected) return;
      this.selected.thickness = v;
    },

    /** 自动测算成本：调用 /api/smart/auto-cost 显示材料费/加工费/模具摊销/管理利润/单价/总价 */
    async autoCost() {
      if (!this.selected.material) {
        Toast.warning('请先填写材料'); return;
      }
      this.costLoading = true;
      try {
        const res = await API.post('/api/smart/auto-cost', {
          material: this.selected.material,
          thickness: this.selected.thickness,
          weight: this.selected.weight,
          quantity: this.selected.quantity,
          complexity: this.selected.complexity
        });
        this.costDetail = res || null;
        // 回填材料费与总价到表单
        if (res) {
          if (res.breakdown && res.breakdown.material_cost != null) {
            this.selected.material_cost = res.breakdown.material_cost;
          }
          if (res.total_cost != null) this.selected.total_price = res.total_cost;
        }
        Toast.success('成本测算完成');
      } catch (e) {
        console.error('成本测算失败:', e);
      } finally { this.costLoading = false; }
    },

    /** 打开 AI 估价建议：携带当前报价参数进入 AI 聊天 */
    openAISuggest() {
      if (!this.selected) return;
      const params = {
        customer: this.selected.customer, product: this.selected.product,
        material: this.selected.material, thickness: this.selected.thickness,
        weight: this.selected.weight, quantity: this.selected.quantity,
        complexity: this.selected.complexity
      };
      window.SmartAIButton.open('quotation', params, '', '请基于以下报价参数给出价格建议');
    },

    async save() {
      if (!this.selected.customer || !this.selected.product) {
        Toast.warning('请填写客户和产品'); return;
      }
      try {
        if (this.selected.id) {
          await API.put('/api/quotation/' + this.selected.id, this.selected);
          Toast.success('已更新');
        } else {
          const res = await API.post('/api/quotation', this.selected);
          if (res && res.id) this.selected.id = res.id;
          Toast.success('已创建');
        }
        // 记录到 SmartHistory（source: manual）
        if (window.SmartHistory) {
          window.SmartHistory.record('quotation', this.selected, '', { source: 'manual' });
        }
        this.editing = false;
        await this.loadList();
      } catch (e) { console.error('保存失败:', e); }
    },

    async deleteItem(q) {
      if (!confirm('确认删除报价单 "' + (q.code || q.id) + '"？')) return;
      try {
        await API.del('/api/quotation/' + q.id);
        Toast.success('已删除');
        await this.loadList();
      } catch (e) {}
    },

    async calcWeight() {
      this.calcLoading = true;
      try {
        const res = await API.post('/api/quotation/weight', { params: this.selected });
        this.selected.weight = (res && res.weight) || res;
        Toast.success('重量计算完成');
      } catch (e) {}
      finally { this.calcLoading = false; }
    },

    async calcMaterialCost() {
      this.calcLoading = true;
      try {
        const res = await API.post('/api/quotation/material-cost', { params: this.selected });
        this.selected.material_cost = (res && res.cost) || res;
        Toast.success('材料费计算完成');
      } catch (e) {}
      finally { this.calcLoading = false; }
    },

    async calcPrice() {
      this.calcLoading = true;
      try {
        const res = await API.post('/api/quotation/calculate', { params: this.selected });
        if (res) {
          if (res.total_price) this.selected.total_price = res.total_price;
          else this.selected.total_price = res;
        }
        Toast.success('报价计算完成');
      } catch (e) {}
      finally { this.calcLoading = false; }
    },

    async submitReview() {
      try {
        await API.post('/api/quotation/' + this.selected.id + '/submit');
        this.selected.status = 'pending';
        Toast.success('已提交审核');
        await this.loadList();
      } catch (e) {}
    },

    async approve() {
      try {
        await API.post('/api/quotation/' + this.selected.id + '/approve');
        this.selected.status = 'approved';
        Toast.success('审核通过');
        await this.loadList();
      } catch (e) {}
    },

    async reject() {
      const reason = prompt('驳回原因:', '');
      try {
        await API.post('/api/quotation/' + this.selected.id + '/reject', { reason: reason || '' });
        this.selected.status = 'rejected';
        Toast.success('已驳回');
        await this.loadList();
      } catch (e) {}
    },

    async saveAsTemplate() {
      const name = prompt('模板名称:', '');
      if (!name) return;
      try {
        await API.post('/api/quotation/templates', { name, ...this.selected });
        Toast.success('模板已保存');
        await this.loadTemplates();
      } catch (e) {}
    },

    statusLabel(s) {
      const map = { draft: '草稿', pending: '待审核', reviewing: '审核中',
        approved: '已通过', rejected: '已驳回', editing: '编辑中' };
      return map[s] || s || '未知';
    },
    statusTag(s) {
      const map = { draft: 'tag-info', pending: 'tag-warning', reviewing: 'tag-warning',
        approved: 'tag-success', rejected: 'tag-danger', editing: 'tag-info' };
      return map[s] || 'tag-info';
    },
    formatMoney(v) {
      if (v === null || v === undefined || v === '') return '-';
      const n = parseFloat(v);
      return isNaN(n) ? '-' : '¥' + n.toFixed(2);
    },
    formatTime(t) { return t ? App.formatRelativeTime(t) : ''; },

    _asArray(resp) {
      if (Array.isArray(resp)) return resp;
      if (resp && Array.isArray(resp.items)) return resp.items;
      if (resp && Array.isArray(resp.data)) return resp.data;
      return [];
    }
  };
}
window.quotationPage = quotationPage;
