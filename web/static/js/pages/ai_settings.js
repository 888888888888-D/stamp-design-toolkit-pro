/* ai_settings 页面 —— 智能化改造版
 * 调用 API:
 *   GET/POST/DELETE /api/ai/prompts
 *   GET/DELETE /api/ai/sessions
 *   GET/PUT /api/system/params
 *   POST /api/ai/chat (测试连接)
 *   GET  /api/smart/diagnose (一键诊断)
 *   POST /api/smart/auto-fix (自动修复)
 * 新增能力:
 *   - LLM 模型推荐卡片栏(DeepSeek[推荐]/通义千问/GPT-4o/智谱GLM)
 *   - 一键诊断(/api/smart/diagnose) + 自动修复(/api/smart/auto-fix)
 *   - 模型对比表格(成本/速度/中文能力/多模态)
 *   - 最近配置变更历史(SmartHistory)
 *   - 问 AI 选型建议按钮
 */

const PROVIDER_DEFAULTS = {
  deepseek: { base_url: 'https://api.deepseek.com/v1', model: 'deepseek-chat' },
  doubao: { base_url: 'https://ark.cn-beijing.volces.com/api/v3', model: 'doubao-pro-32k' },
  qwen: { base_url: 'https://dashscope.aliyuncs.com/compatible-mode/v1', model: 'qwen-plus' },
  glm: { base_url: 'https://open.bigmodel.cn/api/paas/v4', model: 'glm-4' },
  moonshot: { base_url: 'https://api.moonshot.cn/v1', model: 'moonshot-v1-8k' },
  ernie: { base_url: 'https://aip.baidubce.com/rpc/2.0/ai_custom/v1/wenxinworkshop/chat', model: 'ernie-bot' },
  ollama: { base_url: 'http://localhost:11434/api', model: 'llama3' }
};

function aiSettingsPage() {
  return {
    currentTab: 'basic',
    config: {
      provider: '', api_key: '', base_url: '', model: '',
      temperature: 0.7, max_tokens: 2048,
      execution_mode: 'stream', timeout: 30, retry_count: 3, system_prompt: ''
    },
    prompts: [],
    sessions: [],
    saving: false,
    testing: false,
    apiKeySet: false,          // 后端已存有 API Key（明文不回传）

    /* ===== 智能化扩展字段 ===== */
    llmRecommendations: [],     // LLM 模型推荐卡片(来自 SMART_LLM_RECOMMENDATIONS)
    compareTable: [],           // 模型对比表格(扩展中文能力 + 多模态)
    recentList: [],             // 最近配置变更历史
    diagnosing: false,          // 诊断中
    fixing: false,              // 修复中
    diagnoseResult: null,       // 诊断结果

    get defaultBaseUrl() { return PROVIDER_DEFAULTS[this.config.provider]?.base_url || ''; },
    get defaultModel() { return PROVIDER_DEFAULTS[this.config.provider]?.model || ''; },

    /** 诊断状态对应的样式类 */
    get diagnoseStatusClass() {
      if (!this.diagnoseResult) return 'text-muted';
      const status = (this.diagnoseResult.status || '').toLowerCase();
      if (status.indexOf('正常') >= 0 || status === 'ok' || status === 'healthy') return 'text-success';
      if (status.indexOf('警告') >= 0 || status === 'warning') return 'text-warning';
      if (status.indexOf('异常') >= 0 || status === 'error') return 'text-danger';
      return 'text-muted';
    },

    /** 7 个 LLM 提供商选项（带图标+描述）—— 静态字段，避免 getter 返回新数组导致 Alpine 频繁 diff */
    providerOptions: [
      { value: 'deepseek', label: 'DeepSeek',     icon: 'sparkles',   desc: '高性价比 · 国产大模型' },
      { value: 'doubao',   label: '豆包 Doubao',  icon: 'bot',        desc: '字节跳动 · 多模态' },
      { value: 'qwen',     label: '通义千问',     icon: 'message-circle', desc: '阿里云 · 长文本' },
      { value: 'glm',      label: '智谱 GLM',     icon: 'brain',      desc: '清华系 · 通用大模型' },
      { value: 'moonshot', label: '月之暗面',     icon: 'moon',       desc: 'Kimi · 超长上下文' },
      { value: 'ernie',    label: '文心一言',     icon: 'feather',    desc: '百度 · 中文优化' },
      { value: 'ollama',   label: 'Ollama 本地',  icon: 'hard-drive', desc: '离线 · 隐私保护' }
    ],

    /** 执行模式选项 —— 静态字段 */
    executionModeOptions: [
      { value: 'stream',   label: '流式响应', icon: 'activity',   desc: '实时输出 · 体验流畅（推荐）' },
      { value: 'sync',     label: '同步响应', icon: 'check-circle', desc: '一次性返回 · 兼容性好' },
      { value: 'template', label: '模板回退', icon: 'file-text',  desc: '无 LLM 时使用模板' }
    ],

    async init() {
      // 加载 LLM 推荐卡片
      this.llmRecommendations = window.SMART_LLM_RECOMMENDATIONS || [];
      // 构建模型对比表格(基于推荐卡片扩展中文能力 + 多模态)
      this._buildCompareTable();
      await this.loadConfig();
      this._refreshRecent();
      this.$nextTick(() => lucide.createIcons());
    },

    /** 构建模型对比表格:基于 SMART_LLM_RECOMMENDATIONS 扩展中文能力与多模态字段 */
    _buildCompareTable() {
      const extras = {
        deepseek: { chinese: '优秀', multimodal: false },
        qwen:     { chinese: '优秀', multimodal: true },
        gpt4o:    { chinese: '良好', multimodal: true },
        glm:      { chinese: '优秀', multimodal: true }
      };
      this.compareTable = (window.SMART_LLM_RECOMMENDATIONS || []).map(rc => ({
        value: rc.value,
        label: rc.label,
        icon: rc.icon,
        desc: rc.desc,
        cost: rc.cost,
        speed: rc.speed,
        recommended: rc.recommended,
        chinese: (extras[rc.value] || {}).chinese || '良好',
        multimodal: (extras[rc.value] || {}).multimodal || false
      }));
    },

    async loadConfig() {
      try {
        const params = await API.get('/api/system/params');
        if (params) {
          const ai = params.ai_config || params.llm_config || params;
          if (ai.provider) this.config.provider = ai.provider;
          // API Key 明文不回传：api_key_set 标记是否已配置
          this.apiKeySet = !!ai.api_key_set;
          if (ai.api_key) this.config.api_key = ai.api_key;
          if (ai.base_url) this.config.base_url = ai.base_url;
          if (ai.model) this.config.model = ai.model;
          if (ai.temperature !== undefined) this.config.temperature = ai.temperature;
          if (ai.max_tokens) this.config.max_tokens = ai.max_tokens;
          if (ai.execution_mode) this.config.execution_mode = ai.execution_mode;
          if (ai.timeout) this.config.timeout = ai.timeout;
          if (ai.retry_count) this.config.retry_count = ai.retry_count;
          if (ai.system_prompt) this.config.system_prompt = ai.system_prompt;
        }
      } catch (e) { /* 使用默认配置 */ }
    },

    onProviderChange() {
      if (!this.config.base_url) this.config.base_url = this.defaultBaseUrl;
      if (!this.config.model) this.config.model = this.defaultModel;
    },

    /** 各 provider 常用模型快选 chips(随 provider 切换) */
    get modelChips() {
      const map = {
        deepseek: [
          { value: 'deepseek-chat',  label: 'Chat',  desc: '通用对话' },
          { value: 'deepseek-coder', label: 'Coder', desc: '代码专长' },
          { value: 'deepseek-reasoner', label: 'R1', desc: '推理增强' }
        ],
        doubao: [
          { value: 'doubao-pro-32k',  label: 'Pro 32k',  desc: '标准版' },
          { value: 'doubao-pro-128k', label: 'Pro 128k', desc: '长文本' },
          { value: 'doubao-lite-32k', label: 'Lite 32k', desc: '轻量版' }
        ],
        qwen: [
          { value: 'qwen-turbo',   label: 'Turbo',   desc: '快速响应' },
          { value: 'qwen-plus',    label: 'Plus',    desc: '均衡' },
          { value: 'qwen-max',     label: 'Max',     desc: '最强能力' }
        ],
        glm: [
          { value: 'glm-4',      label: 'GLM-4',      desc: '最新版' },
          { value: 'glm-4-air',  label: 'GLM-4-Air',  desc: '轻量' },
          { value: 'glm-3-turbo',label: 'GLM-3-Turbo',desc: '高性价比' }
        ],
        moonshot: [
          { value: 'moonshot-v1-8k',   label: 'v1-8k',   desc: '8K 上下文' },
          { value: 'moonshot-v1-32k',  label: 'v1-32k',  desc: '32K 上下文' },
          { value: 'moonshot-v1-128k', label: 'v1-128k', desc: '128K 超长' }
        ],
        ernie: [
          { value: 'ernie-4.0-turbo-8k', label: '4.0 Turbo', desc: '最强' },
          { value: 'ernie-3.5-8k',       label: '3.5',       desc: '均衡' },
          { value: 'ernie-speed-128k',   label: 'Speed',     desc: '快速' }
        ],
        ollama: [
          { value: 'llama3.1:8b',  label: 'Llama3.1 8B',  desc: '入门' },
          { value: 'llama3.1:70b', label: 'Llama3.1 70B', desc: '强力' },
          { value: 'qwen2.5:14b',  label: 'Qwen2.5 14B',  desc: '中文优' }
        ]
      };
      return map[this.config.provider] || [];
    },

    pickModel(v)   { this.config.model = v; this.recordField('model', v); },
    pickMaxTokens(v){ this.config.max_tokens = v; this.recordField('max_tokens', v); },
    pickTimeout(v)  { this.config.timeout = v; this.recordField('timeout', v); },
    pickRetry(v)    { this.config.retry_count = v; this.recordField('retry_count', v); },

    async save() {
      if (!this.config.provider) { Toast.warning('请选择模型提供商'); return; }
      // 已配置过 Key（apiKeySet）时可不重新输入；换新 Key 以输入框为准
      if (!this.config.api_key && !this.apiKeySet && this.config.provider !== 'ollama') {
        Toast.warning('请填写 API Key'); return;
      }
      this.saving = true;
      try {
        await API.put('/api/system/params', { ai_config: this.config });
        // 输入了新 Key 才更新已配置标记
        if (this.config.api_key) this.apiKeySet = true;
        Toast.success('设置已保存');
        this.recordField('saved', new Date().toLocaleString());
      } catch (e) { console.error('保存失败:', e); }
      finally { this.saving = false; }
    },

    async testConnection() {
      if (!this.config.provider) { Toast.warning('请先选择提供商'); return; }
      this.testing = true;
      try {
        const reply = await API.post('/api/ai/chat', {
          message: '你好,请回复"连接成功"',
          context: { test: true }
        });
        const text = (reply && (reply.reply || reply.content)) || '已连接';
        Toast.success('连接成功：' + (typeof text === 'string' ? text.slice(0, 50) : 'OK'));
      } catch (e) { console.error('连接测试失败:', e); }
      finally { this.testing = false; }
    },

    reset() {
      this.loadConfig();
      Toast.info('已重置为已保存配置');
    },

    clearKey() {
      this.config.api_key = '';
      this.recordField('api_key', '');
      Toast.success('API Key 已清除');
    },

    async loadResources() {
      await Promise.all([this.loadPrompts(), this.loadSessions()]);
    },

    async loadPrompts() {
      try {
        const data = await API.get('/api/ai/prompts');
        this.prompts = this._asArray(data);
      } catch (e) { this.prompts = []; }
    },

    async loadSessions() {
      try {
        const data = await API.get('/api/ai/sessions');
        this.sessions = this._asArray(data);
      } catch (e) { this.sessions = []; }
    },

    async addPrompt() {
      const title = prompt('提示词标题:', '');
      if (!title) return;
      const content = prompt('提示词内容:', '');
      try {
        await API.post('/api/ai/prompts', { title, content: content || '' });
        Toast.success('提示词已添加');
        await this.loadPrompts();
      } catch (e) {}
    },

    async deletePrompt(id) {
      if (!confirm('确认删除此提示词？')) return;
      try {
        await API.del('/api/ai/prompts/' + id);
        Toast.success('已删除');
        await this.loadPrompts();
      } catch (e) {}
    },

    async deleteSession(id) {
      if (!confirm('确认删除此会话？')) return;
      try {
        await API.del('/api/ai/sessions/' + id);
        Toast.success('已删除');
        await this.loadSessions();
      } catch (e) {}
    },

    async clearAllSessions() {
      if (!confirm('确认清空全部会话？此操作不可撤销')) return;
      for (const s of [...this.sessions]) {
        try { await API.del('/api/ai/sessions/' + s.id); } catch (e) {}
      }
      this.sessions = [];
      Toast.success('已清空全部会话');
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

    /** 选中 LLM 推荐卡片:自动设置 provider 并填充默认 base_url / model */
    pickRecommend(rc) {
      if (!rc) return;
      this.config.provider = rc.value;
      this.onProviderChange();
      this.recordField('provider', rc.value);
      this.currentTab = 'basic';
      this.$nextTick(() => {
        lucide.createIcons();
        Toast.success('已选择 ' + rc.label, rc.desc);
      });
    },

    /** 模型对比表格:选用某模型 */
    pickCompare(m) {
      if (!m) return;
      this.config.provider = m.value;
      this.onProviderChange();
      this.recordField('provider', m.value);
      this.$nextTick(() => {
        lucide.createIcons();
        Toast.success('已选用 ' + m.label);
      });
    },

    /** 一键诊断:调用 /api/smart/diagnose */
    async runDiagnose() {
      this.diagnosing = true;
      try {
        const data = await API.get('/api/smart/diagnose', { provider: this.config.provider });
        this.diagnoseResult = this._normalizeDiagnose(data);
        this.$nextTick(() => lucide.createIcons());
        Toast.success('诊断完成', this.diagnoseResult.status || '请查看下方结果');
      } catch (e) {
        // 后端未实现时给出降级提示
        this.diagnoseResult = {
          status: '降级提示',
          summary: '智能诊断接口暂不可用(/api/smart/diagnose),已切换为本地检查',
          items: this._localDiagnose()
        };
        Toast.warning('诊断接口不可用', '已切换为本地检查');
      } finally {
        this.diagnosing = false;
        this.$nextTick(() => lucide.createIcons());
      }
    },

    /** 自动修复:调用 /api/smart/auto-fix */
    async runAutoFix() {
      if (!confirm('确认执行自动修复？将根据诊断结果自动修复可修复项。')) return;
      this.fixing = true;
      try {
        const payload = { provider: this.config.provider, config: this.config };
        const data = await API.post('/api/smart/auto-fix', payload);
        const fixed = (data && data.fixed) || (data && data.items) || [];
        const count = Array.isArray(fixed) ? fixed.length : 0;
        Toast.success('自动修复完成', count > 0 ? '已修复 ' + count + ' 项' : '无需修复项');
        // 修复后重新诊断
        if (data && data.reload) {
          await this.loadConfig();
        }
        await this.runDiagnose();
      } catch (e) {
        // 后端未实现时给出本地修复建议
        const localFixed = this._localAutoFix();
        Toast.warning(
          '自动修复接口不可用',
          localFixed.length > 0 ? '已应用 ' + localFixed.length + ' 项本地修复' : '无可自动修复项'
        );
      } finally {
        this.fixing = false;
        this.$nextTick(() => lucide.createIcons());
      }
    },

    /** 规范化诊断结果(兼容多种返回结构) */
    _normalizeDiagnose(data) {
      if (!data) return { status: '未知', summary: '', items: [] };
      if (Array.isArray(data)) {
        return { status: '完成', summary: '', items: data };
      }
      return {
        status: data.status || data.overall || '完成',
        summary: data.summary || data.message || '',
        items: data.items || data.checks || data.results || []
      };
    },

    /** 本地降级诊断:基于当前配置生成检查项 */
    _localDiagnose() {
      const items = [];
      // API Key 检查
      if (this.config.provider && this.config.provider !== 'ollama') {
        items.push({
          label: 'API Key',
          level: this.config.api_key ? 'ok' : 'error',
          status: this.config.api_key ? '已配置' : '未配置',
          message: this.config.api_key ? 'API Key 已填写' : '请填写 API Key 否则无法调用 LLM'
        });
      }
      // Base URL 检查
      items.push({
        label: 'Base URL',
        level: this.config.base_url ? 'ok' : 'warning',
        status: this.config.base_url ? '已配置' : '未配置',
        message: this.config.base_url ? this.config.base_url : '将使用提供商默认 URL'
      });
      // 模型名称检查
      items.push({
        label: '模型名称',
        level: this.config.model ? 'ok' : 'warning',
        status: this.config.model ? '已配置' : '未配置',
        message: this.config.model ? this.config.model : '将使用提供商默认模型'
      });
      // 温度检查
      const temp = parseFloat(this.config.temperature);
      items.push({
        label: 'Temperature',
        level: (temp >= 0 && temp <= 2) ? 'ok' : 'warning',
        status: String(temp),
        message: (temp >= 0 && temp <= 2) ? '温度范围正常' : '温度建议在 0-2 之间'
      });
      return items;
    },

    /** 本地降级自动修复:基于检查结果应用可修复项 */
    _localAutoFix() {
      const fixed = [];
      // 自动填充默认 Base URL
      if (!this.config.base_url && this.defaultBaseUrl) {
        this.config.base_url = this.defaultBaseUrl;
        fixed.push({ field: 'base_url', value: this.config.base_url });
      }
      // 自动填充默认模型
      if (!this.config.model && this.defaultModel) {
        this.config.model = this.defaultModel;
        fixed.push({ field: 'model', value: this.config.model });
      }
      // 温度异常自动修正
      const temp = parseFloat(this.config.temperature);
      if (isNaN(temp) || temp < 0 || temp > 2) {
        this.config.temperature = 0.7;
        fixed.push({ field: 'temperature', value: '0.7' });
      }
      // 超时时间过小
      if (!this.config.timeout || this.config.timeout < 10) {
        this.config.timeout = 30;
        fixed.push({ field: 'timeout', value: '30' });
      }
      fixed.forEach(f => this.recordField(f.field, f.value));
      return fixed;
    },

    /* ===== 最近配置变更历史 ===== */

    /** 记录配置项变更到 SmartHistory */
    recordField(field, value) {
      if (!field) return;
      if (window.SmartHistory) {
        SmartHistory.record('ai_settings', { field, value: String(value) });
      }
      this._refreshRecent();
    },

    _refreshRecent() {
      if (window.SmartHistory) SmartHistory.refreshInto(this, 'ai_settings', '', 5);
      else this.recentList = [];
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
      const numFields = ['temperature', 'max_tokens', 'timeout', 'retry_count'];
      if (numFields.indexOf(field) >= 0) {
        this.config[field] = Number(value);
      } else if (this.config.hasOwnProperty(field)) {
        // api_key 历史记录为 ***,不回填真实值
        if (field === 'api_key') {
          Toast.info('API Key 历史不回填', '请重新输入 API Key');
          return;
        }
        this.config[field] = value;
      }
      Toast.success('已回填 ' + field);
    },

    clearHistory() {
      if (!confirm('确认清空最近变更历史？')) return;
      if (window.SmartHistory) SmartHistory.clear('ai_settings');
      this._refreshRecent();
      Toast.success('历史已清空');
    },

    /** 问 AI 选型建议:携带当前配置跳转到 AI 聊天 */
    askAI() {
      if (window.SmartAIButton) {
        const params = {
          provider: this.config.provider,
          model: this.config.model,
          base_url: this.config.base_url,
          temperature: this.config.temperature,
          max_tokens: this.config.max_tokens
        };
        SmartAIButton.open(
          'ai_settings',
          params,
          '',
          '请基于当前 AI 配置(provider=' + (this.config.provider || '未设置') + '),给出 LLM 选型与参数优化建议,重点对比 DeepSeek/通义千问/GPT-4o/智谱GLM 在冲压模具设计场景下的适用性'
        );
      }
    }
  };
}
window.aiSettingsPage = aiSettingsPage;
