/* drawing_management 页面 —— 智能化改造版
 * 新增能力:
 *   - 场景模板栏(按图纸类型一键筛选)
 *   - 最近使用历史芯片(本地缓存,一键回填)
 *   - 智能分类卡片(替换原简单 radio)
 *   - 一键自动分类(批量调用 classify)
 *   - 版本对比弹窗(多选图纸属性对比)
 *   - AI 审图弹窗(调 /api/smart/drawing-ai-review)
 *   - AI 浮动按钮(携带上下文进入 AI 聊天)
 */

function drawingManagementPage() {
  return {
    drawings: [],
    keyword: '',
    category: '',
    viewMode: 'grid', // 设计文档页面4：4列缩略图网格（默认）/ 表格视图
    drawerOpen: false,
    selected: null,
    versions: [],
    _searchTimer: null,

    /* ===== 智能化扩展字段 ===== */
    scenes: [],
    categories: [],
    activeScene: '',
    recentList: [],
    versionCompareSet: new Set(),
    compareModal: false,
    compareResult: { items: [], hint: '' },
    aiReviewModal: false,
    aiReviewLoading: false,
    aiReviewResult: { review_items: [], summary: '', hint: '' },
    _aiReviewTarget: null,

    async init() {
      this.scenes = window.SMART_SCENES?.drawing_management || [];
      this.categories = window.SMART_DRAWING_CATEGORIES || [];
      await this.loadDrawings();
      await this.loadFormats();
      this._refreshRecent();
    },

    destroy() {
      if (this._searchTimer) {
        clearTimeout(this._searchTimer);
        this._searchTimer = null;
      }
    },

    /** 文件格式标签 */
    formatTag(filename) {
      if (!filename) return 'FILE';
      const ext = filename.split('.').pop().toUpperCase();
      return ext || 'FILE';
    },
    /** 文件格式标签样式 */
    formatTagClass(filename) {
      const ext = (filename || '').split('.').pop().toLowerCase();
      const map = { dxf: 'tag-brand', dwg: 'tag-info', pdf: 'tag-danger', png: 'tag-success', jpg: 'tag-success', jpeg: 'tag-success' };
      return map[ext] || 'tag-gray';
    },
    /** 缩略图占位符图标（按格式） */
    formatIcon(filename) {
      const ext = (filename || '').split('.').pop().toLowerCase();
      if (['dxf', 'dwg'].includes(ext)) return 'box';
      if (ext === 'pdf') return 'file-text';
      if (['png', 'jpg', 'jpeg'].includes(ext)) return 'image';
      return 'file';
    },

    async loadDrawings() {
      try {
        const data = await API.get('/api/drawing', { limit: 100, category: this.category });
        this.drawings = this._asArray(data);
      } catch (e) { this.drawings = []; }
    },

    async loadFormats() {
      try { await API.get('/api/drawing/formats'); } catch (e) {}
    },

    search() {
      if (this._searchTimer) clearTimeout(this._searchTimer);
      this._searchTimer = setTimeout(async () => {
        if (!this.keyword) { await this.loadDrawings(); return; }
        try {
          const data = await API.get('/api/drawing/search', { keyword: this.keyword });
          this.drawings = this._asArray(data);
        } catch (e) {}
      }, 300);
    },

    async uploadFiles(event) {
      const files = event.target.files;
      if (!files || files.length === 0) return;
      try {
        if (files.length === 1) {
          await API.upload('/api/drawing/upload', files[0]);
        } else {
          await API.upload('/api/drawing/batch-upload', Array.from(files));
        }
        Toast.success('上传成功（' + files.length + ' 个文件）');
        await this.loadDrawings();
      } catch (e) { console.error('上传失败:', e); }
      event.target.value = '';
    },

    async viewDetail(d) {
      this.selected = d;
      this.drawerOpen = true;
      try {
        const [detail, versions] = await Promise.all([
          API.get('/api/drawing/' + d.id),
          API.get('/api/drawing/' + d.id + '/versions')
        ]);
        this.selected = detail || d;
        this.versions = this._asArray(versions);
      } catch (e) { this.versions = []; }
      // 记录到 SmartHistory
      if (window.SmartHistory) {
        SmartHistory.record('drawing_management', { id: d.id, name: d.name, category: d.category, version: d.version });
      }
      this._refreshRecent();
      this.$nextTick(() => lucide.createIcons());
    },

    async previewDrawing(d) {
      try {
        const url = '/api/drawing/' + d.id + '/preview';
        if (window.pywebview && window.pywebview.api) {
          window.pywebview.api.open_external(url);
        } else {
          window.open(url, '_blank');
        }
      } catch (e) { Toast.error('预览失败'); }
    },

    async downloadDrawing(d) {
      try { await API.download('/api/drawing/' + d.id + '/download', { filename: d.name || 'drawing' }); }
      catch (e) { console.error('下载失败:', e); }
    },

    async classifyDrawing(d) {
      try {
        const data = await API.post('/api/drawing/' + d.id + '/classify');
        Toast.success('已分类为：' + (data.category || '未知'));
        await this.loadDrawings();
      } catch (e) {}
    },

    /** 一键批量自动分类所有未分类图纸 */
    async batchClassify() {
      const unclassified = this.drawings.filter(d => !d.category || d.category === '未分类');
      if (unclassified.length === 0) {
        Toast.info('所有图纸已分类,无需批量处理');
        return;
      }
      if (!confirm(`确认对 ${unclassified.length} 张未分类图纸进行批量自动分类？`)) return;
      let success = 0;
      for (const d of unclassified) {
        try {
          await API.post('/api/drawing/' + d.id + '/classify');
          success++;
        } catch (e) {}
      }
      Toast.success(`批量分类完成,成功 ${success}/${unclassified.length} 张`);
      await this.loadDrawings();
    },

    async deleteDrawing(d) {
      if (!confirm('确认删除图纸 "' + (d.name || d.id) + '"？')) return;
      try {
        await API.del('/api/drawing/' + d.id);
        Toast.success('已删除');
        // 同步移除对比
        if (this.versionCompareSet.has(d.id)) {
          this.versionCompareSet.delete(d.id);
          this.versionCompareSet = new Set(this.versionCompareSet);
        }
        await this.loadDrawings();
      } catch (e) {}
    },

    async addVersion(d) {
      const input = document.createElement('input');
      input.type = 'file'; input.accept = '.dxf,.dwg,.pdf';
      input.onchange = async () => {
        const file = input.files[0];
        if (!file) return;
        const comment = prompt('版本说明（可选）', '');
        try {
          await API.upload('/api/drawing/' + d.id + '/version', file, { comment: comment || '' });
          Toast.success('新版本已添加');
          await this.viewDetail(d);
        } catch (e) {}
      };
      input.click();
    },

    formatSize(bytes) {
      if (!bytes) return '-';
      return App.formatFileSize(bytes);
    },
    formatTime(time) { return time ? App.formatRelativeTime(time) : ''; },

    _asArray(resp) {
      if (Array.isArray(resp)) return resp;
      if (resp && Array.isArray(resp.items)) return resp.items;
      if (resp && Array.isArray(resp.data)) return resp.data;
      return [];
    },

    /* ============================================================
     * 智能化方法
     * ============================================================ */

    /** 应用场景模板(联动 category 筛选) */
    applyScene(sc) {
      if (!sc) return;
      this.activeScene = sc.key;
      const params = sc.params || {};
      if (params.category !== undefined) {
        this.category = params.category;
        this.loadDrawings();
      }
      this.$nextTick(() => {
        lucide.createIcons();
        Toast.success('已应用「' + sc.label + '」场景');
      });
    },

    pickCategory(value) {
      this.category = value;
      this.loadDrawings();
      this.$nextTick(() => lucide.createIcons());
    },

    /* ===== 最近使用历史 ===== */

    _refreshRecent() {
      if (!window.SmartHistory) { this.recentList = []; return; }
      this.recentList = SmartHistory.recent('drawing_management', '', 5);
      this.$nextTick(() => lucide.createIcons());
    },

    formatHistoryTime(ts) {
      return window.SmartHistory ? SmartHistory.formatTime(ts) : '';
    },

    refillRecent(it) {
      if (!it || !it.params || !it.params.id) return;
      const d = this.drawings.find(x => x.id === it.params.id);
      if (d) {
        this.viewDetail(d);
        Toast.success('已回填到图纸: ' + (d.name || d.id));
      } else {
        Toast.info('图纸 #' + it.params.id + ' 已不在列表');
      }
    },

    clearHistory() {
      if (!confirm('确认清空最近查看历史？')) return;
      if (window.SmartHistory) SmartHistory.clear('drawing_management');
      this._refreshRecent();
      Toast.success('历史已清空');
    },

    /* ===== 版本对比 ===== */

    toggleVersionCompare(d) {
      if (!d.id) return;
      if (this.versionCompareSet.has(d.id)) {
        this.versionCompareSet.delete(d.id);
      } else {
        if (this.versionCompareSet.size >= 4) {
          Toast.warning('最多对比 4 张图纸');
          return;
        }
        this.versionCompareSet.add(d.id);
      }
      this.versionCompareSet = new Set(this.versionCompareSet);
    },

    openVersionCompare() {
      if (this.versionCompareSet.size < 2) {
        Toast.warning('请至少选择 2 张图纸');
        return;
      }
      const ids = Array.from(this.versionCompareSet);
      const items = ids.map(id => this.drawings.find(d => d.id === id)).filter(Boolean);
      this.compareResult = {
        items,
        hint: `已对比 ${items.length} 张图纸,可直观查看版本/分类/大小差异`
      };
      this.compareModal = true;
      this.$nextTick(() => lucide.createIcons());
    },

    clearVersionCompare() {
      this.versionCompareSet = new Set();
      this.compareResult = { items: [], hint: '' };
      this.compareModal = false;
    },

    /* ===== AI 审图 ===== */

    async aiReview(d) {
      this._aiReviewTarget = d;
      this.aiReviewModal = true;
      this.aiReviewLoading = true;
      this.aiReviewResult = { review_items: [], summary: '', hint: '' };
      try {
        const data = await API.get('/api/smart/drawing-ai-review', { drawing_id: d.id });
        this.aiReviewResult = {
          review_items: data?.review_items || [],
          summary: data?.summary || '',
          hint: data?.hint || ''
        };
      } catch (e) {
        this.aiReviewResult = {
          review_items: [],
          summary: 'AI 审图失败: ' + (e?.message || e),
          hint: ''
        };
      }
      this.aiReviewLoading = false;
      this.$nextTick(() => lucide.createIcons());
    },

    /** 携带图纸上下文跳转 AI 聊天 */
    askAIAboutDrawing() {
      if (!this._aiReviewTarget) return;
      if (window.SmartAIButton) {
        const d = this._aiReviewTarget;
        const params = {
          id: d.id,
          name: d.name,
          category: d.category,
          version: d.version,
          summary: this.aiReviewResult.summary
        };
        SmartAIButton.open('drawing_management', params, '', `请基于图纸 ${d.name || '#' + d.id} 的 AI 审图结果,给出详细的优化建议`);
        this.aiReviewModal = false;
      }
    }
  };
}
window.drawingManagementPage = drawingManagementPage;
