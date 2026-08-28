/* ============================================================
   AI 对话页面 —— 智能化改造版 aiChatPage()
   调用 API：
     POST   /api/ai/chat/stream  (SSE 流式)
     GET    /api/ai/sessions
     POST   /api/ai/sessions
     DELETE /api/ai/sessions/<id>
     GET    /api/ai/prompts
   新增能力:
     - init 时读取 sessionStorage 的跨页上下文(ai_chat_context / ai_chat_pending_question)
     - 顶部显示"当前上下文: 来自 XXX 页面"标签,可关闭
     - 预设问题自动填充并自动发送
     - "应用建议"按钮:通过 window.dispatchEvent 触发 smart-ai-apply 事件,通知原页面应用
     - "清空对话"按钮
     - 上下文感知快捷提示词芯片(分析当前参数/推荐优化方案/解释计算结果)
   ============================================================ */

function aiChatPage() {
  return {
    sessions: [],
    currentSessionId: null,
    currentSessionTitle: '',
    messages: [],
    inputText: '',
    streaming: false,
    streamingText: '',
    prompts: [],
    currentScenario: 'general',
    _msgSeq: 0,
    // 中等屏（768-1024px）提示词浮层开关
    promptPanelOpen: false,

    /* ===== 跨页上下文扩展字段 ===== */
    contextBar: null,            // 跨页上下文 { pageKey, pageTitle, calcType, params, ts }
    contextQuickPrompts: [],     // 上下文感知快捷提示词
    _autoSendPending: false,     // 是否有待发送的预设问题

    /** 13 场景定义（1 通用 + 9 业务 + 3 辅助模板） */
    scenarios: [
      { key: 'general',         label: '通用对话',   icon: 'message-square',   group: '通用',     desc: '日常咨询 · 自由问答' },
      { key: 'stamping_force',  label: '冲压力计算', icon: 'zap',              group: '模具设计', desc: '冲裁力 / 弯曲力 / 拉伸力' },
      { key: 'material_select', label: '材料选型',   icon: 'layers',           group: '模具设计', desc: '材料推荐 · 力学参数' },
      { key: 'springback',      label: '回弹补偿',   icon: 'refresh-cw',       group: '模具设计', desc: '回弹预测与补偿' },
      { key: 'die_design',      label: '模具设计',   icon: 'box',              group: '模具设计', desc: '结构设计 · 工艺排布' },
      { key: 'process_plan',    label: '工艺规划',   icon: 'git-branch',       group: '业务管理', desc: '冲压工序路线' },
      { key: 'cost_estimate',   label: '成本估算',   icon: 'dollar-sign',      group: '业务管理', desc: '材料 · 加工 · 模具成本' },
      { key: 'terminal_design', label: '端子设计',   icon: 'cpu',              group: '端子设计', desc: '端子排样 · 接触结构' },
      { key: 'terminal_layout', label: '端子排样',   icon: 'layout-grid',      group: '端子设计', desc: '带料排样 · 工位排布' },
      { key: 'quality_predict', label: '质量预测',   icon: 'shield-check',     group: '质量管理', desc: '缺陷预测 · 良率分析' },
      { key: 'defect_analysis', label: '缺陷分析',   icon: 'alert-triangle',   group: '质量管理', desc: '开裂 / 起皱 / 毛刺' },
      { key: 'doc_template',    label: '文档模板',   icon: 'file-text',        group: '辅助工具', desc: '报告 · 规范文档生成' },
      { key: 'code_helper',     label: '代码助手',   icon: 'code',             group: '辅助工具', desc: '脚本辅助 · 公式速查' }
    ],

    /** 场景对应的快捷问题 */
    scenarioQuickQuestions: {
      general:         ['你好，能帮我做什么？', '介绍一下冲压工艺基础', '模具设计常见问题有哪些？'],
      stamping_force:  ['计算圆形冲裁件冲压力', 'U形弯曲件弯曲力怎么算？', '筒形件拉伸力计算公式'],
      material_select: ['SPCC 与 SPHC 区别？', '推荐 304 不锈钢的冲压参数', '高强度钢选型建议'],
      springback:      ['回弹补偿量如何计算？', 'V形弯曲回弹预测', '如何减少拉伸件回弹？'],
      die_design:      ['级进模工位排布原则', '冲裁模间隙选择', '弯曲模结构设计要点'],
      process_plan:    ['多工序冲压排程建议', '复合模 vs 级进模 选择', '工序间定位方案'],
      cost_estimate:   ['估算模具成本的要素', '单件成本怎么算？', '如何降低冲压件成本？'],
      terminal_design: ['端子接触压力设计', '插拔力计算方法', '端子常用材料'],
      terminal_layout: ['端子排样利用率', 'carrier 设计方案', '工位排布优化'],
      quality_predict: ['冲压件良率预测', '常见缺陷风险点', 'SPC 控制建议'],
      defect_analysis: ['冲压件开裂原因分析', '起皱缺陷如何解决？', '毛刺过大怎么调整？'],
      doc_template:    ['生成模具设计报告模板', '冲压工艺卡模板', '质量检验报告模板'],
      code_helper:     ['写一个冲压力计算脚本', 'Python 解析 DXF 文件', '材料数据库查询脚本']
    },

    /** 当前场景的快捷问题（静态字段，pickScenario 中显式更新，避免 getter 返回新数组导致 Alpine x-for anchor 丢失） */
    quickQuestions: [],

    /** 跨页上下文感知快捷提示词(固定 3 个) */
    _CONTEXT_QUICK_PROMPTS: [
      '分析当前参数',
      '推荐优化方案',
      '解释计算结果'
    ],

    /** 是否可应用建议(存在上下文 + 有 AI 回复) */
    get canApplySuggestion() {
      return !!this.contextBar && this.messages.length > 0 && !this.streaming;
    },

    /** 上下文参数摘要 */
    get contextSummary() {
      if (!this.contextBar || !this.contextBar.params) return '';
      const p = this.contextBar.params;
      const entries = Object.entries(p).filter(([, v]) => v !== '' && v !== null && v !== undefined);
      return entries.slice(0, 4).map(([k, v]) => `${k}=${v}`).join(' · ');
    },

    async init() {
      this.quickQuestions = this.scenarioQuickQuestions[this.currentScenario] || [];
      // 读取跨页上下文(来自其他页面 SmartAIButton.open 写入的 sessionStorage)
      this._loadContext();
      await Promise.all([this.loadSessions(), this.loadPrompts()]);
      // 若有预设问题,自动填充并发送
      this._consumePendingQuestion();
    },

    /** 从 sessionStorage 读取跨页上下文 */
    _loadContext() {
      try {
        const raw = sessionStorage.getItem('ai_chat_context');
        if (raw) {
          const ctx = JSON.parse(raw);
          if (ctx && ctx.pageKey) {
            this.contextBar = ctx;
            this.contextQuickPrompts = [...this._CONTEXT_QUICK_PROMPTS];
            this.$nextTick(() => lucide.createIcons());
          }
        }
      } catch (e) { /* 忽略解析错误 */ }
    },

    /** 读取并消费预设问题(自动填充 + 自动发送) */
    _consumePendingQuestion() {
      const q = sessionStorage.getItem('ai_chat_pending_question');
      if (q) {
        // 立即清除,避免刷新重复发送
        sessionStorage.removeItem('ai_chat_pending_question');
        this.inputText = q;
        this._autoSendPending = true;
        // 等待会话加载完成后自动发送
        this.$nextTick(() => {
          setTimeout(() => {
            if (this._autoSendPending && this.inputText.trim()) {
              this.send();
              this._autoSendPending = false;
            }
          }, 300);
        });
      }
    },

    /** 关闭上下文标签 */
    dismissContext() {
      this.contextBar = null;
      this.contextQuickPrompts = [];
      try { sessionStorage.removeItem('ai_chat_context'); } catch (e) {}
      this.$nextTick(() => lucide.createIcons());
    },

    /** 应用 AI 建议到原页面:通过 window.dispatchEvent 触发 smart-ai-apply 事件 */
    applySuggestion() {
      if (!this.contextBar) {
        Toast.warning('当前无跨页上下文', '请先从业务页面进入 AI 聊天');
        return;
      }
      // 取最近一条 AI 回复作为建议内容
      const lastAssistant = [...this.messages].reverse().find(m => m.role === 'assistant');
      if (!lastAssistant) {
        Toast.warning('暂无可应用的 AI 建议', '请先与 AI 对话生成建议');
        return;
      }
      const detail = {
        pageKey: this.contextBar.pageKey,
        calcType: this.contextBar.calcType || '',
        suggestion: lastAssistant.content,
        // 透传原上下文参数,便于原页面合并
        contextParams: this.contextBar.params || {}
      };
      window.dispatchEvent(new CustomEvent('smart-ai-apply', { detail }));
      Toast.success(
        '已发送应用建议',
        '请返回「' + (this.contextBar.pageTitle || this.contextBar.pageKey) + '」页面查看应用结果'
      );
    },

    async loadSessions() {
      try {
        const data = await API.get('/api/ai/sessions');
        this.sessions = this._asArray(data);
        if (this.sessions.length > 0 && !this.currentSessionId) {
          this.selectSession(this.sessions[0].id);
        }
      } catch (e) { this.sessions = []; }
    },

    async loadPrompts() {
      try {
        const data = await API.get('/api/ai/prompts');
        this.prompts = this._asArray(data);
      } catch (e) { this.prompts = []; }
    },

    async newSession() {
      try {
        const data = await API.post('/api/ai/sessions', { title: '新会话 ' + new Date().toLocaleString() });
        if (data && data.id) {
          await this.loadSessions();
          this.selectSession(data.id);
          Toast.success('已创建新会话');
        }
      } catch (e) { console.error('创建会话失败:', e); }
    },

    async selectSession(id) {
      this.currentSessionId = id;
      const s = this.sessions.find(x => x.id === id);
      this.currentSessionTitle = s ? (s.title || '会话 #' + id) : '';
      this.messages = [];
    },

    async deleteSession(id) {
      try {
        await API.del('/api/ai/sessions/' + id);
        this.sessions = this.sessions.filter(s => s.id !== id);
        if (this.currentSessionId === id) {
          this.currentSessionId = null;
          this.messages = [];
          if (this.sessions.length > 0) this.selectSession(this.sessions[0].id);
        }
        Toast.success('已删除会话');
      } catch (e) { console.error('删除会话失败:', e); }
    },

    async send() {
      const text = this.inputText.trim();
      if (!text || this.streaming) return;

      // 添加用户消息
      this.messages.push({ id: ++this._msgSeq, role: 'user', content: text });
      this.inputText = '';
      this.streaming = true;
      this.streamingText = '';

      this._scrollToBottom();

      // 构造上下文:会话 ID + 跨页上下文参数
      const streamContext = { session_id: this.currentSessionId };
      if (this.contextBar && this.contextBar.params) {
        streamContext.page = this.contextBar.pageKey;
        streamContext.page_params = this.contextBar.params;
        if (this.contextBar.calcType) streamContext.calc_type = this.contextBar.calcType;
      }

      try {
        await API.stream('/api/ai/chat/stream',
          { message: text, scenario: this.currentScenario, context: streamContext },
          (chunk) => {
            this.streamingText += chunk;
            this._scrollToBottom();
          },
          () => {
            // 完成：将流式内容存为 AI 消息
            if (this.streamingText) {
              this.messages.push({ id: ++this._msgSeq, role: 'assistant', content: this.streamingText });
            }
            this.streamingText = '';
            this.streaming = false;
            this._scrollToBottom();
          },
          (err) => {
            this.streaming = false;
            this.streamingText = '';
            if (this.messages.length === 0 || this.messages[this.messages.length - 1].role !== 'assistant') {
              this.messages.push({ id: ++this._msgSeq, role: 'assistant', content: '抱歉，发生错误：' + err });
            }
          }
        );
      } catch (e) {
        this.streaming = false;
        console.error('发送失败:', e);
      }
    },

    clearMessages() {
      this.messages = [];
      this.streamingText = '';
      Toast.info('已清空当前对话');
    },

    usePrompt(p) {
      this.inputText = p.content || p.template || p.title || '';
      // 中等屏点击提示词后自动关闭浮层
      this.promptPanelOpen = false;
      this.$nextTick(() => {
        const ta = this.$el.querySelector('.ai-chat-textarea');
        if (ta) ta.focus();
      });
    },

    // 中等屏（768-1024px）提示词浮层开关
    togglePromptPanel() {
      this.promptPanelOpen = !this.promptPanelOpen;
    },

    /** 切换场景 */
    pickScenario(key) {
      this.currentScenario = key;
      this.quickQuestions = this.scenarioQuickQuestions[key] || [];
      this.$nextTick(() => lucide.createIcons());
    },

    /** 一键填入快捷问题(若存在上下文,自动附加上下文参数摘要) */
    useQuickQuestion(q) {
      let text = q;
      // 对上下文感知快捷提示词,自动拼接当前参数摘要
      if (this.contextBar && this._CONTEXT_QUICK_PROMPTS.indexOf(q) >= 0) {
        const summary = this.contextSummary;
        if (summary) {
          text = q + '。当前参数: ' + summary;
        }
      }
      this.inputText = text;
      this.$nextTick(() => {
        const ta = this.$el.querySelector('.ai-chat-textarea');
        if (ta) ta.focus();
      });
    },

    renderMessage(text) {
      if (!text) return '';
      let html;
      if (window.marked) {
        try { html = window.marked.parse(text); }
        catch (e) { html = text; }
      } else {
        html = String(text).replace(/\n/g, '<br>');
      }
      // XSS 防御：marked 输出经 DOMPurify 消毒
      return App.sanitizeHtml(html);
    },

    formatTime(time) { return time ? App.formatRelativeTime(time) : ''; },

    _scrollToBottom() {
      this.$nextTick(() => {
        const el = this.$refs.messages;
        if (el) el.scrollTop = el.scrollHeight;
      });
    },

    _asArray(resp) {
      if (Array.isArray(resp)) return resp;
      if (resp && Array.isArray(resp.items)) return resp.items;
      if (resp && Array.isArray(resp.data)) return resp.data;
      return [];
    }
  };
}

window.aiChatPage = aiChatPage;
