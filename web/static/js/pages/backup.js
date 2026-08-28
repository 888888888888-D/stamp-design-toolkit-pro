/* backup 页面 —— 智能化改造版
 * 原有 API:
 *   POST /api/system/backup     创建备份 {dest_dir}
 *   POST /api/system/restore    恢复备份 {backup_path}
 *   GET  /api/system/backups    备份列表
 *   DELETE /api/system/backups/<bid>  删除备份
 * 新增能力:
 *   - 备份策略卡片栏(SMART_BACKUP_STRATEGIES,推荐标记)
 *   - 场景模板栏(SMART_SCENES.backup:全量/仅数据库/配置)
 *   - 恢复向导 3 步流程(选择备份→预览内容→确认恢复)
 *   - 最近备份历史(SmartHistory)
 *   - AI 浮动按钮(问 AI 备份建议)
 */

function backupPage() {
  return {
    createDestDir: '',
    restorePath: '',
    defaultBackupDir: '',
    backups: [],
    creating: false,
    restoring: false,
    loading: false,

    /* ===== 智能化扩展字段 ===== */
    strategies: [],             // 备份策略卡片(SMART_BACKUP_STRATEGIES)
    scenes: [],                 // 场景模板(SMART_SCENES.backup)
    selectedStrategy: '',       // 当前选中策略
    activeScene: '',            // 当前选中场景
    recentList: [],             // 最近备份历史(SmartHistory)
    // 恢复向导
    wizardSteps: [
      { step: 1, label: '选择备份', icon: 'list' },
      { step: 2, label: '预览内容', icon: 'eye' },
      { step: 3, label: '确认恢复', icon: 'check-circle' }
    ],
    wizardStep: 1,              // 当前向导步骤(1-3)
    wizardBackup: null,         // 向导选中的备份对象
    wizardPath: '',             // 向导手动输入的路径

    async init() {
      // 加载全局静态数据
      this.strategies = window.SMART_BACKUP_STRATEGIES || [];
      this.scenes = (window.SMART_SCENES && window.SMART_SCENES.backup) || [];
      // 默认选中推荐策略
      const rec = this.strategies.find(s => s.recommended);
      if (rec) this.selectedStrategy = rec.value;
      await this.loadBackups();
      await this.loadDefaultDir();
      this._refreshRecent();
      this.$nextTick(() => lucide.createIcons());
    },

    async loadDefaultDir() {
      try {
        const params = await API.get('/api/system/params');
        if (params) {
          this.defaultBackupDir = params.backup_dir || params.user_data_dir || '';
        }
      } catch (e) { /* 静默 */ }
    },

    async loadBackups() {
      this.loading = true;
      try {
        const data = await API.get('/api/system/backups');
        this.backups = this._asArray(data);
      } catch (e) {
        this.backups = [];
      } finally {
        this.loading = false;
        this.$nextTick(() => lucide.createIcons());
      }
    },

    async pickCreateDir() {
      if (!window.pywebview || !window.pywebview.api) {
        Toast.warning('桌面 API 不可用', '请在 PyWebView 环境中运行');
        return;
      }
      try {
        const result = await window.pywebview.api.pick_folder('选择备份存放目录');
        if (result) this.createDestDir = result;
      } catch (e) {
        Toast.error('路径选择失败', e.message);
      }
    },

    async pickRestoreFile() {
      if (!window.pywebview || !window.pywebview.api) {
        Toast.warning('桌面 API 不可用', '请在 PyWebView 环境中运行');
        return;
      }
      try {
        const result = await window.pywebview.api.pick_open_path('选择备份文件', '*.zip;*.bak');
        if (result) this.restorePath = result;
      } catch (e) {
        Toast.error('文件选择失败', e.message);
      }
    },

    /** 向导:选择备份文件(复用桌面 API) */
    async pickWizardFile() {
      if (!window.pywebview || !window.pywebview.api) {
        Toast.warning('桌面 API 不可用', '请在 PyWebView 环境中运行');
        return;
      }
      try {
        const result = await window.pywebview.api.pick_open_path('选择备份文件', '*.zip;*.bak');
        if (result) {
          this.wizardPath = result;
          this.wizardBackup = null;
        }
      } catch (e) {
        Toast.error('文件选择失败', e.message);
      }
    },

    async createBackup() {
      this.creating = true;
      try {
        const body = {};
        if (this.createDestDir) body.dest_dir = this.createDestDir;
        // 附带策略与场景信息(后端可选用)
        if (this.selectedStrategy) body.strategy = this.selectedStrategy;
        if (this.activeScene) {
          const sc = this.scenes.find(s => s.key === this.activeScene);
          if (sc && sc.params) Object.assign(body, sc.params);
        }
        const result = await API.post('/api/system/backup', body);
        const path = result && (result.path || result.file_path);
        Toast.success('备份创建成功', path ? '已保存至：' + path : '');
        // 记录到 SmartHistory
        if (window.SmartHistory) {
          SmartHistory.record('backup', {
            backup_type: this.activeScene || 'full',
            strategy: this.selectedStrategy || '',
            dest_dir: this.createDestDir || this.defaultBackupDir,
            path: path || ''
          }, '', { source: 'create' });
        }
        this._refreshRecent();
        await this.loadBackups();
      } catch (e) {
        console.error('备份创建失败:', e);
      } finally {
        this.creating = false;
        this.$nextTick(() => lucide.createIcons());
      }
    },

    async restoreBackup() {
      if (!this.restorePath) {
        Toast.warning('请选择备份文件', '点击浏览选择 .zip 备份文件');
        return;
      }
      if (!confirm('⚠️ 危险操作确认\n\n恢复备份将覆盖当前所有数据，且不可撤销。\n\n确认要恢复吗？')) return;
      if (!confirm('二次确认：当前数据将被覆盖，是否继续？')) return;

      this.restoring = true;
      try {
        await API.post('/api/system/restore', { backup_path: this.restorePath });
        Toast.success('备份恢复成功', '应用数据已恢复，部分功能可能需要重启');
        this.restorePath = '';
      } catch (e) {
        console.error('备份恢复失败:', e);
      } finally {
        this.restoring = false;
        this.$nextTick(() => lucide.createIcons());
      }
    },

    async restoreFromList(b) {
      const path = b.path || b.file_path;
      if (!path) {
        Toast.warning('备份路径缺失', '该备份记录无有效路径');
        return;
      }
      if (!confirm(`⚠️ 危险操作确认\n\n将恢复备份 #${b.id}:\n${path}\n\n当前数据将被覆盖，是否继续？`)) return;
      this.restoring = true;
      this.restorePath = path;
      try {
        await API.post('/api/system/restore', { backup_path: path });
        Toast.success('备份恢复成功', '应用数据已恢复');
      } catch (e) {
        console.error('备份恢复失败:', e);
      } finally {
        this.restoring = false;
        this.$nextTick(() => lucide.createIcons());
      }
    },

    async deleteBackup(b) {
      if (!confirm(`确认删除备份 #${b.id}？\n\n路径：${b.path || b.file_path || '-'}\n\n此操作不可撤销。`)) return;
      try {
        await API.del('/api/system/backups/' + b.id);
        Toast.success('备份已删除', '#' + b.id);
        await this.loadBackups();
      } catch (e) {
        console.error('删除失败:', e);
      }
    },

    closePage() {
      if (window.Alpine) {
        const shellEl = document.querySelector('[x-data*="appShell"]');
        if (shellEl && shellEl._x_dataStack) {
          shellEl._x_dataStack[0].navigate('dashboard');
        }
      }
    },

    formatSize(bytes) {
      if (!bytes || bytes === 0) return '-';
      const units = ['B', 'KB', 'MB', 'GB'];
      let size = parseFloat(bytes);
      let i = 0;
      while (size >= 1024 && i < units.length - 1) {
        size /= 1024;
        i++;
      }
      return size.toFixed(i === 0 ? 0 : 2) + ' ' + units[i];
    },

    formatTime(t) {
      return t ? App.formatRelativeTime(t) : '-';
    },

    /* ============ 顶部状态卡 getter（设计文档页面20） ============ */
    /** 上次备份时间 */
    get lastBackupTime() {
      if (!this.backups || this.backups.length === 0) return '暂无备份';
      const sorted = [...this.backups].sort((a, b) => {
        const ta = new Date(a.created_at || a.create_time || 0).getTime();
        const tb = new Date(b.created_at || b.create_time || 0).getTime();
        return tb - ta;
      });
      const t = sorted[0].created_at || sorted[0].create_time;
      return t ? App.formatRelativeTime(t) : '暂无备份';
    },
    /** 最近备份大小 */
    get lastBackupSize() {
      if (!this.backups || this.backups.length === 0) return '-';
      const sorted = [...this.backups].sort((a, b) => {
        const ta = new Date(a.created_at || a.create_time || 0).getTime();
        const tb = new Date(b.created_at || b.create_time || 0).getTime();
        return tb - ta;
      });
      return this.formatSize(sorted[0].size || sorted[0].file_size);
    },
    /** 自动备份状态（从系统参数读取） */
    get autoBackupStatus() {
      // 结合选中策略与默认目录判断
      if (this.selectedStrategy === 'daily_full' || this.selectedStrategy === 'weekly_inc') {
        return this.defaultBackupDir ? '运行中(' + this.strategyLabel(this.selectedStrategy) + ')' : '已选策略未配置目录';
      }
      return this.defaultBackupDir ? '已配置' : '未配置';
    },
    get autoBackupStatusClass() {
      return this.defaultBackupDir ? 'status-success' : 'status-warning';
    },
    /** 备份总数 */
    get backupCount() {
      return (this.backups || []).length;
    },
    /** 总占用空间 */
    get totalBackupSize() {
      if (!this.backups || this.backups.length === 0) return '-';
      const total = this.backups.reduce((s, b) => s + (parseFloat(b.size || b.file_size) || 0), 0);
      return this.formatSize(total);
    },

    _asArray(resp) {
      if (Array.isArray(resp)) return resp;
      if (resp && Array.isArray(resp.items)) return resp.items;
      if (resp && Array.isArray(resp.data)) return resp.data;
      if (resp && Array.isArray(resp.backups)) return resp.backups;
      return [];
    },

    /* ============================================================
     * 智能化方法
     * ============================================================ */

    /** 选择备份策略 */
    pickStrategy(st) {
      if (!st) return;
      this.selectedStrategy = st.value;
      this.$nextTick(() => lucide.createIcons());
      Toast.info('已选择备份策略: ' + st.label);
    },

    /** 策略标签文本 */
    strategyLabel(value) {
      const s = this.strategies.find(x => x.value === value);
      return s ? s.label : (value || '-');
    },

    /** 应用场景模板(全量/仅数据库/配置) */
    applyScene(sc) {
      if (!sc) return;
      this.activeScene = sc.key;
      this.$nextTick(() => {
        lucide.createIcons();
        Toast.success('已应用「' + sc.label + '」场景');
      });
    },

    /** 向导当前选择描述文本 */
    get wizardSelectionText() {
      if (this.wizardBackup) {
        const p = this.wizardBackup.path || this.wizardBackup.file_path || '';
        return '已选择备份 #' + (this.wizardBackup.id || '') + ' · ' + p;
      }
      if (this.wizardPath) return '已选择路径: ' + this.wizardPath;
      return '';
    },

    /** 向导:从列表中选择备份 */
    wizardPickBackup(b) {
      this.wizardBackup = b;
      this.wizardPath = b.path || b.file_path || '';
      this.$nextTick(() => lucide.createIcons());
      Toast.info('已选择备份 #' + (b.id || ''));
    },

    /** 向导:从备份列表点击"向导恢复"启动 */
    wizardStartFromList(b) {
      this.wizardPickBackup(b);
      this.wizardStep = 2; // 跳到预览步骤
      this.$nextTick(() => {
        lucide.createIcons();
        // 滚动到向导卡片
        const el = document.querySelector('.card .status-flow');
        if (el && el.scrollIntoView) el.scrollIntoView({ behavior: 'smooth', block: 'center' });
      });
    },

    /** 向导:上一步 */
    wizardPrev() {
      if (this.wizardStep > 1) this.wizardStep--;
      this.$nextTick(() => lucide.createIcons());
    },

    /** 向导:下一步(带校验) */
    wizardNext() {
      if (this.wizardStep === 1 && !this.wizardBackup && !this.wizardPath) {
        Toast.warning('请先选择一个备份或输入路径');
        return;
      }
      if (this.wizardStep < 3) this.wizardStep++;
      this.$nextTick(() => lucide.createIcons());
    },

    /** 向导:执行恢复(第 3 步) */
    async wizardRestore() {
      const path = this.wizardPath || (this.wizardBackup && (this.wizardBackup.path || this.wizardBackup.file_path));
      if (!path) {
        Toast.warning('未选择备份');
        return;
      }
      if (!confirm('⚠️ 最终确认\n\n恢复备份将覆盖当前所有数据,且不可撤销。\n\n确认执行恢复吗？')) return;
      this.restoring = true;
      try {
        await API.post('/api/system/restore', { backup_path: path });
        Toast.success('备份恢复成功', '应用数据已恢复,部分功能可能需要重启');
        // 记录恢复历史
        if (window.SmartHistory) {
          SmartHistory.record('backup', {
            backup_type: 'restore',
            strategy: this.selectedStrategy || '',
            path: path,
            backup_id: this.wizardBackup ? this.wizardBackup.id : ''
          }, '', { source: 'wizard_restore' });
        }
        this._refreshRecent();
        // 重置向导
        this.wizardStep = 1;
        this.wizardBackup = null;
        this.wizardPath = '';
      } catch (e) {
        console.error('备份恢复失败:', e);
      } finally {
        this.restoring = false;
        this.$nextTick(() => lucide.createIcons());
      }
    },

    /* ===== 最近备份历史 ===== */

    _refreshRecent() {
      if (!window.SmartHistory) { this.recentList = []; return; }
      this.recentList = SmartHistory.recent('backup', '', 5);
      this.$nextTick(() => lucide.createIcons());
    },

    formatHistoryTime(ts) {
      return window.SmartHistory ? SmartHistory.formatTime(ts) : '';
    },

    /** 点击历史芯片,回填到向导 */
    refillRecent(it) {
      if (!it || !it.params) return;
      const p = it.params;
      if (p.strategy) {
        const st = this.strategies.find(s => s.value === p.strategy);
        if (st) this.selectedStrategy = st.value;
      }
      if (p.backup_type && p.backup_type !== 'restore') {
        const sc = this.scenes.find(s => s.key === p.backup_type);
        if (sc) this.activeScene = sc.key;
      }
      if (p.dest_dir) this.createDestDir = p.dest_dir;
      // 若历史项含路径,自动填入向导
      if (p.path) {
        this.wizardPath = p.path;
        this.wizardBackup = null;
        this.wizardStep = 2;
      }
      this.$nextTick(() => lucide.createIcons());
      Toast.success('已回填历史备份配置');
    },

    clearHistory() {
      if (!confirm('确认清空最近备份历史？')) return;
      if (window.SmartHistory) SmartHistory.clear('backup');
      this._refreshRecent();
      Toast.success('历史已清空');
    },

    /** 问 AI 备份建议:携带当前备份上下文跳转 AI 聊天 */
    askAI() {
      if (window.SmartAIButton) {
        const params = {
          strategy: this.selectedStrategy || '',
          strategy_label: this.strategyLabel(this.selectedStrategy),
          scene: this.activeScene || '',
          backup_count: this.backupCount,
          total_size: this.totalBackupSize,
          last_backup_time: this.lastBackupTime,
          default_dir: this.defaultBackupDir
        };
        const question = this.selectedStrategy
          ? `请基于当前备份策略"${this.strategyLabel(this.selectedStrategy)}"和备份总数 ${this.backupCount} 份、总占用 ${this.totalBackupSize} 的情况,给出备份策略优化和存储清理建议`
          : '请给出模具冲压设计系统的数据备份策略建议,包括全量/增量备份频率、保留策略、存储位置选择等最佳实践';
        SmartAIButton.open('backup', params, '', question);
      }
    }
  };
}
window.backupPage = backupPage;
