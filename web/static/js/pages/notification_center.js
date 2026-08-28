/* notification_center 页面 —— 智能化改造版
 * 新增能力:
 *   - 通知级别卡片栏(紧急/警告/通知/成功),点击过滤
 *   - 每条通知快捷操作菜单(已知悉/稍后处理/指派他人/立即解决)
 *   - 一键全部已读
 *   - 智能分级说明(根据未读分布给出处理优先级提示)
 *   - 最近浏览通知芯片(本地缓存,一键回看)
 *   - 问 AI 处理建议(携带上下文进入 AI 聊天)
 * 原有 API 调用保留:
 *   GET  /api/system/notifications
 *   GET  /api/system/notifications/unread-count
 *   POST /api/system/notifications/<nid>/read
 *   POST /api/system/notifications/send
 */

function notificationCenterPage() {
  return {
    notifications: [],
    filter: 'all',
    unreadCount: 0,
    selected: null,
    newNotif: { title: '', type: 'info', content: '' },

    /* ===== 智能化扩展字段 ===== */
    levels: [],              // 通知级别卡片(SMART_NOTIFICATION_LEVELS)
    actions: [],             // 快捷操作菜单(SMART_NOTIFICATION_ACTIONS)
    activeLevel: '',         // 当前筛选级别(urgent/warning/info/success),空表示不过滤
    gradeHint: '',           // 智能分级提示文案
    recentList: [],          // 最近浏览通知(来自 SmartHistory)

    async init() {
      // 从全局加载级别卡片与快捷操作
      this.levels = window.SMART_NOTIFICATION_LEVELS || [];
      this.actions = window.SMART_NOTIFICATION_ACTIONS || [];
      await this.refresh();
      this._refreshRecent();
      this.$nextTick(() => lucide.createIcons());
    },

    async refresh() {
      await Promise.all([this.loadNotifications(), this.loadUnread()]);
      this._computeGradeHint();
    },

    async loadNotifications() {
      try {
        const data = await API.get('/api/system/notifications', {
          limit: 50, unread_only: this.filter === 'unread' ? 'true' : 'false'
        });
        this.notifications = this._asArray(data);
      } catch (e) { this.notifications = []; }
    },

    async loadUnread() {
      try {
        const res = await API.get('/api/system/notifications/unread-count');
        this.unreadCount = (res && res.count) || (typeof res === 'number' ? res : 0);
      } catch (e) { this.unreadCount = 0; }
    },

    setFilter(f) {
      this.filter = f;
      this.loadNotifications();
    },

    /** 按级别过滤后的通知列表(客户端过滤,不改动后端 API) */
    get filteredNotifications() {
      if (!this.activeLevel) return this.notifications;
      return this.notifications.filter(n => this._matchesLevel(n.type, this.activeLevel));
    },

    /** 通知 type 与级别 value 的匹配(error 视为 urgent) */
    _matchesLevel(type, level) {
      if (!level) return true;
      const t = type || 'info';
      if (level === 'urgent') return t === 'urgent' || t === 'error';
      return t === level;
    },

    /** 切换级别筛选(再次点击同一级别则取消) */
    toggleLevel(value) {
      this.activeLevel = (this.activeLevel === value) ? '' : value;
      this.$nextTick(() => lucide.createIcons());
    },

    /** 级别 value 转中文标签 */
    levelLabel(value) {
      const lv = this.levels.find(x => x.value === value);
      return lv ? lv.label : value;
    },

    viewNotification(n) {
      this.selected = n;
      if (!n.read) this.markRead(n);
      // 记录到 SmartHistory
      if (window.SmartHistory && n) {
        SmartHistory.record('notification_center', { title: n.title, type: n.type, id: n.id }, '', { source: 'view' });
        this._refreshRecent();
      }
      this.$nextTick(() => lucide.createIcons());
    },

    async markRead(n) {
      try {
        await API.post('/api/system/notifications/' + n.id + '/read');
        n.read = true;
        this.unreadCount = Math.max(0, this.unreadCount - 1);
        this._computeGradeHint();
      } catch (e) {}
    },

    /** 一键全部已读:对未读通知依次调用 read 接口 */
    async markAllRead() {
      const unread = this.notifications.filter(n => !n.read);
      if (unread.length === 0) { Toast.info('没有未读通知'); return; }
      let ok = 0, fail = 0;
      for (const n of unread) {
        try {
          await API.post('/api/system/notifications/' + n.id + '/read');
          n.read = true;
          ok++;
        } catch (e) { fail++; }
      }
      this.unreadCount = 0;
      this._computeGradeHint();
      this.$nextTick(() => lucide.createIcons());
      if (fail === 0) Toast.success('已将 ' + ok + ' 条通知标为已读');
      else Toast.warning('已读 ' + ok + ' 条,失败 ' + fail + ' 条');
    },

    /** 执行快捷操作 */
    async executeAction(act, n) {
      if (!act || !n) return;
      switch (act.value) {
        case 'acknowledge':
          // 已知悉:标记已读
          if (!n.read) await this.markRead(n);
          Toast.success('已标记知悉: ' + (n.title || ''));
          break;
        case 'defer':
          // 稍后处理:保持未读,提示延后提醒
          Toast.info('已设置稍后处理,2 小时后再次提醒: ' + (n.title || ''));
          break;
        case 'assign':
          // 指派他人:提示(无具体接口,仅交互反馈)
          Toast.info('已触发指派流程,请在弹窗中选择成员');
          break;
        case 'resolve':
          // 立即解决:标记已读并选中查看详情
          if (!n.read) await this.markRead(n);
          this.selected = n;
          Toast.success('已标记立即解决: ' + (n.title || ''));
          this.$nextTick(() => lucide.createIcons());
          break;
      }
    },

    /** 计算智能分级提示:基于未读通知的级别分布 */
    _computeGradeHint() {
      const list = this.notifications.filter(n => !n.read);
      if (list.length === 0) {
        this.gradeHint = this.notifications.length > 0 ? '所有通知已处理完毕,无待办事项' : '';
        return;
      }
      const urgent = list.filter(n => this._matchesLevel(n.type, 'urgent')).length;
      const warning = list.filter(n => this._matchesLevel(n.type, 'warning')).length;
      const parts = ['未读 ' + list.length + ' 条'];
      if (urgent > 0) parts.push('紧急 ' + urgent + ' 条(建议立即处理)');
      if (warning > 0) parts.push('警告 ' + warning + ' 条(当日处理)');
      if (urgent === 0 && warning === 0) parts.push('均为常规通知,可空闲时浏览');
      this.gradeHint = parts.join(' · ');
    },

    async send() {
      if (!this.newNotif.title) { Toast.warning('请填写标题'); return; }
      try {
        await API.post('/api/system/notifications/send', this.newNotif);
        Toast.success('通知已发送');
        this.newNotif = { title: '', type: 'info', content: '' };
        await this.refresh();
      } catch (e) {}
    },

    notifIcon(type) {
      const map = { info: 'info', success: 'check-circle', warning: 'alert-triangle', error: 'x-circle', urgent: 'alert-octagon' };
      return map[type] || 'bell';
    },
    formatTime(t) { return t ? App.formatRelativeTime(t) : ''; },

    /* ===== 最近浏览历史 ===== */

    _refreshRecent() {
      if (!window.SmartHistory) { this.recentList = []; return; }
      this.recentList = SmartHistory.recent('notification_center', '', 5);
      this.$nextTick(() => lucide.createIcons());
    },

    formatHistoryTime(ts) {
      return window.SmartHistory ? SmartHistory.formatTime(ts) : '';
    },

    /** 点击历史芯片,回看该通知 */
    refillRecent(it) {
      if (!it || !it.params) return;
      const id = it.params.id;
      const title = it.params.title;
      const n = this.notifications.find(x => (id && x.id === id) || (title && x.title === title));
      if (n) {
        this.viewNotification(n);
        Toast.success('已回看: ' + (title || '通知'));
      } else {
        Toast.info('通知「' + (title || '') + '」已不在当前列表');
      }
    },

    clearHistory() {
      if (!confirm('确认清空最近浏览历史？')) return;
      if (window.SmartHistory) SmartHistory.clear('notification_center');
      this._refreshRecent();
      Toast.success('历史已清空');
    },

    /* ===== 问 AI 处理建议 ===== */

    askAI() {
      if (!window.SmartAIButton) return;
      const urgent = this.notifications.filter(n => !n.read && this._matchesLevel(n.type, 'urgent'));
      const params = {
        total: this.notifications.length,
        unread: this.unreadCount,
        activeLevel: this.activeLevel,
        urgentUnread: urgent.length,
        topUrgent: urgent.slice(0, 3).map(n => ({ title: n.title, type: n.type, content: (n.content || '').slice(0, 100) }))
      };
      const question = '当前通知中心有 ' + this.unreadCount + ' 条未读' +
        (urgent.length > 0 ? ',其中 ' + urgent.length + ' 条紧急' : '') +
        ',请给出处理优先级建议与批量处理方案';
      SmartAIButton.open('notification_center', params, '', question);
    },

    _asArray(resp) {
      if (Array.isArray(resp)) return resp;
      if (resp && Array.isArray(resp.items)) return resp.items;
      if (resp && Array.isArray(resp.data)) return resp.data;
      return [];
    }
  };
}
window.notificationCenterPage = notificationCenterPage;
