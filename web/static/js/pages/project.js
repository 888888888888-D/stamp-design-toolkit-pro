/* project 页面 —— 调用全部 7 个 /api/project/* 端点
   智能化改造：场景模板栏 / 状态卡片 / 复杂度卡片 / 交付周期预测 / 客户联想 / AI 建议 / 历史记录 */

function projectPage() {
  return {
    projects: [],
    viewMode: 'kanban', // 设计文档页面11：看板视图（默认）/ 列表视图
    keyword: '',
    statusFilter: '',
    columns: [
      { status: 'planning', label: '规划中' },
      { status: 'in_progress', label: '进行中' },
      { status: 'testing', label: '测试中' },
      { status: 'completed', label: '已完成' },
      { status: 'on_hold', label: '暂停' }
    ],
    drawerOpen: false,
    selected: null,
    editing: false,
    timeline: [],
    _dragData: null,
    _searchTimer: null,

    // ===== 智能化字段 =====
    scenes: [],                 // 项目场景模板（4 种）
    statusOptions: [],          // 项目状态卡片（SMART_PROJECT_STATUS）
    complexityOptions: [],      // 复杂度卡片（SMART_QUOTE_COMPLEXITY）
    moldTypeOptions: [          // 模具类型卡片（本地定义）
      { value: 'progressive', label: '级进模',   icon: 'layers',              desc: '多工位连续冲压' },
      { value: 'compound',    label: '复合模',   icon: 'square-stack',        desc: '多工序复合一次成形' },
      { value: 'single',      label: '单工序模', icon: 'square',              desc: '单一工序简易模' },
      { value: 'drawing',     label: '拉伸模',   icon: 'arrow-down-to-line',  desc: '拉深成形模' }
    ],
    recentCustomers: [],        // 最近用过的客户名（来自 SmartHistory）
    activeScene: '',            // 当前选中的场景 key
    deadlinePrediction: null,   // 交付周期预测结果
    predicting: false,          // 预测中加载态

    async init() {
      // 一次性从全局 SMART_* 读取静态选项，避免 getter 每次返回新数组
      this.statusOptions = window.SMART_PROJECT_STATUS || [];
      this.complexityOptions = window.SMART_QUOTE_COMPLEXITY || [];
      await this.loadProjects();
    },

    destroy() {
      if (this._searchTimer) {
        clearTimeout(this._searchTimer);
        this._searchTimer = null;
      }
    },

    async loadProjects() {
      try {
        const data = await API.get('/api/project', { limit: 200 });
        this.projects = this._asArray(data);
      } catch (e) { this.projects = []; }
    },

    getColProjects(status) {
      // 兼容旧数据 'paused' 与新 'on_hold' 同列
      return this.filteredProjects.filter(p => {
        const s = p.status || 'planning';
        if (status === 'on_hold') return s === 'on_hold' || s === 'paused';
        return s === status;
      });
    },

    /** 应用搜索和状态筛选后的项目列表 */
    get filteredProjects() {
      let list = this.projects;
      if (this.statusFilter) {
        list = list.filter(p => {
          const s = p.status || 'planning';
          if (this.statusFilter === 'on_hold') return s === 'on_hold' || s === 'paused';
          return s === this.statusFilter;
        });
      }
      if (this.keyword) {
        const kw = this.keyword.toLowerCase();
        list = list.filter(p =>
          (p.name || p.title || '').toLowerCase().includes(kw) ||
          (p.customer || p.client || '').toLowerCase().includes(kw)
        );
      }
      return list;
    },

    /** 搜索（防抖） */
    search() {
      if (this._searchTimer) clearTimeout(this._searchTimer);
      this._searchTimer = setTimeout(() => {
        // filteredProjects 是 getter，自动响应 keyword 变化
      }, 200);
    },

    /* ============ 顶部概览卡 getter（设计文档页面11） ============ */
    /** 进行中项目数 */
    get inProgressCount() {
      return this.projects.filter(p => (p.status || 'planning') === 'in_progress').length;
    },
    /** 本月新增项目数 */
    get newThisMonth() {
      const now = new Date();
      const ym = now.getFullYear() + '-' + (now.getMonth() + 1);
      return this.projects.filter(p => {
        const t = p.created_at || p.start_date;
        if (!t) return false;
        const d = new Date(t);
        return d.getFullYear() + '-' + (d.getMonth() + 1) === ym;
      }).length;
    },
    /** 即将交付项目数（未来 7 天内 end_date 且未完成） */
    get upcomingDeadline() {
      const now = new Date();
      const in7Days = new Date(now.getTime() + 7 * 86400000);
      return this.projects.filter(p => {
        if ((p.status || 'planning') === 'completed') return false;
        const ed = p.end_date;
        if (!ed) return false;
        const d = new Date(ed);
        return d >= now && d <= in7Days;
      }).length;
    },
    /** 延期项目数（end_date 早于今天且未完成） */
    get delayedCount() {
      const now = new Date();
      now.setHours(0, 0, 0, 0);
      return this.projects.filter(p => {
        if ((p.status || 'planning') === 'completed') return false;
        const ed = p.end_date;
        if (!ed) return false;
        return new Date(ed) < now;
      }).length;
    },
    /** 项目进度（基于状态粗略计算 0-100） */
    projectProgress(p) {
      const map = { planning: 10, in_progress: 50, testing: 75, completed: 100, on_hold: 30, paused: 30 };
      const base = map[p.status || 'planning'] || 0;
      // 如果有 progress 字段则使用，否则用状态基线
      if (p.progress !== undefined && p.progress !== null) {
        return Math.max(0, Math.min(100, parseInt(p.progress) || base));
      }
      return base;
    },
    /** 项目进度条颜色 */
    progressColor(p) {
      const v = this.projectProgress(p);
      if (v >= 100) return 'success';
      if (v >= 50) return 'brand';
      if (v >= 30) return 'warning';
      return 'info';
    },
    /** 距离截止天数 */
    daysToDeadline(p) {
      if (!p.end_date) return null;
      const now = new Date();
      now.setHours(0, 0, 0, 0);
      const ed = new Date(p.end_date);
      ed.setHours(0, 0, 0, 0);
      return Math.round((ed - now) / 86400000);
    },
    /** 项目标签样式 */
    projectTagClass(s) {
      const map = { planning: 'tag-info', in_progress: 'tag-warning',
        testing: 'tag-brand', completed: 'tag-success',
        on_hold: 'tag-danger', paused: 'tag-danger' };
      return map[s] || 'tag-info';
    },

    /* ============ 智能化：场景模板 / 卡片选择 ============ */

    openCreate() {
      // 初始化项目对象，包含智能化字段
      this.selected = {
        name: '', customer: '', description: '', status: 'planning',
        start_date: '', end_date: '',
        product_type: '', estimated_duration: '', complexity: '', team_size: '', mold_type: ''
      };
      this.editing = true;
      this.timeline = [];
      this.activeScene = '';
      this.deadlinePrediction = null;
      // 加载场景模板与最近客户
      this.scenes = (window.SMART_SCENES && window.SMART_SCENES.project) || [];
      this.loadRecentCustomers();
      this.drawerOpen = true;
      this.$nextTick(() => lucide.createIcons());
    },

    /** 加载最近用过的客户名（来自 SmartHistory，用于输入联想） */
    loadRecentCustomers() {
      const records = window.SmartHistory ? window.SmartHistory.recent('project', '', 5) : [];
      const seen = new Set();
      const list = [];
      records.forEach(r => {
        const name = r.params && r.params.customer;
        if (name && !seen.has(name)) {
          seen.add(name);
          list.push({ name, ts: r.ts });
        }
      });
      this.recentCustomers = list;
    },

    /** 应用场景模板：用 SceneBarHelper.apply 合并参数，并补充模具类型 */
    applyScene(sc) {
      if (!sc) return;
      // 使用共享场景栏助手合并参数（内部会记录到 SmartHistory）
      const merged = window.SceneBarHelper
        ? window.SceneBarHelper.apply('project', sc, this.selected, '')
        : Object.assign({}, this.selected, sc.params || {});
      // 场景模板未含模具类型，按场景 key 补充典型模具类型
      const moldMap = {
        auto_terminal: 'progressive',
        connector: 'progressive',
        appliance: 'compound',
        precision_part: 'progressive'
      };
      if (moldMap[sc.key]) merged.mold_type = moldMap[sc.key];
      this.selected = merged;
      this.activeScene = sc.key;
      this.deadlinePrediction = null;
      this.$nextTick(() => {
        lucide.createIcons();
        Toast.success('已应用「' + sc.label + '」场景参数');
      });
    },

    /** 选中状态卡片 */
    pickStatus(v) { if (this.editing) this.selected.status = v; },
    /** 选中复杂度卡片 */
    pickComplexity(v) { if (this.editing) this.selected.complexity = v; },
    /** 选中模具类型卡片 */
    pickMoldType(v) { if (this.editing) this.selected.mold_type = v; },
    /** 点击最近客户芯片，填入客户名 */
    pickRecentCustomer(name) { if (this.editing) this.selected.customer = name; },

    /* ============ 交付周期预测 ============ */

    /** 调用智能 API 预测各阶段时间表 */
    async predictDeadline() {
      if (!this.selected.complexity) { Toast.warning('请先选择复杂度'); return; }
      if (!this.selected.mold_type) { Toast.warning('请先选择模具类型'); return; }
      this.predicting = true;
      this.deadlinePrediction = null;
      try {
        const res = await API.get('/api/smart/predict-deadline', {
          complexity: this.selected.complexity,
          mold_type: this.selected.mold_type
        });
        this.deadlinePrediction = res;
        Toast.success('交付周期预测完成');
        this.$nextTick(() => lucide.createIcons());
      } catch (e) {
        console.error('交付周期预测失败:', e);
      } finally {
        this.predicting = false;
      }
    },

    /** 归一化预测结果为阶段数组（需求评审/结构设计/采购加工/装配调试/试模验证） */
    get deadlinePhases() {
      if (!this.deadlinePrediction) return [];
      const raw = this.deadlinePrediction;
      const norm = (p) => ({
        label: p.phase || p.label || p.name || p.stage || '',
        days: (p.days !== undefined && p.days !== null) ? p.days
              : (p.duration !== undefined ? p.duration : ''),
        start: p.start || p.start_date || '',
        end: p.end || p.end_date || ''
      });
      if (Array.isArray(raw)) return raw.map(norm);
      if (raw.phases && Array.isArray(raw.phases)) return raw.phases.map(norm);
      if (raw.stages && Array.isArray(raw.stages)) return raw.stages.map(norm);
      if (raw && typeof raw === 'object') {
        const skip = ['total_days', 'total', 'estimated_deadline', 'deadline', 'summary', 'recommendation'];
        return Object.entries(raw)
          .filter(([k]) => !skip.includes(k))
          .map(([k, v]) => {
            if (typeof v === 'object' && v !== null) return norm(Object.assign({ phase: k }, v));
            return { label: k, days: v, start: '', end: '' };
          });
      }
      return [];
    },

    /** 预测总天数 */
    get deadlineTotalDays() {
      if (!this.deadlinePrediction) return '';
      const raw = this.deadlinePrediction;
      if (raw.total_days !== undefined) return raw.total_days;
      if (raw.total !== undefined) return raw.total;
      const sum = this.deadlinePhases.reduce((s, p) => s + (parseFloat(p.days) || 0), 0);
      return sum || '';
    },

    /* ============ AI 项目建议 ============ */

    /** 打开 AI 聊天，携带当前项目参数 */
    openAISuggestion() {
      if (!window.SmartAIButton) return;
      const params = Object.assign({}, this.selected);
      window.SmartAIButton.open('project', params, '', '请基于以下项目参数给出建议');
    },

    /* ============ 详情 / 编辑 / 保存 ============ */

    async viewDetail(p) {
      try {
        const [detail, track] = await Promise.all([
          API.get('/api/project/' + p.id),
          API.get('/api/project/' + p.id + '/track').catch(() => null)
        ]);
        this.selected = detail || p;
        this.timeline = this._asArray(track);
      } catch (e) {
        this.selected = p;
        this.timeline = [];
      }
      this.editing = false;
      this.activeScene = '';
      this.deadlinePrediction = null;
      this.drawerOpen = true;
      this.$nextTick(() => lucide.createIcons());
    },

    editItem(p) {
      this.selected = Object.assign({}, p);
      this.editing = true;
      this.timeline = [];
      this.activeScene = '';
      this.deadlinePrediction = null;
      // 编辑时也加载场景模板与最近客户
      this.scenes = (window.SMART_SCENES && window.SMART_SCENES.project) || [];
      this.loadRecentCustomers();
      this.drawerOpen = true;
      this.$nextTick(() => lucide.createIcons());
    },

    async save() {
      if (!this.selected.name) { Toast.warning('请填写项目名称'); return; }
      try {
        if (this.selected.id) {
          await API.put('/api/project/' + this.selected.id, this.selected);
          Toast.success('已更新');
        } else {
          const res = await API.post('/api/project', this.selected);
          if (res && res.id) this.selected.id = res.id;
          Toast.success('已创建');
        }
        // 记录到智能历史，便于下次联想客户名
        if (window.SmartHistory) {
          window.SmartHistory.record('project', this.selected, '', { source: 'manual' });
        }
        this.editing = false;
        await this.loadProjects();
      } catch (e) { console.error('保存失败:', e); }
    },

    async deleteItem(p) {
      if (!confirm('确认删除项目 "' + (p.name || p.id) + '"？')) return;
      try {
        await API.del('/api/project/' + p.id);
        Toast.success('已删除');
        await this.loadProjects();
      } catch (e) {}
    },

    dragStart(event, p) {
      this._dragData = p;
      event.dataTransfer.effectAllowed = 'move';
    },

    async dropTo(event, newStatus) {
      event.preventDefault();
      const p = this._dragData;
      this._dragData = null;
      if (!p || p.status === newStatus) return;
      try {
        await API.post('/api/project/' + p.id + '/status', { status: newStatus });
        p.status = newStatus;
        Toast.success('状态已更新为：' + this.statusLabel(newStatus));
      } catch (e) {}
    },

    statusLabel(s) {
      const map = { planning: '规划中', in_progress: '进行中', testing: '测试中',
        completed: '已完成', on_hold: '已暂停', paused: '已暂停' };
      return map[s] || s || '未知';
    },
    formatTime(t) { return t ? App.formatRelativeTime(t) : ''; },

    _asArray(resp) {
      if (Array.isArray(resp)) return resp;
      if (resp && Array.isArray(resp.items)) return resp.items;
      if (resp && Array.isArray(resp.data)) return resp.data;
      if (resp && Array.isArray(resp.history)) return resp.history;
      return [];
    }
  };
}
window.projectPage = projectPage;
