/* 端子图纸库页面 */

const TERMINAL_SERIES_DATA = {
  "110": { id: "110", name: "110系列", subtitle: "微电流信号与传感器", insert_width: 2.8, insert_thickness: 0.3, rated_current: "3A", wire_range: "0.3~0.5", temperature_range: "-40℃~+105℃", mating_cycles: "≥5000次" },
  "187": { id: "187", name: "187系列", subtitle: "中小电流信号与辅助电源", insert_width: 4.75, insert_thickness: 0.35, rated_current: "8-10A", wire_range: "0.5~1.5", temperature_range: "-40℃~+125℃", mating_cycles: "≥5000次" },
  "205": { id: "205", name: "205系列", subtitle: "欧规辅助电源", insert_width: 5.2, insert_thickness: 0.35, rated_current: "12A", wire_range: "0.5~1.5", temperature_range: "-40℃~+125℃", mating_cycles: "≥5000次" },
  "250": { id: "250", name: "250系列", subtitle: "主力电源与电机驱动", insert_width: 6.35, insert_thickness: 0.40, rated_current: "15-20A", wire_range: "0.5~4.0", temperature_range: "-40℃~+150℃", mating_cycles: "≥10000次" },
  "312": { id: "312", name: "312系列", subtitle: "大电流主干供电", insert_width: 7.92, insert_thickness: 0.50, rated_current: "30-40A", wire_range: "2.5~6.0", temperature_range: "-40℃~+150℃", mating_cycles: "≥10000次" },
  "375": { id: "375", name: "375系列", subtitle: "超大电流总电源", insert_width: 9.5, insert_thickness: 0.60, rated_current: "40-60A", wire_range: "4.0~10.0", temperature_range: "-40℃~+150℃", mating_cycles: "≥10000次" },
};

function terminalDrawingLibrary() {
  return {
    allDrawings: [],
    filteredDrawings: [],
    seriesList: [],
    categoryTree: [],
    activeSeries: '',
    activeDrawingType: '',
    viewMode: 'grid',
    filterType: '',
    filterTerminalType: '',
    filterMaterial: '',
    filterCurrent: '',
    filterKeyword: '',
    viewerOpen: false,
    viewerDrawing: null,
    openDesigner: false,
    designerParams: {
      series: '250',
      type: 'male',
      insert_width: 6.35,
      insert_thickness: 0.40,
      total_length: 21.0,
      lock_bump_height: 0.5,
      material: '磷铜镀银',
      plating: '镀银',
    },
    designerPreviewSvg: '',

    async init() {
      await this.loadAllDrawings();
      this.buildSeriesList();
      this.buildCategoryTree();
      this._loadFilterFromStorage();
    },

    _loadFilterFromStorage() {
      try {
        const saved = sessionStorage.getItem('terminal_drawings_filter');
        if (saved) {
          const filter = JSON.parse(saved);
          if (filter.series && TERMINAL_SERIES_DATA[filter.series]) {
            this.activeSeries = filter.series;
            this.applyFilter();
          }
          sessionStorage.removeItem('terminal_drawings_filter');
        }
      } catch (e) {}
    },

    goToHandbook() {
      let seriesId = this.activeSeries;
      if (seriesId) {
        try {
          sessionStorage.setItem('furniture_terminal_series', JSON.stringify({ series: seriesId }));
        } catch (e) {}
      }
      if (window.App && App.navigate) {
        App.navigate('furniture_terminal_handbook');
      } else {
        location.hash = '#/furniture_terminal_handbook';
      }
    },

    get totalDrawings() {
      return this.allDrawings.length;
    },

    countByType(type) {
      return this.allDrawings.filter(d => d.type === type).length;
    },

    ratioByType(type) {
      const total = this.allDrawings.length;
      if (!total) return '0%';
      const v = Math.round((this.countByType(type) / total) * 100);
      return v + '%';
    },

    get activeSeriesInfo() {
      return TERMINAL_SERIES_DATA[this.activeSeries] || null;
    },

    async loadAllDrawings() {
      try {
        const data = await API.get('/api/drawing', { limit: 500 });
        const list = this._asArray(data);
        this.allDrawings = list.map(d => {
          const seriesMatch = d.name ? d.name.match(/^(\d{3})系列/) : null;
          const series = d.series || (seriesMatch ? seriesMatch[1] : '');
          let type = d.type || '';
          if (!type) {
            if (d.name && d.name.includes('零件图')) type = '零件图';
            else if (d.name && d.name.includes('装配图')) type = '装配图';
            else if (d.name && d.name.includes('排样图')) type = '排样图';
            else if (d.name && d.name.includes('检验图')) type = '检验图';
          }
          let terminalType = '';
          if (d.name && d.name.includes('公端')) terminalType = '公端';
          else if (d.name && d.name.includes('母端')) terminalType = '母端';
          else if (d.name && (d.name.includes('OT') || d.name.includes('U型') || d.name.includes('管型'))) terminalType = '辅助';
          return { ...d, series, type, terminalType };
        });
        this.applyFilter();
      } catch (e) {
        this.allDrawings = [];
        this.filteredDrawings = [];
      }
    },

    buildSeriesList() {
      this.seriesList = Object.keys(TERMINAL_SERIES_DATA).map(id => {
        const count = this.allDrawings.filter(d => d.series === id).length;
        return { ...TERMINAL_SERIES_DATA[id], count };
      });
    },

    buildCategoryTree() {
      const typeGroups = [
        { name: '零件图', icon: 'cog', items: [
          { id: 'male_part', name: '公端零件图', icon: 'arrow-right', count: this.allDrawings.filter(d => d.type === '零件图' && d.terminalType === '公端').length },
          { id: 'female_part', name: '母端零件图', icon: 'arrow-left', count: this.allDrawings.filter(d => d.type === '零件图' && d.terminalType === '母端').length },
        ]},
        { name: '装配图', icon: 'puzzle', items: [
          { id: 'assembly', name: '公母端装配图', icon: 'link', count: this.allDrawings.filter(d => d.type === '装配图').length },
        ]},
        { name: '工艺图', icon: 'layers', items: [
          { id: 'strip', name: '料带排样图', icon: 'grid-3x3', count: this.allDrawings.filter(d => d.type === '排样图').length },
          { id: 'inspection', name: '尺寸检验图', icon: 'ruler', count: this.allDrawings.filter(d => d.type === '检验图').length },
        ]},
        { name: '辅助端子', icon: 'wrench', items: [
          { id: 'ot_ring', name: 'OT环形端子', icon: 'circle', count: this.allDrawings.filter(d => d.terminalType === '辅助' && d.name && d.name.includes('OT')).length },
          { id: 'u_fork', name: 'U型叉形端子', icon: 'git-branch', count: this.allDrawings.filter(d => d.terminalType === '辅助' && d.name && d.name.includes('U型')).length },
          { id: 'tube', name: '管型端子', icon: 'minus', count: this.allDrawings.filter(d => d.terminalType === '辅助' && d.name && d.name.includes('管型')).length },
        ]},
      ];

      this.categoryTree = typeGroups.map((g, idx) => ({
        ...g,
        expanded: idx === 0,
        count: g.items.reduce((s, it) => s + it.count, 0),
      }));
    },

    selectSeries(seriesId) {
      this.activeSeries = this.activeSeries === seriesId ? '' : seriesId;
      this.applyFilter();
    },

    selectDrawingType(typeId) {
      this.activeDrawingType = this.activeDrawingType === typeId ? '' : typeId;
      this.applyFilter();
    },

    applyFilter() {
      let result = [...this.allDrawings];

      if (this.activeSeries) {
        result = result.filter(d => d.series === this.activeSeries);
      }

      if (this.activeDrawingType) {
        const typeMap = {
          'male_part': { type: '零件图', terminalType: '公端' },
          'female_part': { type: '零件图', terminalType: '母端' },
          'assembly': { type: '装配图' },
          'strip': { type: '排样图' },
          'inspection': { type: '检验图' },
          'ot_ring': { terminalType: '辅助', nameKeyword: 'OT' },
          'u_fork': { terminalType: '辅助', nameKeyword: 'U型' },
          'tube': { terminalType: '辅助', nameKeyword: '管型' },
        };
        const filter = typeMap[this.activeDrawingType];
        if (filter) {
          if (filter.type) result = result.filter(d => d.type === filter.type);
          if (filter.terminalType) result = result.filter(d => d.terminalType === filter.terminalType);
          if (filter.nameKeyword) result = result.filter(d => d.name && d.name.includes(filter.nameKeyword));
        }
      }

      if (this.filterType) {
        result = result.filter(d => d.type === this.filterType);
      }
      if (this.filterTerminalType) {
        result = result.filter(d => d.terminalType === this.filterTerminalType);
      }
      if (this.filterKeyword) {
        const kw = this.filterKeyword.toLowerCase();
        result = result.filter(d => (d.name || '').toLowerCase().includes(kw));
      }

      this.filteredDrawings = result;
    },

    resetFilter() {
      this.filterType = '';
      this.filterTerminalType = '';
      this.filterMaterial = '';
      this.filterCurrent = '';
      this.filterKeyword = '';
      this.activeSeries = '';
      this.activeDrawingType = '';
      this.applyFilter();
    },

    isDxfFile(d) {
      return d && d.file_path && d.file_path.toLowerCase().endsWith('.dxf');
    },

    isStlFile(d) {
      return d && d._3d_stl_path != null;
    },

    async to3dDrawing(d, event) {
      if (event) { event.stopPropagation(); }
      if (!d || !d.id) return;
      // 设置加载状态
      d._3d_loading = true;
      try {
        const result = await API.post('/api/drawing/' + d.id + '/to3d', {});
        const data = result && result.data ? result.data : result;
        if (data && data.success) {
          d._3d_stl_path = data.stl_url;
          d._3d_facets = data.facet_count;
          d._3d_bbox = data.bounding_box;
          d._3d_loading = false;
          // 导航到 3D 可视化页面，加载 STL 模型
          this._open3dViewer(d, data);
        } else {
          console.error('3D 转换失败:', data && data.error);
          d._3d_loading = false;
        }
      } catch (e) {
        console.error('3D 转换请求失败:', e);
        d._3d_loading = false;
      }
    },

    _open3dViewer(d, data) {
      // 保存 3D 模型信息到 sessionStorage，供 3D 可视化页面使用
      try {
        sessionStorage.setItem('drawing_3d_model', JSON.stringify({
          name: d.name,
          stl_url: data.stl_url,
          bounding_box: data.bounding_box,
          facet_count: data.facet_count,
          thickness: data.thickness,
          outline_count: data.outline_count,
        }));
      } catch (e) {}
      // 导航到 3D 可视化页面
      if (window.App && App.navigate) {
        App.navigate('mold_3d_visualization');
      } else {
        window.open('/#/mold_3d_visualization', '_blank');
      }
    },

    openViewer(drawing) {
      this.viewerDrawing = drawing;
      this.viewerOpen = true;
    },

    closeViewer() {
      this.viewerOpen = false;
      this.viewerDrawing = null;
    },

    async downloadDrawing(d) {
      if (!d) return;
      try {
        // 后端路由是 /api/drawing/<did>/download
      window.open('/api/drawing/' + d.id + '/download', '_blank');
      } catch (e) {}
    },

    goToDesigner(d) {
      this.viewerOpen = false;
      this.openDesigner = true;
      if (d && d.series) {
        this.designerParams.series = d.series;
        const info = TERMINAL_SERIES_DATA[d.series];
        if (info) {
          this.designerParams.insert_width = info.insert_width;
          this.designerParams.insert_thickness = info.insert_thickness;
        }
      }
    },

    resetDesigner() {
      const info = TERMINAL_SERIES_DATA[this.designerParams.series];
      if (info) {
        this.designerParams.insert_width = info.insert_width;
        this.designerParams.insert_thickness = info.insert_thickness;
      }
      this.designerPreviewSvg = '';
    },

    async generatePreview() {
      const p = this.designerParams;
      try {
        const result = await API.post('/api/terminal_designer/generate', {
          type: p.type,
          series: p.series,
          insert_width: p.insert_width,
          insert_thickness: p.insert_thickness,
          total_length: p.total_length,
          lock_bump_height: p.lock_bump_height,
          material: p.material,
          scale: 22,
        });
        const svg = result && result.data ? result.data.svg : (result && result.svg ? result.svg : null);
        if (svg) {
          this.designerPreviewSvg = svg;
        }
      } catch (e) {
        console.warn('后端生成失败，使用前端预览:', e);
        this._generateFallbackPreview();
      }
    },

    _generateFallbackPreview() {
      const p = this.designerParams;
      const seriesData = TERMINAL_SERIES_DATA[p.series];
      const W = 600, H = 350;
      const scale = 25;
      const iw = p.insert_width * scale;
      const tl = p.total_length * scale;
      const y0 = H / 2;

      let svg = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ' + W + ' ' + H + '" style="width:100%;height:100%;">';
      svg += '<rect width="' + W + '" height="' + H + '" fill="white"/>';

      if (p.type === 'male') {
        const x0 = 60;
        let d = 'M ' + x0 + ' ' + (y0 - iw/2) + ' ';
        d += 'L ' + (x0 + tl*0.35) + ' ' + (y0 - iw/2) + ' ';
        d += 'L ' + (x0 + tl*0.45) + ' ' + (y0 - iw/2 - 5) + ' ';
        d += 'L ' + (x0 + tl*0.6) + ' ' + (y0 - iw*0.8) + ' ';
        d += 'L ' + (x0 + tl) + ' ' + (y0 - iw*0.6) + ' ';
        d += 'L ' + (x0 + tl) + ' ' + (y0 + iw*0.6) + ' ';
        d += 'L ' + (x0 + tl*0.6) + ' ' + (y0 + iw*0.8) + ' ';
        d += 'L ' + (x0 + tl*0.45) + ' ' + (y0 + iw/2 + 5) + ' ';
        d += 'L ' + (x0 + tl*0.35) + ' ' + (y0 + iw/2) + ' ';
        d += 'L ' + x0 + ' ' + (y0 + iw/2) + ' Z';
        svg += '<path d="' + d + '" fill="#bbdefb" stroke="#1565c0" stroke-width="2"/>';
        const lb = p.lock_bump_height * scale;
        svg += '<path d="M ' + (x0 + tl*0.25) + ' ' + (y0 - iw/2) + ' q 3 -' + lb + ' 6 0" fill="none" stroke="#c62828" stroke-width="1.5"/>';
        svg += '<path d="M ' + (x0 + tl*0.25) + ' ' + (y0 + iw/2) + ' q 3 ' + lb + ' 6 0" fill="none" stroke="#c62828" stroke-width="1.5"/>';
        svg += '<line x1="' + (x0 - 10) + '" y1="' + y0 + '" x2="' + (x0 + tl + 10) + '" y2="' + y0 + '" stroke="#0d47a1" stroke-width="1" stroke-dasharray="6,3"/>';
        svg += '<text x="' + (x0 + tl/2) + '" y="' + 30 + '" text-anchor="middle" font-family="Microsoft YaHei" font-size="14" fill="#1565c0" font-weight="bold">公端零件图 - ' + p.series + '系列</text>';
        svg += '<text x="' + (x0 + tl/2) + '" y="' + 50 + '" text-anchor="middle" font-family="Microsoft YaHei" font-size="11" fill="#666">' + p.material + ' · 插片宽 ' + p.insert_width + 'mm · 料厚 ' + p.insert_thickness + 'mm</text>';
        svg += '<line x1="' + x0 + '" y1="' + (y0 + iw/2 + 30) + '" x2="' + (x0 + tl) + '" y2="' + (y0 + iw/2 + 30) + '" stroke="#d32f2f" stroke-width="1"/>';
        svg += '<text x="' + (x0 + tl/2) + '" y="' + (y0 + iw/2 + 25) + '" text-anchor="middle" font-family="Consolas" font-size="10" fill="#d32f2f">总长 ' + p.total_length + ' mm</text>';
        svg += '<line x1="' + (x0 - 30) + '" y1="' + (y0 - iw/2) + '" x2="' + (x0 - 30) + '" y2="' + (y0 + iw/2) + '" stroke="#d32f2f" stroke-width="1"/>';
        svg += '<text x="' + (x0 - 35) + '" y="' + y0 + '" text-anchor="end" font-family="Consolas" font-size="10" fill="#d32f2f" transform="rotate(-90 ' + (x0 - 35) + ' ' + y0 + ')">宽 ' + p.insert_width + ' mm</text>';
      } else if (p.type === 'female') {
        const x0 = 60;
        const body_od = iw + 18;
        let d = 'M ' + x0 + ' ' + (y0 - (iw+2)/2) + ' ';
        d += 'L ' + (x0 + 5) + ' ' + (y0 - (iw+2)/2 - 3) + ' ';
        d += 'L ' + (x0 + tl*0.2) + ' ' + (y0 - body_od/2) + ' ';
        d += 'L ' + (x0 + tl*0.55) + ' ' + (y0 - body_od/2) + ' ';
        d += 'L ' + (x0 + tl) + ' ' + (y0 - body_od*0.45) + ' ';
        d += 'L ' + (x0 + tl) + ' ' + (y0 + body_od*0.45) + ' ';
        d += 'L ' + (x0 + tl*0.55) + ' ' + (y0 + body_od/2) + ' ';
        d += 'L ' + (x0 + tl*0.2) + ' ' + (y0 + body_od/2) + ' ';
        d += 'L ' + (x0 + 5) + ' ' + (y0 + (iw+2)/2 + 3) + ' ';
        d += 'L ' + x0 + ' ' + (y0 + (iw+2)/2) + ' Z';
        svg += '<path d="' + d + '" fill="#c8e6c9" stroke="#2e7d32" stroke-width="2"/>';
        const sp_x = x0 + tl*0.25;
        const sp_w = tl*0.2;
        svg += '<path d="M ' + sp_x + ' ' + (y0 - (iw+2)/2 + 3) + ' q ' + (sp_w/3) + ' -2.5 ' + (sp_w/3*2) + ' 0 q ' + (sp_w/3) + ' 2.5 ' + (sp_w/3) + ' 0" fill="none" stroke="#c62828" stroke-width="1.5"/>';
        svg += '<path d="M ' + sp_x + ' ' + (y0 + (iw+2)/2 - 3) + ' q ' + (sp_w/3) + ' 2.5 ' + (sp_w/3*2) + ' 0 q ' + (sp_w/3) + ' -2.5 ' + (sp_w/3) + ' 0" fill="none" stroke="#c62828" stroke-width="1.5"/>';
        svg += '<line x1="' + (x0 - 10) + '" y1="' + y0 + '" x2="' + (x0 + tl + 10) + '" y2="' + y0 + '" stroke="#1b5e20" stroke-width="1" stroke-dasharray="6,3"/>';
        svg += '<text x="' + (x0 + tl/2) + '" y="' + 30 + '" text-anchor="middle" font-family="Microsoft YaHei" font-size="14" fill="#2e7d32" font-weight="bold">母端零件图 - ' + p.series + '系列</text>';
        svg += '<text x="' + (x0 + tl/2) + '" y="' + 50 + '" text-anchor="middle" font-family="Microsoft YaHei" font-size="11" fill="#666">' + p.material + ' · 插口宽 ' + p.insert_width + 'mm</text>';
      } else {
        const male_len = tl * 0.8;
        const overlap = male_len * 0.4;
        const male_x = 80;
        const female_x = male_x + male_len - overlap;
        const female_len = tl;
        const body_od = iw + 14;
        svg += '<rect x="' + male_x + '" y="' + (y0 - iw/2) + '" width="' + male_len + '" height="' + iw + '" fill="#bbdefb" stroke="#1565c0" stroke-width="2"/>';
        svg += '<rect x="' + female_x + '" y="' + (y0 - body_od/2) + '" width="' + female_len + '" height="' + body_od + '" fill="#c8e6c9" stroke="#2e7d32" stroke-width="2" fill-opacity="0.6"/>';
        svg += '<rect x="' + (female_x + 5) + '" y="' + (y0 - iw/2 - 1) + '" width="' + (female_len*0.3) + '" height="' + (iw + 2) + '" fill="#ffeb3b" fill-opacity="0.5" stroke="#f9a825" stroke-width="1.5"/>';
        svg += '<line x1="' + (male_x - 10) + '" y1="' + y0 + '" x2="' + (female_x + female_len + 10) + '" y2="' + y0 + '" stroke="#666" stroke-width="1" stroke-dasharray="6,3"/>';
        svg += '<text x="' + (male_x + male_len/2) + '" y="' + (y0 - iw/2 - 10) + '" text-anchor="middle" font-size="11" fill="#1565c0">公端</text>';
        svg += '<text x="' + (female_x + female_len/2) + '" y="' + (y0 - body_od/2 - 10) + '" text-anchor="middle" font-size="11" fill="#2e7d32">母端</text>';
        svg += '<text x="' + (female_x + 5 + female_len*0.15) + '" y="' + (y0 - iw/2 - 8) + '" text-anchor="middle" font-size="9" fill="#e65100">接触区</text>';
        svg += '<text x="' + ((male_x + female_x + female_len)/2) + '" y="' + 30 + '" text-anchor="middle" font-family="Microsoft YaHei" font-size="14" fill="#1565c0" font-weight="bold">公母端装配图 - ' + p.series + '系列</text>';
        svg += '<text x="' + ((male_x + female_x + female_len)/2) + '" y="' + 50 + '" text-anchor="middle" font-family="Microsoft YaHei" font-size="11" fill="#666">插接状态 · 双弧弹性接触 · ' + (seriesData ? seriesData.rated_current : '') + '</text>';
      }

      svg += '</svg>';
      this.designerPreviewSvg = svg;
    },

    exportDrawing() {
      if (!this.designerPreviewSvg) {
        this.generatePreview();
        return;
      }
      const blob = new Blob([this.designerPreviewSvg], { type: 'image/svg+xml' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = this.designerParams.series + '-' + this.designerParams.type + '-design.svg';
      a.click();
      URL.revokeObjectURL(url);
    },

    handleImgError(e) {
      const target = e.target;
      // 不隐藏图片，只显示 fallback 文本
      const parent = target.parentElement;
      if (parent && !parent.querySelector('.img-fallback')) {
        const fb = document.createElement('div');
        fb.className = 'img-fallback';
        fb.style.cssText = 'width:100%;height:100%;display:flex;align-items:center;justify-content:center;background:#f5f5f5;color:#999;font-size:12px;';
        fb.textContent = 'SVG 预览';
        parent.appendChild(fb);
      }
    },

    drawingPreviewUrl(d) {
      if (!d) return '';
      // 用 id 作为缓存破坏参数，避免 SVG Content-Type 缓存问题
      // 后端路由是 /api/drawing/<did>/preview，注意路径顺序
      return '/api/drawing/' + d.id + '/preview?_=' + d.id;
    },

    formatSize(bytes) {
      if (!bytes) return '0 B';
      if (bytes < 1024) return bytes + ' B';
      if (bytes < 1024*1024) return (bytes/1024).toFixed(1) + ' KB';
      return (bytes/1024/1024).toFixed(2) + ' MB';
    },

    formatTime(t) {
      if (!t) return '-';
      const d = new Date(t);
      if (isNaN(d.getTime())) return t;
      return d.getFullYear() + '-' + String(d.getMonth()+1).padStart(2,'0') + '-' + String(d.getDate()).padStart(2,'0') + ' ' + String(d.getHours()).padStart(2,'0') + ':' + String(d.getMinutes()).padStart(2,'0');
    },

    _asArray(data) {
      if (!data) return [];
      if (Array.isArray(data)) return data;
      if (data.drawings) return data.drawings;
      if (data.data) return Array.isArray(data.data) ? data.data : [];
      if (data.items) return data.items;
      return [];
    },
  };
}
