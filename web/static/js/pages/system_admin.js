/* system_admin 页面 —— 智能化改造版
 * 原有 API:
 *   GET/PUT /api/system/params
 *   GET/DELETE /api/system/logs
 *   POST /api/system/auth/login, /auth/logout
 *   GET /api/system/auth/permission
 *   POST /api/system/review/submit, /review/<rid>/approve, /review/<rid>/reject
 * 新增能力:
 *   - 角色模板卡片栏(SMART_ROLE_TEMPLATES)
 *   - 权限配置向导 4 步流程(SMART_PERMISSION_WIZARD)
 *   - 最近配置用户历史(SmartHistory)
 *   - AI 浮动按钮(问 AI 权限建议)
 */

function systemAdminPage() {
  return {
    tab: 'params',
    params: {},
    logs: [],
    logLevel: '',
    loginForm: { username: '', password: '' },
    loggedIn: false,
    permResult: '',
    reviewForm: { item_type: '', item_id: '', review_id: '' },
    _authHandler: null,

    /* ===== 智能化扩展字段 ===== */
    roleTemplates: [],          // 角色模板卡片(来自 SMART_ROLE_TEMPLATES)
    wizardSteps: [],            // 权限向导步骤(来自 SMART_PERMISSION_WIZARD)
    selectedRole: '',           // 当前选中角色
    wizardStep: 1,              // 当前向导步骤(1-4)
    wizardNote: '',             // 向导备注
    modulePermissions: [],      // 模块权限列表(步骤 2)
    dataScope: 'all',           // 数据范围(步骤 3)
    dataScopes: [
      { value: 'all',  label: '全部数据', icon: 'globe' },
      { value: 'dept', label: '本部门',   icon: 'users' },
      { value: 'self', label: '仅本人',   icon: 'user' }
    ],
    recentList: [],             // 最近配置用户历史

    async init() {
      // 加载全局静态数据
      this.roleTemplates = window.SMART_ROLE_TEMPLATES || [];
      this.wizardSteps = window.SMART_PERMISSION_WIZARD || [];
      // 初始化模块权限默认值
      this._initModules();
      // 检查已有 token（页面刷新后保持登录态）
      this.loggedIn = !!API.getToken();
      // 监听全局 401 事件：其他页面触发 401 时同步登出
      this._authHandler = () => { this.loggedIn = false; };
      window.addEventListener('auth:unauthorized', this._authHandler);
      await Promise.all([this.loadParams(), this.loadLogs()]);
      this._refreshRecent();
      this.$nextTick(() => lucide.createIcons());
    },

    destroy() {
      if (this._authHandler) {
        window.removeEventListener('auth:unauthorized', this._authHandler);
        this._authHandler = null;
      }
    },

    switchTab(t) {
      this.tab = t;
      this.$nextTick(() => lucide.createIcons());
    },

    async loadParams() {
      try {
        const data = await API.get('/api/system/params');
        this.params = (data && typeof data === 'object') ? data : {};
      } catch (e) { this.params = {}; }
    },

    async saveParams() {
      try {
        await API.put('/api/system/params', this.params);
        Toast.success('参数已保存');
      } catch (e) {}
    },

    async loadLogs() {
      try {
        const data = await API.get('/api/system/logs', { limit: 100, level: this.logLevel });
        this.logs = this._asArray(data);
      } catch (e) { this.logs = []; }
    },

    async clearLogs() {
      if (!confirm('确认清理全部日志？')) return;
      try {
        await API.del('/api/system/logs');
        Toast.success('日志已清理');
        this.logs = [];
      } catch (e) {}
    },

    async login() {
      if (!this.loginForm.username || !this.loginForm.password) {
        Toast.warning('请输入用户名和密码'); return;
      }
      try {
        const data = await API.post('/api/system/auth/login', this.loginForm);
        // Sprint 1：保存 token 用于后续请求的 Authorization header
        if (data && data.token) {
          API.setToken(data.token);
        }
        this.loggedIn = true;
        Toast.success('登录成功');
      } catch (e) {}
    },

    async logout() {
      try {
        await API.post('/api/system/auth/logout');
        API.clearToken();
        this.loggedIn = false;
        Toast.success('已登出');
      } catch (e) {
        // 即使服务端登出失败，也清除本地 token
        API.clearToken();
        this.loggedIn = false;
      }
    },

    async checkPerm() {
      try {
        const res = await API.get('/api/system/auth/permission', { perm: 'admin' });
        this.permResult = (res && res.granted) ? '有权限' : '无权限';
      } catch (e) { this.permResult = '检查失败'; }
    },

    async submitReview() {
      if (!this.reviewForm.item_type || !this.reviewForm.item_id) {
        Toast.warning('请填写类型和 ID'); return;
      }
      try {
        await API.post('/api/system/review/submit', {
          item_type: this.reviewForm.item_type,
          item_id: parseInt(this.reviewForm.item_id),
          comment: ''
        });
        Toast.success('已提交审核');
      } catch (e) {}
    },

    async approveReview() {
      if (!this.reviewForm.review_id) { Toast.warning('请填写审核 ID'); return; }
      try {
        await API.post('/api/system/review/' + this.reviewForm.review_id + '/approve', { comment: '' });
        Toast.success('审核通过');
      } catch (e) {}
    },

    async rejectReview() {
      if (!this.reviewForm.review_id) { Toast.warning('请填写审核 ID'); return; }
      const reason = prompt('驳回原因:', '');
      try {
        await API.post('/api/system/review/' + this.reviewForm.review_id + '/reject', { reason: reason || '' });
        Toast.success('已驳回');
      } catch (e) {}
    },

    paramLabel(key) {
      const map = { user_data_dir: '数据目录', language: '界面语言',
        log_level: '日志级别', auto_backup: '自动备份', theme: '主题',
        ai_config: 'AI 配置', default_drive: '默认驱动' };
      const k = String(key);
      return map[k] || k.replace(/_/g, ' ');
    },
    logTag(level) {
      const map = { INFO: 'tag-info', WARNING: 'tag-warning', ERROR: 'tag-danger', DEBUG: 'tag-info' };
      return map[level] || 'tag-info';
    },
    formatTime(t) { return t ? App.formatRelativeTime(t) : ''; },

    _asArray(resp) {
      if (Array.isArray(resp)) return resp;
      if (resp && Array.isArray(resp.items)) return resp.items;
      if (resp && Array.isArray(resp.data)) return resp.data;
      return [];
    },

    /* ============================================================
     * 智能化方法
     * ============================================================ */

    /** 初始化模块权限列表(默认全部不启用,选中角色后联动) */
    _initModules() {
      const defaults = [
        { key: 'engineering',    label: '工程计算',   icon: 'calculator', enabled: false },
        { key: 'progressive_die',label: '级进模排样', icon: 'layers',     enabled: false },
        { key: 'terminal_design',label: '端子设计',   icon: 'cpu',        enabled: false },
        { key: 'material',       label: '材料管理',   icon: 'package',    enabled: false },
        { key: 'drawing',        label: '图纸管理',   icon: 'file-text',  enabled: false },
        { key: 'quotation',      label: '报价管理',   icon: 'receipt',    enabled: false },
        { key: 'project',        label: '项目管理',   icon: 'folder',     enabled: false },
        { key: 'ai_chat',        label: 'AI 助手',    icon: 'sparkles',   enabled: false },
        { key: 'export_center',  label: '导出中心',   icon: 'download',   enabled: false },
        { key: 'backup',         label: '备份管理',   icon: 'database',   enabled: false }
      ];
      this.modulePermissions = defaults.map(m => ({ ...m }));
    },

    /** 角色模板卡片点击选中,自动联动模块权限 */
    pickRole(r) {
      if (!r) return;
      this.selectedRole = r.value;
      // 根据角色预设模块权限
      const roleModules = {
        admin:       this.modulePermissions.map(m => m.key),
        designer:    ['engineering', 'progressive_die', 'terminal_design', 'material', 'drawing', 'ai_chat', 'export_center'],
        project_mgr: ['quotation', 'project', 'material', 'export_center', 'ai_chat'],
        viewer:      ['engineering', 'progressive_die', 'material', 'drawing', 'quotation', 'project']
      };
      const allowed = roleModules[r.value] || [];
      this.modulePermissions.forEach(m => { m.enabled = allowed.includes(m.key); });
      // 数据范围默认值
      if (r.value === 'admin') this.dataScope = 'all';
      else if (r.value === 'viewer') this.dataScope = 'all';
      else this.dataScope = 'dept';
      this.$nextTick(() => lucide.createIcons());
      Toast.info('已选择角色: ' + r.label);
    },

    /** 当前选中角色的描述文本 */
    get roleDescText() {
      const r = this.roleTemplates.find(x => x.value === this.selectedRole);
      return r ? (r.label + ' · ' + r.desc) : '';
    },

    /** 已启用模块的文本摘要 */
    get enabledModulesText() {
      const list = this.modulePermissions.filter(m => m.enabled).map(m => m.label);
      return list.length > 0 ? list.join('、') : '（未启用任何模块）';
    },

    /** 角色标签文本 */
    roleLabel(value) {
      const r = this.roleTemplates.find(x => x.value === value);
      return r ? r.label : (value || '-');
    },

    /** 数据范围标签文本 */
    scopeLabel(value) {
      const s = this.dataScopes.find(x => x.value === value);
      return s ? s.label : (value || '-');
    },

    /** 向导:上一步 */
    wizardPrev() {
      if (this.wizardStep > 1) this.wizardStep--;
      this.$nextTick(() => lucide.createIcons());
    },

    /** 向导:下一步(带校验) */
    wizardNext() {
      if (this.wizardStep === 1 && !this.selectedRole) {
        Toast.warning('请先选择角色模板');
        return;
      }
      if (this.wizardStep === 2 && this.modulePermissions.every(m => !m.enabled)) {
        Toast.warning('请至少启用一个模块');
        return;
      }
      if (this.wizardStep < 4) this.wizardStep++;
      this.$nextTick(() => lucide.createIcons());
    },

    /** 向导:应用权限配置(记录到 SmartHistory) */
    wizardApply() {
      if (!this.selectedRole) { Toast.warning('请先选择角色'); return; }
      const params = {
        username: this.loginForm.username || '',
        role: this.selectedRole,
        modules: this.modulePermissions.filter(m => m.enabled).map(m => m.key).join(','),
        data_scope: this.dataScope,
        note: this.wizardNote
      };
      // 记录到 SmartHistory(本地缓存,用于"最近配置用户")
      if (window.SmartHistory) {
        SmartHistory.record('system_admin', params, '', { source: 'wizard' });
      }
      this._refreshRecent();
      Toast.success('权限配置已应用并记录', '角色: ' + this.roleLabel(this.selectedRole));
      // 重置向导(可选):回到第 1 步
      this.wizardStep = 1;
      this.wizardNote = '';
      this.$nextTick(() => lucide.createIcons());
    },

    /* ===== 最近配置用户历史 ===== */

    _refreshRecent() {
      if (!window.SmartHistory) { this.recentList = []; return; }
      this.recentList = SmartHistory.recent('system_admin', '', 5);
      this.$nextTick(() => lucide.createIcons());
    },

    formatHistoryTime(ts) {
      return window.SmartHistory ? SmartHistory.formatTime(ts) : '';
    },

    /** 点击历史芯片,回填到向导 */
    refillRecent(it) {
      if (!it || !it.params) return;
      const p = it.params;
      const role = p.role || '';
      if (role) {
        const tpl = this.roleTemplates.find(r => r.value === role);
        if (tpl) this.pickRole(tpl);
      }
      // 回填模块
      if (p.modules) {
        const keys = p.modules.split(',').filter(Boolean);
        this.modulePermissions.forEach(m => { m.enabled = keys.includes(m.key); });
      }
      if (p.data_scope) this.dataScope = p.data_scope;
      if (p.note) this.wizardNote = p.note;
      this.wizardStep = 4; // 跳到确认页
      this.$nextTick(() => lucide.createIcons());
      Toast.success('已回填历史配置');
    },

    clearHistory() {
      if (!confirm('确认清空最近配置用户历史？')) return;
      if (window.SmartHistory) SmartHistory.clear('system_admin');
      this._refreshRecent();
      Toast.success('历史已清空');
    },

    /** 问 AI 权限建议:携带当前向导上下文跳转 AI 聊天 */
    askAI() {
      if (window.SmartAIButton) {
        const params = {
          role: this.selectedRole || '',
          role_label: this.roleLabel(this.selectedRole),
          modules: this.modulePermissions.filter(m => m.enabled).map(m => m.key),
          data_scope: this.dataScope,
          note: this.wizardNote
        };
        const question = this.selectedRole
          ? `请基于角色"${this.roleLabel(this.selectedRole)}"的权限配置,给出模块权限和数据范围的最佳实践建议`
          : '请给出模具冲压设计系统的角色权限划分建议,包括管理员/设计工程师/项目经理/只读用户各自的模块权限和数据范围';
        SmartAIButton.open('system_admin', params, '', question);
      }
    }
  };
}
window.systemAdminPage = systemAdminPage;
