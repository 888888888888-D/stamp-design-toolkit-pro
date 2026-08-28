/* health_check 页面 —— 一键诊断 + 修复向导
   调用 API:
     GET  /api/smart/diagnose           一键诊断(评分 + 各子系统检查结果)
     GET  /api/smart/fix-suggestion    查看修复建议(diagnosis + steps + auto_fixable)
     POST /api/smart/auto-fix          一键自动修复(auto_fixable=true 的问题)
     GET  /api/system/logs?level=ERROR 错误日志(保留原数据源)
   共享基础设施:
     window.SMART_HEALTH_FIXES   4 种问题及修复映射
     window.SmartHistory.record  修复历史记录(本地缓存,用于回溯) */

function healthCheckPage() {
  return {
    // ---- 诊断结果 ----
    healthItems: [],        // 子系统检查卡片(由 /api/smart/diagnose 返回的 checks 转换而来)
    errorLogs: [],           // 错误日志
    checking: false,
    // 整体健康度评分(0-100),保留原字段以维持 SVG 圆环动画
    healthScore: 0,
    healthScoreTarget: 0,
    healthStatus: 'checking',

    // ---- 修复向导状态 ----
    fixSuggestions: {},      // { [issueKey]: { label, diagnosis, steps, auto_fixable, severity, loaded } }
    loadingSuggestion: '',  // 正在加载修复建议的 issueKey
    fixingIssue: '',        // 正在执行自动修复的 issueKey
    fixResults: {},         // { [issueKey]: { fixed, msg } }
    fixHistory: [],         // 本次会话内的修复历史记录

    // 诊断返回的 check key → 修复 issue key 映射(对齐后端 fix-suggestion 支持的 4 种问题)
    _issueKeyMap: {
      database: 'database_locked',
      disk: 'disk_full',
      ai: 'ai_unconfigured',
      logs: 'log_bloat'
    },

    async init() {
      await this.runDiagnose();
    },

    /** 一键诊断:调用 /api/smart/diagnose,获取评分 + 各子系统(数据库/磁盘/AI/日志)检查结果 */
    async runDiagnose() {
      this.checking = true;
      this.healthStatus = 'checking';
      try {
        const data = await API.get('/api/smart/diagnose');
        const checks = (data && Array.isArray(data.checks)) ? data.checks : [];
        // 转换为页面卡片数据(同时保留 severity 三态以驱动徽章与图标)
        this.healthItems = checks.map(c => ({
          key: c.key,
          name: c.label || c.key,
          icon: this._checkIcon(c.key),
          status: this._mapSeverity(c.severity, c.ok),       // ok / warning / error
          severity: c.severity || (c.ok ? 'ok' : 'warning'), // ok / warning / critical
          detail: c.msg || '',
          ok: !!c.ok,
          issueKey: this._issueKeyMap[c.key] || ''
        }));
        const score = (data && typeof data.score === 'number') ? data.score : 0;
        this._calculateHealthScore(score, this.healthItems);
        // 并行拉取错误日志(保留原"错误日志"卡片数据源)
        this._fetchErrorLogs();
        const errors = this.healthItems.filter(r => r.status === 'error').length;
        const warnings = this.healthItems.filter(r => r.status === 'warning').length;
        if (errors > 0) Toast.warning('诊断完成,发现 ' + errors + ' 个异常');
        else if (warnings > 0) Toast.info('诊断完成,发现 ' + warnings + ' 个警告');
        else Toast.success('诊断完成,全部检查通过');
      } catch (e) {
        // 诊断接口失败:清空检查项并提示
        this.healthItems = [];
        this._calculateHealthScore(0, []);
        Toast.error('诊断失败', e.message || String(e));
      } finally {
        this.checking = false;
        this.$nextTick(() => lucide.createIcons());
      }
    },

    /** 保留原 runCheck 入口(语义等价于 runDiagnose,兼容外部调用) */
    async runCheck() { return this.runDiagnose(); },

    /** 拉取错误日志(保留原错误日志卡片数据源) */
    async _fetchErrorLogs() {
      try {
        const logs = await API.get('/api/system/logs', { limit: 20, level: 'ERROR' });
        this.errorLogs = this._asArray(logs);
      } catch (e) {
        this.errorLogs = [];
      }
    },

    /** 检查项图标(按子系统 key 选择) */
    _checkIcon(key) {
      return { database: 'database', disk: 'hard-drive', ai: 'sparkles', logs: 'file-text' }[key] || 'activity';
    },

    /** severity(ok/warning/critical) + ok 标志 → 卡片 status(ok/warning/error) */
    _mapSeverity(severity, ok) {
      if (ok) return 'ok';
      if (severity === 'critical') return 'error';
      if (severity === 'warning') return 'warning';
      return 'error';
    },

    /** 计算整体健康度评分:优先使用后端返回分数,缺失则本地估算 */
    _calculateHealthScore(scoreFromServer, results) {
      let score = typeof scoreFromServer === 'number' ? scoreFromServer : 0;
      if (typeof scoreFromServer !== 'number') {
        const warnings = results.filter(r => r.status === 'warning').length;
        const errors = results.filter(r => r.status === 'error').length;
        score = Math.max(0, 100 - warnings * 10 - errors * 25);
      }
      this.healthScoreTarget = score;
      // 分数区间映射状态(与圆环颜色一致:<60红 / 60-80黄 / >80绿)
      if (score >= 80) this.healthStatus = 'good';
      else if (score >= 60) this.healthStatus = 'warning';
      else this.healthStatus = 'error';
      // 滚动动画(保留原动画效果)
      this._animateScore(0, score, 1000);
    },

    /** 健康度评分滚动动画(保留原实现) */
    _animateScore(from, to, duration) {
      const startTime = performance.now();
      const easeOutCubic = t => 1 - Math.pow(1 - t, 3);
      const step = (now) => {
        const elapsed = now - startTime;
        const progress = Math.min(elapsed / duration, 1);
        const eased = easeOutCubic(progress);
        this.healthScore = Math.round(from + (to - from) * eased);
        if (progress < 1) requestAnimationFrame(step);
      };
      requestAnimationFrame(step);
    },

    /** 健康度圆环 SVG 的 stroke-dashoffset(基于评分 0-100) */
    get scoreDashOffset() {
      // 圆周长 = 2 * π * r = 2 * π * 54 ≈ 339.29
      const circumference = 2 * Math.PI * 54;
      return circumference * (1 - this.healthScore / 100);
    },

    /** 健康度圆环颜色:随分数变化(<60红 / 60-80黄 / >80绿) */
    get scoreColor() {
      if (this.healthScore >= 80) return '#52c41a'; // 绿
      if (this.healthScore >= 60) return '#faad14'; // 黄
      return '#ff4d4f';                             // 红
    },

    /** 健康度状态文字 */
    get healthStatusText() {
      return { good: '运行良好', warning: '需要关注', error: '存在异常', checking: '检查中' }[this.healthStatus] || '检查中';
    },

    /** 健康度状态颜色类(沿用原 CSS 变体) */
    get healthStatusClass() {
      return 'health-score-' + this.healthStatus;
    },

    // ============ 修复向导 ============

    /** 列出需要修复的检查项(非 ok 且有 issueKey 映射) */
    get fixableItems() {
      return this.healthItems.filter(h => !h.ok && h.issueKey);
    },

    /** 是否存在已加载且可自动修复的问题(用于"一键全部自动修复"按钮显隐) */
    get hasAutoFixable() {
      return Object.values(this.fixSuggestions).some(s => s && s.auto_fixable);
    },

    /** 查看修复建议(对单个非 ok 检查项) */
    async viewFixSuggestion(item) {
      const issueKey = item.issueKey;
      if (!issueKey) return;
      if (this.fixSuggestions[issueKey]) return; // 已加载,避免重复请求
      this.loadingSuggestion = issueKey;
      try {
        const data = await API.get('/api/smart/fix-suggestion', { issue: issueKey });
        this.fixSuggestions = {
          ...this.fixSuggestions,
          [issueKey]: {
            label: data.label || item.name,
            diagnosis: data.diagnosis || '',
            steps: Array.isArray(data.steps) ? data.steps : [],
            auto_fixable: !!data.auto_fixable,
            severity: data.severity || 'warning',
            loaded: true
          }
        };
        this.$nextTick(() => lucide.createIcons());
      } catch (e) {
        Toast.error('获取修复建议失败', e.message || String(e));
      } finally {
        this.loadingSuggestion = '';
      }
    },

    /** 一键自动修复(对单个问题,仅当 auto_fixable=true 时生效) */
    async autoFix(item) {
      const issueKey = item.issueKey;
      if (!issueKey) return;
      const suggestion = this.fixSuggestions[issueKey];
      if (suggestion && !suggestion.auto_fixable) {
        Toast.warning('该问题不支持自动修复', '请按修复步骤手动处理');
        return;
      }
      this.fixingIssue = issueKey;
      try {
        const data = await API.post('/api/smart/auto-fix', { issue: issueKey });
        const result = {
          fixed: !!(data && data.fixed),
          msg: (data && (data.msg || data.message)) || ''
        };
        this.fixResults = { ...this.fixResults, [issueKey]: result };
        // 记录修复操作到本会话历史 + SmartHistory
        this._recordFix(issueKey, 'auto-fix', result);
        if (result.fixed) {
          Toast.success('自动修复成功', result.msg);
          // 修复后稍候重新诊断,刷新状态与评分
          setTimeout(() => this.runDiagnose(), 800);
        } else {
          Toast.warning('自动修复未完成', result.msg || '请按修复步骤手动处理');
        }
      } catch (e) {
        const result = { fixed: false, msg: e.message || String(e) };
        this.fixResults = { ...this.fixResults, [issueKey]: result };
        this._recordFix(issueKey, 'auto-fix', result);
        Toast.error('自动修复失败', result.msg);
      } finally {
        this.fixingIssue = '';
      }
    },

    /** 一键自动修复所有已加载且可自动修复的问题 */
    async autoFixAll() {
      const items = this.fixableItems.filter(it => {
        const s = this.fixSuggestions[it.issueKey];
        return s && s.auto_fixable;
      });
      if (items.length === 0) {
        Toast.info('暂无可自动修复的问题,请先点击"查看修复建议"');
        return;
      }
      Toast.info('开始批量自动修复 ' + items.length + ' 个问题');
      for (const it of items) {
        await this.autoFix(it);
      }
    },

    /** 记录修复操作:写入本会话历史 + SmartHistory(本地缓存,便于回溯) */
    _recordFix(issueKey, action, result) {
      const entry = {
        issue: issueKey,
        label: this._issueLabel(issueKey),
        action,
        result: result.fixed ? 'success' : 'failed',
        msg: result.msg || '',
        ts: Date.now()
      };
      this.fixHistory.unshift(entry);
      if (window.SmartHistory) {
        window.SmartHistory.record('health_check', {
          issue: issueKey,
          action,
          result: result.fixed ? 'success' : 'failed'
        }, '', { source: 'fix' });
      }
    },

    /** 根据 issueKey 取展示名(优先从 SMART_HEALTH_FIXES 取) */
    _issueLabel(issueKey) {
      const list = window.SMART_HEALTH_FIXES || [];
      const hit = list.find(f => f.issue === issueKey);
      return hit ? hit.label : issueKey;
    },

    // ============ 辅助 ============
    healthLabel(s) { return { ok: '正常', warning: '警告', error: '异常', pending: '检查中' }[s] || s; },
    healthTag(s) { return { ok: 'tag-success', warning: 'tag-warning', error: 'tag-danger', pending: 'tag-info' }[s] || 'tag-info'; },

    /** 状态徽章类(支持 ok/warning/critical 三态) */
    severityBadge(sev) {
      return { ok: 'badge-success', warning: 'badge-warning', critical: 'badge-danger' }[sev] || 'badge-warning';
    },
    /** 状态图标:ok 对勾 / warning 感叹号 / critical 叉 */
    severityIcon(item) {
      if (item.ok) return 'check-circle-2';
      if (item.severity === 'critical') return 'x-circle';
      return 'alert-triangle';
    },
    /** 修复结果徽章类 */
    fixResultBadge(result) {
      return result && result.fixed ? 'badge-success' : 'badge-danger';
    },
    /** 修复结果文字 */
    fixResultText(result) {
      if (!result) return '';
      return result.fixed ? ('已修复 · ' + (result.msg || '')) : ('未修复 · ' + (result.msg || ''));
    },
    formatTime(t) { return t ? App.formatRelativeTime(t) : ''; },
    /** 修复历史时间格式化 */
    formatFixTime(ts) {
      if (!ts) return '';
      const d = new Date(ts);
      const pad = n => String(n).padStart(2, '0');
      return d.getFullYear() + '-' + pad(d.getMonth() + 1) + '-' + pad(d.getDate()) + ' ' + pad(d.getHours()) + ':' + pad(d.getMinutes()) + ':' + pad(d.getSeconds());
    },

    _asArray(resp) {
      if (Array.isArray(resp)) return resp;
      if (resp && Array.isArray(resp.items)) return resp.items;
      if (resp && Array.isArray(resp.data)) return resp.data;
      return [];
    }
  };
}
window.healthCheckPage = healthCheckPage;
