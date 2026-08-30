/* ============================================================
   工程计算页面 —— engineeringPage()
   深蓝科技风 v4.0 · 智能组件全覆盖
   调用 API：
     GET  /api/calc/types
     POST /api/calc/calculate     （统一入口，覆盖全部 18 种类型）
     POST /api/calc/validate-value
     POST /api/calc/validate-material
     GET  /api/calc/history?limit=20
     POST /api/calc/history
   ============================================================ */

const CALC_TYPE_FIELDS = {
  // 1. 冲裁力
  punch_force: [
    { name: 'thickness', label: '料厚', unit: 'mm', required: true, min: 0.01, max: 20, group: 'basic' },
    { name: 'perimeter', label: '冲裁周长', unit: 'mm', required: true, min: 0.1, group: 'basic' },
    { name: 'shear_strength', label: '抗剪强度', unit: 'MPa', required: true, min: 10, group: 'mech' },
    { name: 'material', label: '材料牌号', placeholder: 'SPCC', group: 'mech' }
  ],
  // 2. 弯曲力
  bending_force: [
    { name: 'thickness', label: '料厚', unit: 'mm', required: true, min: 0.01, group: 'basic' },
    { name: 'width', label: '弯曲线长度', unit: 'mm', required: true, min: 0.1, group: 'basic' },
    { name: 'tensile_strength', label: '抗拉强度', unit: 'MPa', required: true, min: 10, group: 'mech' },
    { name: 'die_opening', label: '下模开口', unit: 'mm', required: true, min: 0.1, group: 'mech' },
    { name: 'bend_type', label: '弯曲类型', placeholder: 'V/U', required: true, group: 'mech' },
    { name: 'material', label: '材料牌号', placeholder: 'SPCC', group: 'mech' }
  ],
  // 3. 拉伸力
  drawing_force: [
    { name: 'thickness', label: '料厚', unit: 'mm', required: true, min: 0.01, group: 'basic' },
    { name: 'draw_diameter', label: '拉伸直径', unit: 'mm', required: true, min: 0.1, group: 'basic' },
    { name: 'draw_depth', label: '拉伸深度', unit: 'mm', required: true, min: 0.1, group: 'basic' },
    { name: 'material', label: '材料牌号', placeholder: 'SPCC', group: 'mech' }
  ],
  // 4. 回弹预测
  springback: [
    { name: 'thickness', label: '料厚', unit: 'mm', required: true, min: 0.01, group: 'basic' },
    { name: 'bend_angle', label: '弯曲角度', unit: '°', required: true, min: 0, max: 180, group: 'basic' },
    { name: 'bend_radius', label: '内弯曲半径', unit: 'mm', required: true, min: 0, group: 'mech' },
    { name: 'material', label: '材料牌号', required: true, group: 'mech' }
  ],
  // 5. 凸模强度校核
  punch_strength: [
    { name: 'punch_area', label: '凸模截面积', unit: 'mm²', required: true, min: 0.1, group: 'basic' },
    { name: 'punch_length', label: '凸模长度', unit: 'mm', required: true, min: 1, group: 'basic' },
    { name: 'material_shear', label: '材料抗剪', unit: 'MPa', required: true, min: 10, group: 'mech' },
    { name: 'force', label: '冲压力', unit: 'kN', required: true, min: 0.1, group: 'mech' },
    { name: 'material', label: '凸模材料', placeholder: '默认', group: 'mech' }
  ],
  // 6. 凹模尺寸
  die_size: [
    { name: 'edge_perimeter', label: '刃口周长', unit: 'mm', required: true, min: 0.1, group: 'basic' },
    { name: 'thickness', label: '料厚', unit: 'mm', required: true, min: 0.01, group: 'basic' },
    { name: 'material', label: '材料牌号', placeholder: 'SPCC', group: 'mech' }
  ],
  // 7. 凸模长度
  punch_length: [
    { name: 'die_thickness', label: '固定板厚', unit: 'mm', required: true, min: 1, group: 'basic' },
    { name: 'pad_plate_thickness', label: '垫板厚', unit: 'mm', required: true, min: 1, group: 'basic' },
    { name: 'stripper_thickness', label: '卸料板厚', unit: 'mm', required: true, min: 1, group: 'basic' },
    { name: 'guide_length', label: '导向长度', unit: 'mm', required: true, min: 1, group: 'basic' }
  ],
  // 8. 弹簧选型
  spring_selection: [
    { name: 'force', label: '需求力', unit: 'N', required: true, min: 1, group: 'basic' },
    { name: 'stroke', label: '行程', unit: 'mm', required: true, min: 0.1, group: 'basic' },
    { name: 'spring_type', label: '弹簧类型', placeholder: '矩形螺旋/聚氨酯/氮气', required: true, group: 'mech' }
  ],
  // 9. 导柱间隙
  guide_clearance: [
    { name: 'post_diameter', label: '导柱直径', unit: 'mm', required: true, min: 1, group: 'basic' },
    { name: 'fit_type', label: '配合类型', placeholder: 'H7/h6', required: true, group: 'mech' }
  ],
  // 10. 卸料板厚度
  stripper_thickness: [
    { name: 'force', label: '卸料力', unit: 'N', required: true, min: 1, group: 'basic' },
    { name: 'stripper_type', label: '卸料类型', placeholder: 'fixed/movable', required: true, group: 'mech' }
  ],
  // 11. 闭合高度
  closing_height: [
    { name: 'die_height', label: '凹模高', unit: 'mm', required: true, min: 1, group: 'basic' },
    { name: 'punch_height', label: '凸模高', unit: 'mm', required: true, min: 1, group: 'basic' },
    { name: 'stripper_height', label: '卸料板高', unit: 'mm', required: true, min: 1, group: 'basic' }
  ],
  // 12. 压印力
  coining_force: [
    { name: 'thickness', label: '料厚', unit: 'mm', required: true, min: 0.01, group: 'basic' },
    { name: 'coining_area', label: '压印面积', unit: 'mm²', required: true, min: 0.1, group: 'basic' },
    { name: 'coining_depth', label: '压印深度', unit: 'mm', required: true, min: 0.01, group: 'mech' },
    { name: 'coining_ratio', label: '压印比', placeholder: '0.3', required: true, group: 'mech' },
    { name: 'material', label: '材料牌号', placeholder: 'SPCC', group: 'mech' }
  ],
  // 13. 翻边力
  flange_force: [
    { name: 'thickness', label: '料厚', unit: 'mm', required: true, min: 0.01, group: 'basic' },
    { name: 'hole_diameter', label: '预制孔径', unit: 'mm', required: true, min: 0.1, group: 'basic' },
    { name: 'flange_height', label: '翻边高度', unit: 'mm', required: true, min: 0.1, group: 'basic' },
    { name: 'safety_factor', label: '安全系数', placeholder: '1.3', required: true, group: 'mech' },
    { name: 'material', label: '材料牌号', placeholder: 'SPCC', group: 'mech' }
  ],
  // 14. 压筋力
  rib_force: [
    { name: 'thickness', label: '料厚', unit: 'mm', required: true, min: 0.01, group: 'basic' },
    { name: 'rib_width', label: '筋宽', unit: 'mm', required: true, min: 0.1, group: 'basic' },
    { name: 'rib_length', label: '筋长', unit: 'mm', required: true, min: 0.1, group: 'basic' },
    { name: 'rib_height', label: '筋高', unit: 'mm', required: true, min: 0.01, group: 'mech' },
    { name: 'safety_factor', label: '安全系数', placeholder: '1.3', required: true, group: 'mech' },
    { name: 'material', label: '材料牌号', placeholder: 'SPCC', group: 'mech' }
  ],
  // 15. 模具寿命
  die_life: [
    { name: 'die_material', label: '模具材料', required: true, placeholder: 'Cr12MoV/SKD11/DC53', group: 'basic' },
    { name: 'sheet_material', label: '被冲材料', placeholder: 'SPCC', required: true, group: 'basic' },
    { name: 'thickness', label: '料厚', unit: 'mm', required: true, min: 0.01, group: 'basic' },
    { name: 'speed', label: '冲压速度', unit: '次/分', required: true, min: 1, group: 'mech' },
    { name: 'die_type', label: '模具类型', placeholder: 'blanking/forming', required: true, group: 'mech' }
  ],
  // 16. 折弯展开
  bend_unfold: [
    { name: 'thickness', label: '料厚', unit: 'mm', required: true, min: 0.01, group: 'basic' },
    { name: 'bend_angle', label: '弯曲角度', unit: '°', required: true, min: 0, max: 180, group: 'basic' },
    { name: 'bend_radius', label: '内弯曲半径', unit: 'mm', required: true, min: 0, group: 'basic' },
    { name: 'bend_length', label: '直边1长度', unit: 'mm', required: true, min: 0.1, group: 'mech' },
    { name: 'material', label: '材料牌号', required: true, group: 'mech' }
  ],
  // 17. 拉伸展开
  draw_unfold: [
    { name: 'draw_diameter', label: '拉伸直径', unit: 'mm', required: true, min: 0.1, group: 'basic' },
    { name: 'draw_depth', label: '拉伸深度', unit: 'mm', required: true, min: 0.1, group: 'basic' }
  ],
  // 18. 表达式计算
  expression: [
    { name: 'expression', label: '表达式', placeholder: '如 3.14*20*20/4', required: true, group: 'basic' }
  ]
};

const RESULT_LABELS = {
  force: '冲压力', punch_force: '冲裁力', bending_force: '弯曲力',
  unfolded_length: '展开长度', unfold_length: '展开长度',
  springback_angle: '回弹角', springback: '回弹量',
  life: '寿命', cycles: '冲次', die_life: '模具寿命',
  weight: '重量', area: '面积', volume: '体积',
  stress: '应力', strain: '应变',
  material_cost: '材料费', total_cost: '总成本',
  power: '功率', torque: '扭矩',
  center: '压力中心', center_x: '中心X', center_y: '中心Y',
  margin: '搭边', utilization: '材料利用率',
  force_tonnage: '吨位', tonnage: '吨位'
};

// ============================================================
// 工程计算场景模板（按计算类型分组，一键填入典型工况）
// ============================================================
const ENGINEERING_SCENES = {
  punch_force: [
    { key: 'auto_terminal', label: '汽车端子',   icon: 'cable',        desc: '0.8mm C5191 / 周长 60',  params: { thickness: 0.8, perimeter: 60,  shear_strength: 380, material: 'C5191' } },
    { key: 'connector',     label: '连接器端子', icon: 'plug',         desc: '0.5mm C2680 / 周长 40',  params: { thickness: 0.5, perimeter: 40,  shear_strength: 350, material: 'C2680' } },
    { key: 'appliance',     label: '家电外壳',   icon: 'refrigerator', desc: '1.0mm SPCC / 周长 300',  params: { thickness: 1.0, perimeter: 300, shear_strength: 320, material: 'SPCC' } },
    { key: 'thick_plate',   label: '厚板冲裁',   icon: 'box',          desc: '3.0mm Q235 / 周长 200',  params: { thickness: 3.0, perimeter: 200, shear_strength: 400, material: 'Q235' } }
  ],
  bending_force: [
    { key: 'auto_terminal', label: '汽车端子',   icon: 'cable',        desc: '0.8mm C5191 / 宽 12', params: { thickness: 0.8, width: 12, tensile_strength: 700, die_opening: 8,  bend_type: 'V', material: 'C5191' } },
    { key: 'connector',     label: '连接器端子', icon: 'plug',         desc: '0.5mm C2680 / 宽 8',  params: { thickness: 0.5, width: 8,  tensile_strength: 420, die_opening: 6,  bend_type: 'V', material: 'C2680' } },
    { key: 'bracket',       label: '支架件',     icon: 'frame',        desc: '1.5mm SPCC / 宽 40',  params: { thickness: 1.5, width: 40, tensile_strength: 420, die_opening: 24, bend_type: 'V', material: 'SPCC' } }
  ],
  drawing_force: [
    { key: 'cup_shallow', label: '浅拉伸圆筒', icon: 'circle-dot', desc: '1.0mm SPCC / Φ50 / 深 20', params: { thickness: 1.0, draw_diameter: 50, draw_depth: 20, material: 'SPCC' } },
    { key: 'cup_deep',    label: '深拉伸',     icon: 'cylinder',   desc: '1.2mm SPCC / Φ80 / 深 60', params: { thickness: 1.2, draw_diameter: 80, draw_depth: 60, material: 'SPCC' } },
    { key: 'box_draw',    label: '盒形件',     icon: 'box',        desc: '1.0mm SPCC / Φ100 / 深 30', params: { thickness: 1.0, draw_diameter: 100, draw_depth: 30, material: 'SPCC' } }
  ],
  springback: [
    { key: 'thin_bend',     label: '薄板小弯',  icon: 'corner-up-right',  desc: '0.5mm R1.0 / 90°', params: { thickness: 0.5, bend_angle: 90, bend_radius: 1.0, material: 'SPCC' } },
    { key: 'standard_bend', label: '标准 V 弯', icon: 'corner-down-right', desc: '1.0mm R1.0 / 90°', params: { thickness: 1.0, bend_angle: 90, bend_radius: 1.0, material: 'SPCC' } },
    { key: 'sharp_bend',    label: '锐角弯',    icon: 'git-branch',        desc: '1.0mm R0.5 / 60°', params: { thickness: 1.0, bend_angle: 60, bend_radius: 0.5, material: 'SPCC' } }
  ],
  die_life: [
    { key: 'skd11_std',  label: 'SKD11 标准',  icon: 'shield',        desc: 'SKD11 / SPCC 1.0mm / 30 spm', params: { die_material: 'SKD11', sheet_material: 'SPCC',   thickness: 1.0, speed: 30,  die_type: 'blanking' } },
    { key: 'dc53_high',  label: 'DC53 高寿命', icon: 'shield-check',  desc: 'DC53 / SUS304 0.8mm / 60 spm', params: { die_material: 'DC53',  sheet_material: 'SUS304', thickness: 0.8, speed: 60,  die_type: 'blanking' } },
    { key: 'yg15_wear',  label: 'YG15 耐磨',   icon: 'gem',           desc: 'YG15 / SUS304 0.5mm / 120 spm', params: { die_material: 'YG15',  sheet_material: 'SUS304', thickness: 0.5, speed: 120, die_type: 'blanking' } }
  ],
  bend_unfold: [
    { key: 'thin_bend',     label: '薄板小弯',  icon: 'maximize',   desc: '0.5mm R1.0 / 90° / L20', params: { thickness: 0.5, bend_angle: 90, bend_radius: 1.0, bend_length: 20, material: 'SPCC' } },
    { key: 'standard_bend', label: '标准 V 弯', icon: 'maximize-2', desc: '1.0mm R1.0 / 90° / L50', params: { thickness: 1.0, bend_angle: 90, bend_radius: 1.0, bend_length: 50, material: 'SPCC' } },
    { key: 'sharp_bend',    label: '锐角弯',    icon: 'git-branch', desc: '1.0mm R0.5 / 60° / L30', params: { thickness: 1.0, bend_angle: 60, bend_radius: 0.5, bend_length: 30, material: 'SPCC' } }
  ],
  punch_strength: [
    { key: 'standard_punch', label: '标准凸模',   icon: 'shield-check', desc: 'Φ10 / L50 / SKD11', params: { punch_area: 78.5, punch_length: 50, material_shear: 320, force: 30, material: 'SKD11' } },
    { key: 'slim_punch',     label: '细长凸模',   icon: 'pen-line',     desc: 'Φ3 / L40 / SKH9',   params: { punch_area: 7.07, punch_length: 40, material_shear: 320, force: 10, material: 'SKH9' } }
  ]
};

function engineeringPage() {
  return {
    calcTypes: [],
    currentType: '',
    currentTypeLabel: '',
    params: {},
    fieldErrors: {},
    result: null,
    history: [],
    calculating: false,

    // 智能组件状态
    scenes: [],
    activeScene: '',
    sectionCollapsed: { basic: false, mech: true },
    quickpickVisible: true,

    // 智能化增强状态
    recentList: [],          // 最近使用芯片条(SmartHistory.recent)
    similarHistory: [],      // 相似历史记录(计算完成后拉取)
    recommending: false,     // 智能推荐加载中
    loadingSimilar: false,   // 相似历史加载中

    /* ===== 静态字段（避免 getter 每次返回新数组导致 Alpine x-for anchor 丢失）===== */
    currentFields: [],
    basicFields: [],
    mechFields: [],

    /** 刷新当前 currentType 对应的字段配置 + 分组 */
    _refreshFields() {
      if (!this.currentType) { this.currentFields = []; this.basicFields = []; this.mechFields = []; return; }
      const t = this.calcTypes.find(x => x.key === this.currentType);
      const fields = (t && t.fields) ? t.fields : (CALC_TYPE_FIELDS[this.currentType] || this._guessFields(this.currentType) || []);
      this.currentFields = fields;
      this.basicFields = fields.filter(f => (f.group || 'basic') === 'basic');
      this.mechFields = fields.filter(f => f.group === 'mech');
    },

    async init() {
      await Promise.all([this.loadTypes(), this.loadHistory()]);
      // 初始化最近使用芯片条(SmartHistory 按当前类型分桶)
      this._refreshRecent();
    },

    async loadTypes() {
      try {
        const data = await API.get('/api/calc/types');
        this.calcTypes = this._asArray(data).map(t => ({
          key: t.key || t.id || t.value,
          label: t.label || t.name || t.title,
          icon: t.icon || this._typeIcon(t.key || t.id),
          desc: t.desc || this._typeDesc(t.key || t.id),
          fields: t.fields || null
        }));
        if (this.calcTypes.length > 0 && !this.currentType) {
          this.selectType(this.calcTypes[0].key);
        }
      } catch (e) {
        this.calcTypes = Object.keys(CALC_TYPE_FIELDS).map(k => ({
          key: k, label: this._typeLabel(k), icon: this._typeIcon(k), desc: this._typeDesc(k)
        }));
        if (this.calcTypes.length > 0) this.selectType(this.calcTypes[0].key);
      }
    },

    async loadHistory() {
      try {
        const data = await API.get('/api/calc/history', { limit: 20 });
        this.history = this._asArray(data);
      } catch (e) { this.history = []; }
    },

    selectType(key) {
      this.currentType = key;
      const t = this.calcTypes.find(x => x.key === key);
      this.currentTypeLabel = t ? t.label : key;
      // 刷新字段配置 + 分组（避免 getter 返回新数组）
      this._refreshFields();
      this.params = {};
      this.fieldErrors = {};
      this.result = null;
      this.activeScene = '';
      // 切换类型后清空相似历史,并按新类型刷新最近使用
      this.similarHistory = [];
      this._refreshRecent();
      this.loadScenes();
      this.$nextTick(() => lucide.createIcons());
    },

    /** 加载当前计算类型的场景模板 */
    loadScenes() {
      if (!this.currentType) { this.scenes = []; return; }
      // 优先从 SmartPresets 取（若 smart_presets.js 已定义），否则用本地 ENGINEERING_SCENES
      let arr = [];
      if (window.SmartPresets && typeof SmartPresets.getScenes === 'function') {
        arr = SmartPresets.getScenes('engineering', this.currentType) || [];
      }
      if (!arr.length) {
        arr = ENGINEERING_SCENES[this.currentType] || [];
      }
      this.scenes = arr;
    },

    /** 应用场景模板：一键填入典型参数 */
    applyScene(sc) {
      if (!sc || !sc.params) return;
      this.params = { ...this.params };
      Object.entries(sc.params).forEach(([k, v]) => { this.params[k] = String(v); });
      this.activeScene = sc.key;
      this.fieldErrors = {};
      Toast.info('已应用场景：' + sc.label);
      this.$nextTick(() => lucide.createIcons());
    },

    /** 快选值填充 */
    pickQuick(field, value) {
      this.params[field] = String(value);
      this.fieldErrors[field] = '';
      this.$nextTick(() => lucide.createIcons());
    },

    /** 判断字段是否有快选预设 */
    quickpickValues(field) {
      if (!field) return [];
      switch (field.name) {
        // 尺寸类
        case 'thickness':       return SMART_THICKNESS || [];
        case 'perimeter':       return [20, 40, 60, 100, 200, 300];
        case 'width':           return [8, 12, 20, 40, 60];
        case 'edge_perimeter':  return [50, 100, 200, 300, 500];
        case 'part_area':       return [50, 100, 200, 500, 1000];
        // 弯曲类
        case 'bend_angle':      return SMART_ANGLES || [];
        case 'bend_radius':     return [0.5, 1.0, 1.5, 2.0, 3.0, 5.0];
        case 'bend_length':     return [10, 20, 30, 50, 80];
        case 'die_opening':     return [4, 6, 8, 12, 16, 24];
        // 拉伸类
        case 'draw_diameter':   return [20, 50, 80, 100, 150];
        case 'draw_depth':      return [10, 20, 30, 50, 80];
        // 凸模/凹模
        case 'punch_area':      return [5, 10, 50, 78.5, 100];
        case 'punch_length':    return [30, 40, 50, 60, 80];
        case 'die_thickness':   return [15, 20, 25, 30];
        case 'pad_plate_thickness': return [5, 8, 10, 12];
        case 'stripper_thickness':  return [10, 15, 20, 25];
        case 'guide_length':    return [30, 50, 80, 100];
        case 'die_height':      return [30, 40, 50, 60];
        case 'punch_height':    return [30, 40, 50, 60];
        case 'stripper_height': return [15, 20, 25, 30];
        // 力学
        case 'shear_strength':  return [200, 320, 380, 420, 520];
        case 'tensile_strength':return [300, 420, 500, 700, 800];
        case 'material_shear':  return [200, 320, 380, 420];
        case 'force':           return [10, 30, 50, 100, 200];
        // 弹簧/导柱
        case 'stroke':          return [5, 10, 20, 30, 50];
        case 'post_diameter':   return [16, 20, 25, 32, 40];
        // 工况
        case 'speed':           return SMART_STROKES || [];
        case 'hardness':        return SMART_HARDNESS || [];
        // 压印/翻边/压筋
        case 'coining_area':    return [50, 100, 200, 500];
        case 'coining_depth':   return [0.1, 0.2, 0.3, 0.5];
        case 'coining_ratio':   return [0.2, 0.3, 0.4, 0.5];
        case 'hole_diameter':   return [2, 3, 5, 8, 10];
        case 'flange_height':   return [2, 3, 5, 8, 10];
        case 'rib_width':       return [1, 2, 3, 5];
        case 'rib_length':      return [10, 20, 30, 50];
        case 'rib_height':      return [0.3, 0.5, 1.0, 1.5];
        // 系数类
        case 'safety_factor':   return [1.2, 1.3, 1.5, 1.8, 2.0];
        default: return [];
      }
    },

    validateField(field) {
      const value = this.params[field.name];
      if (field.required !== false && (value === undefined || value === '' || value === null)) {
        this.fieldErrors[field.name] = (field.label || field.name) + '不能为空';
        return false;
      }
      // 文本型字段（材料牌号/弯曲类型/模具类型/表达式等）不做数字校验
      const TEXT_FIELDS = ['material', 'bend_type', 'die_material', 'sheet_material',
                           'die_type', 'expression', 'hem_type', 'mold_type'];
      if (value !== undefined && value !== '' && value !== null && !TEXT_FIELDS.includes(field.name)) {
        const num = parseFloat(value);
        if (isNaN(num)) { this.fieldErrors[field.name] = '必须是数字'; return false; }
        if (field.min !== undefined && num < field.min) { this.fieldErrors[field.name] = '不能小于 ' + field.min; return false; }
        if (field.max !== undefined && num > field.max) { this.fieldErrors[field.name] = '不能大于 ' + field.max; return false; }
      }
      this.fieldErrors[field.name] = '';
      return true;
    },

    validateAll() {
      let ok = true;
      this.currentFields.forEach(f => { if (!this.validateField(f)) ok = false; });
      return ok;
    },

    async calculate() {
      if (!this.currentType) { Toast.warning('请选择计算类型'); return; }
      if (!this.validateAll()) { Toast.warning('请修正参数错误'); return; }
      this.calculating = true;
      this.result = null;
      try {
        const params = {};
        this.currentFields.forEach(f => {
          const v = this.params[f.name];
          params[f.name] = (v !== '' && v !== undefined && v !== null) ? parseFloat(v) : v;
        });
        // 后端 calculate() 已统一处理全部 18 种类型（_adapter 14 种 + 4 个特殊分支）
        // 包括 springback / bend_unfold / draw_unfold / expression / die_life
        const body = { calc_type: this.currentType, params };
        const data = await API.post('/api/calc/calculate', body);
        this.result = data || {};
        Toast.success('计算完成');
        this._saveHistory(params, this.result);
        // 记录到 SmartHistory(本地智能历史,按 engineering + currentType 分桶)
        if (window.SmartHistory) {
          SmartHistory.record('engineering', params, this.currentType, { source: 'calc' });
          this._refreshRecent();
        }
        // 拉取相似历史记录,在结果展示区呈现
        this.loadSimilarHistory(params);
        this.$nextTick(() => lucide.createIcons());
      } catch (e) {
        console.error('计算失败:', e);
        Toast.error('计算失败：' + (e.message || '未知错误'));
      } finally {
        this.calculating = false;
      }
    },

    async _saveHistory(params, result) {
      try {
        await API.post('/api/calc/history', { calc_type: this.currentType, params, result });
        this.loadHistory();
      } catch (e) { /* 静默 */ }
    },

    resetForm() {
      this.params = {};
      this.fieldErrors = {};
      this.result = null;
      this.similarHistory = [];
      this.activeScene = '';
      Toast.info('已重置参数');
    },

    applyHistory(h) {
      if (!h) return;
      const calcType = (h.calc_type || h.type || '').toLowerCase();
      if (calcType) this.selectType(calcType);
      this.params = { ...(h.input_params || h.params || h.parameters || {}) };
      this.result = h.results || h.result || null;
      Toast.info('已加载历史记录');
    },

    /** 历史记录类型显示名（大小写不敏感，复用 _typeLabel） */
    historyTypeLabel(t) {
      if (!t) return '-';
      return this._typeLabel(String(t).toLowerCase());
    },

    loadFromHistory() { Toast.info('请从右侧历史列表中选择'); },
    saveAsTemplate() { Toast.info('模板功能开发中'); },

    copyResult() {
      const text = JSON.stringify(this.result, null, 2);
      navigator.clipboard.writeText(text).then(() => Toast.success('结果已复制'))
        .catch(() => Toast.error('复制失败'));
    },

    async saveResult() {
      await this._saveHistory(this.params, this.result);
      Toast.success('已保存到历史');
    },

    resultLabel(key) {
      const k = String(key);
      // 优先用本页 RESULT_LABELS,其次用全局 PARAM_LABELS,未命中显示"·"避免暴露英文
      return RESULT_LABELS[k] || (window.PARAM_LABELS && PARAM_LABELS[k]) || '·';
    },
    /** 旧结构平铺条目：过滤内部字段，嵌套对象展开为独立条目 */
    resultFlatEntries() {
      if (!this.result) return [];
      const entries = [];
      Object.entries(this.result).forEach(([k, v]) => {
        if (['error', 'main_result', 'main_label', 'main_unit', 'formula',
             'detail', 'safety_status', 'auxiliary'].includes(k)) return;
        if (v === null || v === undefined || v === '') return;
        if (typeof v === 'object' && !Array.isArray(v)) {
          Object.entries(v).forEach(([k2, v2]) => {
            if (v2 !== null && v2 !== undefined && v2 !== '') entries.push([k2, v2]);
          });
        } else {
          entries.push([k, v]);
        }
      });
      return entries;
    },
    formatResult(value) {
      if (typeof value === 'number') return App.formatNumber(value, 4);
      if (typeof value === 'object' && value !== null && !Array.isArray(value)) {
        // 对象值展开为「键: 值」列表，避免显示原始 JSON
        return Object.entries(value).map(([k, v]) =>
          `${k}: ${typeof v === 'number' ? App.formatNumber(v, 4) : String(v ?? '')}`
        ).join('，');
      }
      return String(value ?? '');
    },
    formatTime(time) { return time ? App.formatRelativeTime(time) : ''; },

    /** 切换分组折叠状态 */
    toggleSection(group) {
      this.sectionCollapsed[group] = !this.sectionCollapsed[group];
    },

    /* ===== 智能化增强方法 ===== */

    /** 刷新最近使用列表(从 SmartHistory 读取,按当前计算类型分桶,最多 5 条) */
    _refreshRecent() {
      if (window.SmartHistory) SmartHistory.refreshInto(this, 'engineering', this.currentType, 5);
      else this.recentList = [];
      this.$nextTick(() => lucide.createIcons());
    },

    /** 点击最近使用芯片,回填参数到当前表单 */
    applyRecent(h) {
      if (!h || !h.params) return;
      this.params = { ...this.params };
      Object.entries(h.params).forEach(([k, v]) => { this.params[k] = String(v); });
      this.fieldErrors = {};
      Toast.info('已回填最近使用参数');
      this.$nextTick(() => lucide.createIcons());
    },

    /** 历史项时间格式化(委托 SmartHistory.formatTime,兼容 ms 时间戳) */
    formatHistoryTime(ts) {
      return window.SmartHistory ? SmartHistory.formatTime(ts) : '';
    },

    /** 历史项参数摘要（委托 SmartHistory.summarize） */
    summarizeHistory(params) {
      return window.SmartHistory ? SmartHistory.summarize(params) : '';
    },
    /** 历史项结果摘要：标准结构显示「毛坯直径 34.64 mm」，其他退回参数摘要 */
    resultSummary(r) {
      if (!r) return '';
      if (r.main_result !== undefined && r.main_result !== null) {
        const label = r.main_label || '结果';
        const unit = r.main_unit || '';
        return `${label} ${App.formatNumber(Number(r.main_result), 4)}${unit ? ' ' + unit : ''}`;
      }
      return window.SmartHistory ? SmartHistory.summarize(r) : '';
    },

    /** 智能推荐:调用后端 /api/smart/recommend-params,把返回的 recommended 合并到 params */
    async recommendParams() {
      if (!this.currentType) { Toast.warning('请先选择计算类型'); return; }
      this.recommending = true;
      try {
        const data = await API.get('/api/smart/recommend-params', {
          page: 'engineering',
          calc_type: this.currentType,
          current: JSON.stringify(this.params || {})
        });
        // 优先取 data.recommended,兼容直接返回推荐对象的情况
        const recommended = (data && data.recommended) ? data.recommended : (data || {});
        if (recommended && typeof recommended === 'object' && Object.keys(recommended).length > 0) {
          this.params = { ...this.params };
          Object.entries(recommended).forEach(([k, v]) => {
            if (v !== null && v !== undefined) this.params[k] = String(v);
          });
          Toast.success('已应用智能推荐参数');
        } else {
          Toast.info('暂无可用推荐');
        }
        this.$nextTick(() => lucide.createIcons());
      } catch (e) {
        Toast.error('智能推荐失败：' + (e.message || '未知错误'));
      } finally {
        this.recommending = false;
      }
    },

    /** 拉取相似历史记录(计算完成后调用,展示参数相近的历史项) */
    async loadSimilarHistory(params) {
      this.loadingSimilar = true;
      try {
        const data = await API.get('/api/smart/similar-history', {
          page: 'engineering',
          calc_type: this.currentType,
          params: JSON.stringify(params || this.params),
          limit: 3
        });
        // 兼容多种返回结构:数组 / {items:[...]} / {data:[...]}
        if (Array.isArray(data)) {
          this.similarHistory = data;
        } else if (data && Array.isArray(data.items)) {
          this.similarHistory = data.items;
        } else if (data && Array.isArray(data.data)) {
          this.similarHistory = data.data;
        } else {
          this.similarHistory = [];
        }
      } catch (e) {
        this.similarHistory = [];
      } finally {
        this.loadingSimilar = false;
      }
    },

    /** 应用相似历史记录:回填参数与结果 */
    applySimilar(h) {
      if (!h) return;
      const calcType = (h.calc_type || h.type || '').toLowerCase();
      if (calcType && calcType !== this.currentType) this.selectType(calcType);
      const p = h.input_params || h.params || h.parameters || {};
      this.params = { ...this.params };
      Object.entries(p).forEach(([k, v]) => { this.params[k] = String(v); });
      this.result = h.results || h.result || null;
      Toast.info('已加载相似历史参数');
      this.$nextTick(() => lucide.createIcons());
    },

    /** AI 智能分析:携带当前计算参数跳转 AI 聊天页,请求工艺建议 */
    aiAnalyze() {
      if (window.SmartAIButton) {
        SmartAIButton.open(
          'engineering',
          this.params,
          this.currentType,
          '请基于以下计算参数给出工艺建议'
        );
        Toast.info('已携带参数跳转 AI 分析');
      } else {
        Toast.warning('AI 模块未加载');
      }
    },

    _asArray(resp) {
      if (Array.isArray(resp)) return resp;
      if (resp && Array.isArray(resp.items)) return resp.items;
      if (resp && Array.isArray(resp.data)) return resp.data;
      if (resp && Array.isArray(resp.types)) return resp.types;
      return [];
    },
    _typeIcon(key) {
      const map = {
        punch_force: 'hammer', bending_force: 'git-commit-vertical',
        drawing_force: 'circle-dot', springback: 'refresh-ccw',
        punch_strength: 'shield-check', die_size: 'circle',
        punch_length: 'ruler', spring_selection: 'coil',
        guide_clearance: 'move', stripper_thickness: 'layers',
        closing_height: 'align-vertical-justify-center',
        coining_force: 'stamp', flange_force: 'corner-up-right',
        rib_force: 'minus', die_life: 'activity',
        bend_unfold: 'expand', draw_unfold: 'expand',
        expression: 'square-function'
      };
      return map[key] || 'calculator';
    },
    _typeLabel(key) {
      const map = {
        punch_force: '冲裁力', bending_force: '弯曲力', drawing_force: '拉伸力',
        springback: '回弹预测', punch_strength: '凸模强度校核', die_size: '凹模尺寸',
        punch_length: '凸模长度', spring_selection: '弹簧选型', guide_clearance: '导柱间隙',
        stripper_thickness: '卸料板厚度', closing_height: '闭合高度', coining_force: '压印力',
        flange_force: '翻边力', rib_force: '压筋力', die_life: '模具寿命',
        bend_unfold: '折弯展开', draw_unfold: '拉伸展开', expression: '表达式计算'
      };
      return map[key] || key;
    },
    _typeDesc(key) {
      const map = {
        punch_force: '冲裁工序所需力',
        bending_force: 'V/U 型弯曲力',
        drawing_force: '圆筒/盒形拉伸',
        springback: '弯曲回弹量预测',
        punch_strength: '凸模抗压稳定性',
        die_size: '凹模刃口尺寸',
        punch_length: '凸模总长度',
        spring_selection: '弹簧规格匹配',
        guide_clearance: '导柱导套间隙',
        stripper_thickness: '卸料板厚度',
        closing_height: '模具闭合高度',
        coining_force: '压印成型力',
        flange_force: '翻边成型力',
        rib_force: '压筋成型力',
        die_life: '模具寿命预测',
        bend_unfold: '弯曲件展开',
        draw_unfold: '拉伸件展开',
        expression: '自定义表达式'
      };
      return map[key] || '';
    },
    _guessFields(key) {
      return [
        { name: 'thickness', label: '料厚', unit: 'mm', required: true, min: 0.01, group: 'basic' },
        { name: 'material', label: '材料', required: true, group: 'mech' }
      ];
    }
  };
}

window.engineeringPage = engineeringPage;
