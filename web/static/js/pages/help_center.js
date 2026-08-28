/* help_center 页面 —— 智能化改造版
 * 原有 API: 可选 GET /api/system/params
 * 新增能力:
 *   - 智能分类卡片栏(SMART_HELP_CATEGORIES,快速过滤/跳转)
 *   - 智能搜索建议下拉(关键词匹配文档,↑↓ 选择,回车进入)
 *   - 最近查看文档历史(SmartHistory)
 *   - 热门 FAQ 折叠面板
 *   - AI 问答按钮(跳转 AI 聊天)
 */

function helpCenterPage() {
  return {
    /* 视图模式：home=分类卡片主页 / detail=详情视图（左目录+右内容） */
    viewMode: 'home',
    currentTopic: 'quickstart',
    searchKeyword: '',
    appVersion: '2.0.0',
    userDataDir: '',

    /* 6 个帮助分类（设计文档页面24：2 行 3 列） */
    categories: [
      { id: 'quickstart', label: '快速入门',   icon: 'rocket',       color: 'brand',   count: 3, desc: '应用启动、数据目录、基本操作' },
      { id: 'guide',      label: '计算功能',   icon: 'calculator',   color: 'info',    count: 5, desc: '冲裁力、弯曲力、展开、回弹、寿命' },
      { id: 'cad',        label: 'CAD 绘图',   icon: 'pen-tool',     color: 'success', count: 5, desc: '自动绘图、冲模生成、模架选型' },
      { id: 'ai',         label: 'AI 助手',    icon: 'sparkles',     color: 'purple',  count: 4, desc: 'LLM 配置、流式对话、AI 审图' },
      { id: 'quotation',  label: '报价管理',   icon: 'file-text',    color: 'warning', count: 3, desc: '报价创建、模板、导出' },
      { id: 'faq',        label: '常见问题',   icon: 'help-circle',  color: 'danger',  count: 4, desc: '启动失败、AI 不响应、数据位置' }
    ],

    /* 详情视图左侧目录（沿用原 toc） */
    toc: [
      { id: 'quickstart', label: '快速入门',   icon: 'rocket' },
      { id: 'guide',      label: '功能指南',   icon: 'book-open' },
      { id: 'cad',        label: 'CAD 绘图',   icon: 'pen-tool' },
      { id: 'ai',         label: 'AI 助手',    icon: 'sparkles' },
      { id: 'quotation',  label: '报价管理',   icon: 'file-text' },
      { id: 'shortcuts',  label: '快捷键',     icon: 'keyboard' },
      { id: 'faq',        label: '常见问题',   icon: 'help-circle' },
      { id: 'about',      label: '关于',       icon: 'info' }
    ],

    /* ===== 智能化扩展字段 ===== */
    smartCategories: [],       // 智能分类卡片(SMART_HELP_CATEGORIES)
    activeCategory: '',        // 当前选中的智能分类(用于高亮)
    searchFocused: false,      // 搜索框是否聚焦
    suggestions: [],           // 搜索建议列表
    activeSuggestionIdx: -1,   // 当前高亮的建议索引
    recentList: [],            // 最近查看文档历史
    faqOpen: -1,               // 当前展开的 FAQ 索引(-1 表示全部折叠)
    // 搜索索引(关键词 -> 主题映射)
    searchIndex: [
      { topic: 'quickstart', title: '快速入门',   categoryLabel: '快速上手', keywords: '启动 安装 登录 数据目录 基本操作 main.py 入门' },
      { topic: 'guide',      title: '工程计算',   categoryLabel: '计算功能', keywords: '冲裁力 弯曲力 展开 回弹 寿命 计算 级进模 排样 材料利用率' },
      { topic: 'cad',        title: 'CAD 绘图',   categoryLabel: '模具设计', keywords: '自动绘图 DXF DWG 冲模 凸模 凹模 模架 弹簧 3D 验证 干涉' },
      { topic: 'ai',         title: 'AI 助手',    categoryLabel: 'AI 助手',  keywords: 'LLM 配置 API Key 流式 对话 DeepSeek 豆包 通义 GLM Moonshot ERNIE Ollama 审图 提示词' },
      { topic: 'quotation',  title: '报价管理',   categoryLabel: '报价管理', keywords: '报价 模板 材料费 加工费 人工费 利润 导出 Excel PDF Word' },
      { topic: 'shortcuts',  title: '快捷键',     categoryLabel: '故障排查', keywords: '快捷键 Ctrl+F Ctrl+P 命令面板 全屏 发送' },
      { topic: 'faq',        title: '常见问题',   categoryLabel: '故障排查', keywords: '启动失败 AI 不响应 数据 导出 端口 52147 依赖' },
      { topic: 'about',      title: '关于',       categoryLabel: '快速上手', keywords: '版本 技术栈 Python Flask PyWebView Alpine 数据目录 主题' }
    ],
    // 热门 FAQ 列表
    faqList: [
      { q: '应用启动失败怎么办？', a: '检查依赖是否安装完整(运行 pip install -r requirements.txt),确认 52147 端口未被占用(单实例锁)。', topic: 'faq' },
      { q: 'AI 对话不响应？', a: '在"AI 设置"页面配置 LLM 提供商和 API Key,点击"测试连接"验证。未配置时显示模板回退。', topic: 'ai' },
      { q: '数据存在哪里？', a: '所有用户数据在 %APPDATA%\\StampDesignToolkit\\,可通过"备份管理"页面创建备份。', topic: 'quickstart' },
      { q: '如何导出数据？', a: '访问"导出中心"页面,选择格式(Excel/CSV/JSON/PDF/Word)和数据范围,指定输出路径后导出。', topic: 'quotation' },
      { q: '如何配置 LLM 提供商？', a: '进入"AI 设置"页面,选择提供商(DeepSeek/豆包/通义千问/GLM/Moonshot/ERNIE/Ollama),填入 API Key 并测试连接。', topic: 'ai' }
    ],

    /* 顶部搜索：根据关键词过滤分类 */
    get filteredCategories() {
      if (!this.searchKeyword) return this.categories;
      const kw = this.searchKeyword.toLowerCase();
      return this.categories.filter(c =>
        c.label.toLowerCase().includes(kw) ||
        (c.desc || '').toLowerCase().includes(kw)
      );
    },

    async init() {
      // 加载全局智能分类
      this.smartCategories = window.SMART_HELP_CATEGORIES || [];
      try {
        if (window.pywebview && window.pywebview.api) {
          this.appVersion = await window.pywebview.api.get_app_version() || '2.0.0';
          this.userDataDir = await window.pywebview.api.get_user_data_dir() || '';
        }
        if (!this.userDataDir) {
          const params = await API.get('/api/system/params');
          if (params && params.user_data_dir) this.userDataDir = params.user_data_dir;
        }
      } catch (e) {}
      this._refreshRecent();
      this.$nextTick(() => lucide.createIcons());
    },

    /** 进入指定分类详情(并记录到 SmartHistory) */
    enterCategory(catId) {
      this.currentTopic = catId;
      this.viewMode = 'detail';
      // 记录到 SmartHistory
      this._recordTopicView(catId);
      this.$nextTick(() => lucide.createIcons());
    },

    /** 选择左侧目录主题(记录到 SmartHistory) */
    selectTopic(topicId) {
      this.currentTopic = topicId;
      this._recordTopicView(topicId);
      this.$nextTick(() => lucide.createIcons());
    },

    /** 记录文档查看到 SmartHistory */
    _recordTopicView(topicId) {
      if (!window.SmartHistory || !topicId) return;
      const item = this.searchIndex.find(s => s.topic === topicId);
      const cat = this.categories.find(c => c.id === topicId);
      SmartHistory.record('help_center', {
        topic: topicId,
        title: item ? item.title : (cat ? cat.label : topicId),
        categoryLabel: item ? item.categoryLabel : ''
      }, '', { source: 'view' });
      this._refreshRecent();
    },

    /** 返回分类主页 */
    backToHome() {
      this.viewMode = 'home';
      this.$nextTick(() => lucide.createIcons());
    },

    /* ============================================================
     * 智能化方法
     * ============================================================ */

    /** 点击智能分类卡片:过滤分类并跳转 */
    filterByCategory(c) {
      if (!c) return;
      this.activeCategory = c.value;
      // 映射 SMART_HELP_CATEGORIES value -> 现有 topic id
      const mapping = {
        getting_started: 'quickstart',
        calculation: 'guide',
        mold_design: 'cad',
        quotation: 'quotation',
        ai_assistant: 'ai',
        troubleshooting: 'faq'
      };
      const topicId = mapping[c.value] || c.value;
      // 直接进入该主题详情
      this.enterCategory(topicId);
      this.$nextTick(() => lucide.createIcons());
    },

    /** 搜索输入时生成建议 */
    onSearchInput() {
      this.activeSuggestionIdx = -1;
      const kw = (this.searchKeyword || '').trim().toLowerCase();
      if (!kw) {
        this.suggestions = [];
        return;
      }
      // 在搜索索引中匹配 title 或 keywords
      const matched = this.searchIndex.filter(s => {
        return s.title.toLowerCase().includes(kw) ||
               s.keywords.toLowerCase().includes(kw) ||
               s.categoryLabel.toLowerCase().includes(kw);
      }).map(s => {
        // 提取匹配片段作为描述
        let matchedText = '';
        const kwIdx = s.keywords.toLowerCase().indexOf(kw);
        if (kwIdx >= 0) {
          const start = Math.max(0, kwIdx - 6);
          const end = Math.min(s.keywords.length, kwIdx + kw.length + 12);
          matchedText = (start > 0 ? '...' : '') + s.keywords.substring(start, end) + (end < s.keywords.length ? '...' : '');
        } else {
          matchedText = s.keywords.substring(0, 30) + '...';
        }
        return { ...s, matched: matchedText };
      });
      this.suggestions = matched.slice(0, 6);
      this.$nextTick(() => lucide.createIcons());
    },

    /** 键盘 ↑↓ 选择建议 */
    moveSuggestion(delta) {
      if (this.suggestions.length === 0) return;
      let idx = this.activeSuggestionIdx + delta;
      if (idx < 0) idx = this.suggestions.length - 1;
      if (idx >= this.suggestions.length) idx = 0;
      this.activeSuggestionIdx = idx;
    },

    /** 点击建议项进入对应主题 */
    pickSuggestion(s) {
      if (!s || !s.topic) return;
      this.searchKeyword = '';
      this.suggestions = [];
      this.searchFocused = false;
      this.enterCategory(s.topic);
    },

    /** 搜索时若按回车，进入高亮建议或第一个匹配项 */
    onSearchEnter() {
      // 优先进入高亮建议
      if (this.activeSuggestionIdx >= 0 && this.suggestions[this.activeSuggestionIdx]) {
        this.pickSuggestion(this.suggestions[this.activeSuggestionIdx]);
        return;
      }
      // 否则进入第一个建议
      if (this.suggestions.length > 0) {
        this.pickSuggestion(this.suggestions[0]);
        return;
      }
      // 无建议时,沿用原有逻辑:进入第一个匹配分类
      if (this.filteredCategories.length > 0) {
        this.enterCategory(this.filteredCategories[0].id);
      }
    },

    /* ===== 最近查看文档历史 ===== */

    _refreshRecent() {
      if (!window.SmartHistory) { this.recentList = []; return; }
      this.recentList = SmartHistory.recent('help_center', '', 5);
      this.$nextTick(() => lucide.createIcons());
    },

    formatHistoryTime(ts) {
      return window.SmartHistory ? SmartHistory.formatTime(ts) : '';
    },

    /** 点击历史芯片,跳转到对应文档 */
    refillRecent(it) {
      if (!it || !it.params) return;
      const topic = it.params.topic;
      if (topic) {
        this.enterCategory(topic);
        Toast.success('已跳转到: ' + (it.params.title || topic));
      }
    },

    clearHistory() {
      if (!confirm('确认清空最近查看历史？')) return;
      if (window.SmartHistory) SmartHistory.clear('help_center');
      this._refreshRecent();
      Toast.success('历史已清空');
    },

    /** AI 问答:携带当前主题上下文跳转 AI 聊天 */
    askAI() {
      if (window.SmartAIButton) {
        const inDetail = this.viewMode === 'detail';
        const topic = inDetail ? this.currentTopic : '';
        const topicItem = this.searchIndex.find(s => s.topic === topic);
        const params = {
          topic,
          title: topicItem ? topicItem.title : '',
          view_mode: this.viewMode,
          search_keyword: this.searchKeyword || ''
        };
        const question = inDetail && topic
          ? `我在帮助中心查看「${topicItem ? topicItem.title : topic}」相关内容,请补充说明该功能的常见使用场景和注意事项`
          : '请帮我了解模具冲压设计辅助工具的主要功能模块,包括工程计算、级进模排样、CAD 绘图、AI 助手、报价管理等';
        SmartAIButton.open('help_center', params, '', question);
      }
    }
  };
}
window.helpCenterPage = helpCenterPage;
