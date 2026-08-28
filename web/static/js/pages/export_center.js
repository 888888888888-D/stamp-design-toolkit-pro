/* export_center 页面 —— 智能化改造版
 * 新增能力:
 *   - 场景模板栏(计算历史/报价单/项目报告/材料清单 一键应用导出参数)
 *   - 导出预设卡片栏(点击预设自动填入 format/dataScope/reportType)
 *   - 最近导出历史芯片(本地缓存最近 5 次导出配置,一键回填)
 *   - 批量导出(勾选多个预设,弹窗确认后依次执行)
 *   - 问 AI 推荐导出方案(携带上下文进入 AI 聊天)
 * 原有 API 调用保留:
 *   POST /api/system/export
 *   POST /api/system/report
 *   POST /api/material/export (download)
 */

function exportCenterPage() {
  return {
    format: 'excel',
    dataScope: 'materials',
    outputPath: '',
    reportType: '',
    reportParams: { start: '', end: '' },
    reportPath: '',
    lastReportPath: '',
    exporting: false,
    generating: false,

    /* ===== 智能化扩展字段 ===== */
    scenes: [],              // 导出场景模板(SMART_SCENES.export_center)
    presets: [],             // 导出预设卡片(SMART_EXPORT_PRESETS)
    activeScene: '',         // 当前选中的场景 key
    activePreset: '',        // 当前选中的预设 value
    recentList: [],          // 最近导出历史(来自 SmartHistory)
    batchSet: new Set(),     // 加入批量导出的预设 value 集合
    batchModal: false,       // 批量导出确认弹窗
    batchExporting: false,   // 批量导出执行中

    init() {
      // 从全局加载场景模板与导出预设
      this.scenes = (window.SMART_SCENES && window.SMART_SCENES.export_center) || [];
      this.presets = window.SMART_EXPORT_PRESETS || [];
      this._refreshRecent();
      this.$nextTick(() => lucide.createIcons());
    },

    async pickPath() {
      if (window.pywebview && window.pywebview.api) {
        const path = await window.pywebview.api.pick_save_path('选择导出路径', '*.xlsx;*.csv;*.json;*.pdf;*.docx');
        if (path) this.outputPath = path;
      } else { Toast.warning('桌面 API 不可用'); }
    },

    async pickReportPath() {
      if (window.pywebview && window.pywebview.api) {
        const path = await window.pywebview.api.pick_save_path('选择报告路径', '*.pdf;*.docx;*.xlsx');
        if (path) this.reportPath = path;
      } else { Toast.warning('桌面 API 不可用'); }
    },

    async exportData() {
      if (!this.outputPath) { Toast.warning('请选择输出路径'); return; }
      this.exporting = true;
      try {
        await API.post('/api/system/export', {
          data: this.dataScope,
          file_path: this.outputPath,
          format: this.format
        });
        Toast.success('导出成功');
        // 记录到 SmartHistory
        this._recordHistory({ type: this.dataScope, format: this.format, path: this.outputPath });
      } catch (e) { console.error('导出失败:', e); }
      finally { this.exporting = false; }
    },

    async exportMaterials() {
      this.exporting = true;
      try {
        await API.download('/api/material/export', { format: 'excel', filename: 'materials.xlsx' });
        Toast.success('材料库导出成功');
        // 记录到 SmartHistory
        this._recordHistory({ type: 'material', format: 'xlsx', scope: 'all' });
      } catch (e) {}
      finally { this.exporting = false; }
    },

    async generateReport() {
      if (!this.reportType) { Toast.warning('请选择报告类型'); return; }
      if (!this.reportPath) { Toast.warning('请选择报告输出路径'); return; }
      this.generating = true;
      try {
        const res = await API.post('/api/system/report', {
          report_type: this.reportType,
          params: this.reportParams,
          file_path: this.reportPath
        });
        this.lastReportPath = (res && res.path) || this.reportPath;
        Toast.success('报告生成成功');
        // 记录到 SmartHistory
        this._recordHistory({ type: 'report', report_type: this.reportType, format: 'docx', path: this.reportPath });
      } catch (e) { console.error('报告生成失败:', e); }
      finally { this.generating = false; }
    },

    /* ============================================================
     * 智能化方法
     * ============================================================ */

    /** 应用场景模板:自动联动 format / dataScope / reportType */
    applyScene(sc) {
      if (!sc) return;
      this.activeScene = sc.key;
      const p = sc.params || {};
      // 场景携带的导出参数回填到表单
      if (p.format === 'xlsx') this.format = 'excel';
      else if (p.format === 'docx') this.format = 'word';
      else if (p.format) this.format = p.format;
      if (p.export_type) this._mapExportTypeToScope(p.export_type);
      if (p.report_type) this.reportType = this._mapReportType(p.report_type);
      this.$nextTick(() => {
        lucide.createIcons();
        Toast.success('已应用「' + sc.label + '」场景');
      });
    },

    /** 应用导出预设:自动填入 format / dataScope / reportType */
    applyPreset(p) {
      if (!p) return;
      this.activePreset = p.value;
      const params = p.params || {};
      if (params.format === 'xlsx') this.format = 'excel';
      else if (params.format === 'docx') this.format = 'word';
      else if (params.format === 'pdf') this.format = 'pdf';
      else if (params.format === 'zip') this.format = 'excel';
      else if (params.format) this.format = params.format;
      if (params.type) this._mapExportTypeToScope(params.type);
      if (params.period === 'weekly') this.reportType = 'project_summary';
      this.$nextTick(() => {
        lucide.createIcons();
        Toast.success('已套用预设: ' + p.label);
      });
    },

    /** 把预设/场景的 export_type 映射到表单 dataScope */
    _mapExportTypeToScope(t) {
      const map = {
        calc_history: 'history',
        quotation: 'quotations',
        project: 'projects',
        material: 'materials',
        drawing: 'drawings'
      };
      if (map[t]) this.dataScope = map[t];
    },

    /** 把场景 report_type(weekly/monthly)映射到表单 reportType */
    _mapReportType(rt) {
      if (rt === 'weekly' || rt === 'monthly') return 'project_summary';
      return this.reportType;
    },

    /* ===== 批量导出 ===== */

    /** 获取已勾选的预设列表(用于弹窗展示) */
    get batchSelected() {
      if (!this.presets.length) return [];
      return this.presets.filter(p => this.batchSet.has(p.value));
    },

    toggleBatch(p) {
      if (!p || !p.value) return;
      if (this.batchSet.has(p.value)) {
        this.batchSet.delete(p.value);
      } else {
        this.batchSet.add(p.value);
      }
      // 触发 Alpine 响应式
      this.batchSet = new Set(this.batchSet);
      this.$nextTick(() => lucide.createIcons());
    },

    openBatch() {
      if (this.batchSet.size === 0) {
        Toast.warning('请先勾选要批量导出的预设');
        return;
      }
      this.batchModal = true;
      this.$nextTick(() => lucide.createIcons());
    },

    /** 依次执行批量导出:对每个预设套用参数并调用对应 API */
    async runBatchExport() {
      const list = this.batchSelected;
      if (list.length === 0) { Toast.warning('未选择预设'); return; }
      this.batchExporting = true;
      let ok = 0, fail = 0;
      const baseDir = this.outputPath || (this.reportPath || '').replace(/[^\\/]+$/, '') || '';
      for (const p of list) {
        try {
          await this._execPresetExport(p, baseDir);
          ok++;
          this._recordHistory({ type: (p.params && p.params.type) || p.value, format: (p.params && p.params.format) || '', source: 'batch' });
        } catch (e) {
          fail++;
          console.error('批量导出失败:', p.label, e);
        }
      }
      this.batchExporting = false;
      this.$nextTick(() => lucide.createIcons());
      if (fail === 0) {
        Toast.success('批量导出完成,共 ' + ok + ' 项');
        this.batchModal = false;
      } else {
        Toast.warning('批量导出完成:成功 ' + ok + ' 项,失败 ' + fail + ' 项');
      }
    },

    /** 按预设参数执行单次导出(批量导出内部调用) */
    async _execPresetExport(p, baseDir) {
      const params = p.params || {};
      const fmt = params.format || 'xlsx';
      const type = params.type || '';
      // 报告类预设走报告 API
      if (type === 'project' || params.period === 'weekly') {
        const path = this.reportPath || (baseDir + 'project_report.' + (fmt === 'docx' ? 'docx' : 'pdf'));
        await API.post('/api/system/report', {
          report_type: 'project_summary',
          params: { start: this.reportParams.start, end: this.reportParams.end },
          file_path: path
        });
        this.lastReportPath = path;
        return;
      }
      // 数据类预设走导出 API
      const scope = this._mapScope(type);
      const ext = fmt === 'xlsx' ? 'xlsx' : (fmt === 'pdf' ? 'pdf' : (fmt === 'zip' ? 'zip' : 'csv'));
      const path = this.outputPath || (baseDir + (type || 'export') + '.' + ext);
      await API.post('/api/system/export', {
        data: scope,
        file_path: path,
        format: fmt === 'xlsx' ? 'excel' : (fmt === 'docx' ? 'word' : fmt)
      });
    },

    /** 把预设 type 映射为后端 /api/system/export 的 data 参数 */
    _mapScope(type) {
      const map = {
        calc_history: 'history',
        quotation: 'quotations',
        project: 'projects',
        material: 'materials',
        drawing: 'drawings'
      };
      return map[type] || type || 'materials';
    },

    /* ===== 最近导出历史 ===== */

    _recordHistory(params) {
      if (!window.SmartHistory) return;
      SmartHistory.record('export_center', params, '', { source: 'export' });
      this._refreshRecent();
    },

    _refreshRecent() {
      if (!window.SmartHistory) { this.recentList = []; return; }
      this.recentList = SmartHistory.recent('export_center', '', 5);
      this.$nextTick(() => lucide.createIcons());
    },

    formatHistoryTime(ts) {
      return window.SmartHistory ? SmartHistory.formatTime(ts) : '';
    },

    /** 点击历史芯片,回填到当前表单 */
    refillRecent(it) {
      if (!it || !it.params) return;
      const p = it.params;
      if (p.format === 'xlsx') this.format = 'excel';
      else if (p.format === 'docx') this.format = 'word';
      else if (p.format) this.format = p.format;
      if (p.type) this._mapExportTypeToScope(p.type);
      if (p.path && !this.outputPath) this.outputPath = p.path;
      Toast.success('已回填历史导出配置');
      this.$nextTick(() => lucide.createIcons());
    },

    clearHistory() {
      if (!confirm('确认清空最近导出历史？')) return;
      if (window.SmartHistory) SmartHistory.clear('export_center');
      this._refreshRecent();
      Toast.success('历史已清空');
    },

    /* ===== 问 AI 推荐导出方案 ===== */

    askAI() {
      if (!window.SmartAIButton) return;
      const params = {
        format: this.format,
        dataScope: this.dataScope,
        reportType: this.reportType,
        outputPath: this.outputPath,
        batchSelected: Array.from(this.batchSet)
      };
      const question = '请根据当前导出中心的状态(数据范围=' + this.dataScope +
        ',格式=' + this.format + ',报告类型=' + (this.reportType || '未选') +
        '),推荐最合适的导出方案与文件组织建议';
      SmartAIButton.open('export_center', params, '', question);
    }
  };
}
window.exportCenterPage = exportCenterPage;
