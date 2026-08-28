/* settings 页面 —— 智能化改造版
 * 调用 API:
 *   GET  /api/system/params       读取配置
 *   PUT  /api/system/params       保存配置
 *   GET  /api/system/logs?limit=1 健康检查
 *   DELETE /api/system/logs       清理日志
 * 新增能力:
 *   - 配置向导 5 步流程指示器(基本配置→数据库→AI→集成→完成)
 *   - 智能推荐配置卡片(工作目录/备份策略/LLM 提供商)
 *   - 最近修改的配置项历史(SmartHistory)
 *   - 备份策略卡片化(基于 SMART_BACKUP_STRATEGIES)
 *   - 问 AI 配置建议按钮(跳转 AI 聊天)
 */

const SETTINGS_DEFAULTS = {
  user_data_dir: '',
  default_drive: 'C',
  language: 'zh-CN',
  theme: 'dark',
  log_level: 'INFO',
  auto_backup: true,
  backup_keep_count: 10,
  cache_size_mb: 256,
  worker_threads: 4
};

function settingsPage() {
  return {
    currentTab: 'basic',
    config: Object.assign({}, SETTINGS_DEFAULTS),
    saving: false,
    testing: false,
    healthStatus: '未知',
    healthClass: 'text-muted',
    lastLogTime: '',
    logsCount: 0,

    /* ===== 智能化扩展字段 ===== */
    wizardSteps: [],            // 配置向导步骤(来自 SMART_SETUP_WIZARD)
    activeWizardStep: 1,        // 当前向导步骤
    recentList: [],             // 最近修改的配置项历史
    recommendShow: true,         // 是否展示智能推荐面板
    recommendCards: [],          // 智能推荐配置卡片
    backupStrategies: [],       // 备份策略卡片(来自 SMART_BACKUP_STRATEGIES)
    activeBackupStrategy: '',   // 当前选中的备份策略

    async init() {
      // 加载配置向导步骤
      this.wizardSteps = window.SMART_SETUP_WIZARD || [];
      // 加载备份策略卡片
      this.backupStrategies = window.SMART_BACKUP_STRATEGIES || [];
      await this.loadConfig();
      await this.checkHealth();
      this._refreshRecommend();
      this._refreshRecent();
      this._syncBackupStrategy();
      this.$nextTick(function() { lucide.createIcons(); });
    },

    switchTab(tab) {
      this.currentTab = tab;
      // 联动向导步骤高亮
      if (tab === 'basic') this.activeWizardStep = 1;
      else if (tab === 'advanced') this.activeWizardStep = 2;
      else if (tab === 'resource') this.activeWizardStep = 2;
      this.$nextTick(function() { lucide.createIcons(); });
    },

    async loadConfig() {
      try {
        const params = await API.get('/api/system/params');
        if (params) {
          Object.keys(SETTINGS_DEFAULTS).forEach(key => {
            if (params[key] !== undefined && params[key] !== null) {
              this.config[key] = params[key];
            }
          });
        }
      } catch (e) { /* 使用默认 */ }
    },

    async save() {
      this.saving = true;
      try {
        await API.put('/api/system/params', this.config);
        Toast.success('设置已保存', '部分设置可能需要重启生效');
        // 保存后标记为向导完成步骤
        this.activeWizardStep = 5;
        this.$nextTick(function() { lucide.createIcons(); });
      } catch (e) {
        console.error('保存失败:', e);
      } finally {
        this.saving = false;
        this.$nextTick(function() { lucide.createIcons(); });
      }
    },

    resetDefaults() {
      if (!confirm('确认恢复默认设置？当前配置将被覆盖。')) return;
      const keepDir = this.config.user_data_dir;
      this.config = Object.assign({}, SETTINGS_DEFAULTS, { user_data_dir: keepDir });
      this._syncBackupStrategy();
      Toast.info('已恢复默认', '请点击"保存设置"以生效');
      this.$nextTick(function() { lucide.createIcons(); });
    },

    async testHealth() {
      this.testing = true;
      try {
        await this.checkHealth();
        Toast.success('健康检查完成', this.healthStatus);
      } catch (e) {
        Toast.error('健康检查失败', e.message);
      } finally {
        this.testing = false;
        this.$nextTick(function() { lucide.createIcons(); });
      }
    },

    async checkHealth() {
      try {
        const logs = await API.get('/api/system/logs', { limit: 1 });
        const arr = this._asArray(logs);
        if (arr.length > 0) {
          const log = arr[0];
          this.lastLogTime = App.formatRelativeTime(log.created_at || log.timestamp || log.time);
          const level = (log.level || '').toUpperCase();
          if (level === 'ERROR') {
            this.healthStatus = '异常';
            this.healthClass = 'text-danger';
          } else if (level === 'WARNING') {
            this.healthStatus = '警告';
            this.healthClass = 'text-warning';
          } else {
            this.healthStatus = '正常';
            this.healthClass = 'text-success';
          }
        } else {
          this.healthStatus = '无日志';
          this.healthClass = 'text-muted';
        }
        this.logsCount = (logs && (logs.total || logs.count)) || arr.length;
      } catch (e) {
        this.healthStatus = '检查失败';
        this.healthClass = 'text-danger';
      }
    },

    async clearLogs() {
      if (!confirm('确认清理所有日志？此操作不可撤销。')) return;
      try {
        await API.del('/api/system/logs');
        Toast.success('日志已清理');
        await this.checkHealth();
      } catch (e) {
        console.error('清理日志失败:', e);
      }
    },

    async clearCache() {
      if (!confirm('确认清理缓存？')) return;
      try {
        Toast.info('缓存清理', '请通过系统备份页面管理');
      } catch (e) {}
    },

    async clearTemp() {
      if (!confirm('确认清理临时文件？')) return;
      try {
        Toast.info('临时文件清理', '请通过系统备份页面管理');
      } catch (e) {}
    },

    closePage() {
      if (window.Alpine) {
        const shellEl = document.querySelector('[x-data*="appShell"]');
        if (shellEl && shellEl._x_dataStack) {
          shellEl._x_dataStack[0].navigate('dashboard');
        }
      }
    },

    _asArray(resp) {
      if (Array.isArray(resp)) return resp;
      if (resp && Array.isArray(resp.items)) return resp.items;
      if (resp && Array.isArray(resp.data)) return resp.data;
      if (resp && Array.isArray(resp.logs)) return resp.logs;
      return [];
    },

    /* ============================================================
     * 智能化方法
     * ============================================================ */

    /** 配置向导:点击步骤跳转 */
    goWizardStep(wz) {
      if (!wz) return;
      this.activeWizardStep = wz.step;
      switch (wz.step) {
        case 1: this.switchTab('basic'); break;
        case 2: this.switchTab('advanced'); break;
        case 3:
          // AI 配置跳转到 ai_settings 页面
          if (window.App && typeof App.navigate === 'function') App.navigate('ai_settings');
          else location.hash = '#/ai_settings';
          Toast.info('跳转到 AI 配置', '请在 AI 设置页面配置 LLM 提供商');
          break;
        case 4:
          // 集成配置跳转到业务集成页面
          if (window.App && typeof App.navigate === 'function') App.navigate('business_integration');
          else location.hash = '#/business_integration';
          Toast.info('跳转到集成配置', '请在业务集成页面配置 ERP/MES');
          break;
        case 5:
          this.save();
          break;
      }
      this.$nextTick(() => lucide.createIcons());
    },

    /** 智能推荐配置卡片:基于当前配置状态生成 */
    _refreshRecommend() {
      const drive = this.config.default_drive || 'C';
      this.recommendCards = [
        {
          key: 'workdir',
          label: '工作目录建议 D 盘',
          icon: 'hard-drive',
          desc: 'D 盘空间通常更充裕,避免系统盘占用,提升读写性能',
          recommended: drive !== 'D',
          applied: drive === 'D'
        },
        {
          key: 'backup',
          label: '每周增量备份',
          icon: 'layers',
          desc: '每周全量 + 每日增量,兼顾空间占用与数据安全',
          recommended: true,
          applied: this.config.auto_backup === true && this.config.backup_keep_count >= 7
        },
        {
          key: 'llm',
          label: 'DeepSeek LLM',
          icon: 'sparkles',
          desc: '性价比高 · 中文表现优秀 · 推荐首选 LLM 提供商',
          recommended: true,
          applied: false
        }
      ];
      this.$nextTick(() => lucide.createIcons());
    },

    /** 应用智能推荐 */
    applyRecommend(rc) {
      if (!rc) return;
      switch (rc.key) {
        case 'workdir':
          this.config.default_drive = 'D';
          this.recordField('default_drive', 'D');
          Toast.success('已切换默认驱动器为 D:');
          break;
        case 'backup':
          this.config.auto_backup = true;
          this.config.backup_keep_count = 10;
          this.recordField('auto_backup', true);
          this.recordField('backup_keep_count', 10);
          this._syncBackupStrategy();
          Toast.success('已启用每周增量备份策略');
          break;
        case 'llm':
          // 跳转到 AI 设置页面
          if (window.App && typeof App.navigate === 'function') App.navigate('ai_settings');
          else location.hash = '#/ai_settings';
          Toast.info('跳转到 AI 设置', '请选择 DeepSeek 并配置 API Key');
          // 提示后保持本页
          return;
      }
      this._refreshRecommend();
      this.$nextTick(() => lucide.createIcons());
    },

    /** 根据当前配置同步备份策略选中态 */
    _syncBackupStrategy() {
      if (this.config.auto_backup && this.config.backup_keep_count >= 7) {
        this.activeBackupStrategy = 'weekly_inc';
      } else if (this.config.auto_backup) {
        this.activeBackupStrategy = 'daily_full';
      } else {
        this.activeBackupStrategy = 'manual';
      }
    },

    /** 应用备份策略卡片 */
    applyBackupStrategy(bs) {
      if (!bs) return;
      this.activeBackupStrategy = bs.value;
      switch (bs.value) {
        case 'daily_full':
          this.config.auto_backup = true;
          this.config.backup_keep_count = 7;
          break;
        case 'weekly_inc':
          this.config.auto_backup = true;
          this.config.backup_keep_count = 10;
          break;
        case 'manual':
          this.config.auto_backup = false;
          break;
        case 'cloud_sync':
          this.config.auto_backup = true;
          this.config.backup_keep_count = 15;
          Toast.info('云同步策略', '请额外配置云存储凭证');
          break;
      }
      this.recordField('backup_strategy', bs.value);
      this.recordField('auto_backup', this.config.auto_backup);
      this._refreshRecommend();
      this.$nextTick(() => lucide.createIcons());
    },

    /* ===== 最近修改历史 ===== */

    /** 记录配置项变更到 SmartHistory */
    recordField(field, value) {
      if (!field) return;
      if (window.SmartHistory) {
        SmartHistory.record('settings', { field, value: String(value) });
      }
      this._refreshRecent();
      this._refreshRecommend();
    },

    _refreshRecent() {
      if (!window.SmartHistory) { this.recentList = []; return; }
      this.recentList = SmartHistory.recent('settings', '', 5);
      this.$nextTick(() => lucide.createIcons());
    },

    formatHistoryTime(ts) {
      return window.SmartHistory ? SmartHistory.formatTime(ts) : '';
    },

    /** 回填历史配置项 */
    refillRecent(it) {
      if (!it || !it.params) return;
      const field = it.params.field;
      const value = it.params.value;
      if (!field || value === undefined) return;
      if (SETTINGS_DEFAULTS.hasOwnProperty(field)) {
        // 数值字段转换
        if (['backup_keep_count', 'cache_size_mb', 'worker_threads'].indexOf(field) >= 0) {
          this.config[field] = Number(value);
        } else if (field === 'auto_backup') {
          this.config[field] = (value === 'true');
        } else {
          this.config[field] = value;
        }
        this._syncBackupStrategy();
        this._refreshRecommend();
        Toast.success('已回填 ' + field + ' = ' + value);
      }
    },

    clearHistory() {
      if (!confirm('确认清空最近修改历史？')) return;
      if (window.SmartHistory) SmartHistory.clear('settings');
      this._refreshRecent();
      Toast.success('历史已清空');
    },

    /** 问 AI 配置建议:携带当前配置跳转到 AI 聊天 */
    askAI() {
      if (window.SmartAIButton) {
        const params = { ...this.config };
        SmartAIButton.open(
          'settings',
          params,
          '',
          '请基于当前应用配置(驱动器/语言/主题/日志级别/备份策略),给出优化建议,重点关注备份策略与日志级别选择对系统稳定性与性能的影响'
        );
      }
    }
  };
}
window.settingsPage = settingsPage;
