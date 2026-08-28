/* ============================================================
   smart_presets.js —— 智能化预设共用模块 v1.0
   提供场景模板、材料分组、常用值快选、材料联动回填
   被 stamping_expert / progressive_die / terminal_toolbox / die_life 引用
   设计目标:把"手输参数"改造为"点选选项 + 自动联动"
   ============================================================ */

// ============================================================
// 统一参数标签字典(全页面共用,用于把后端 snake_case key 翻译为用户友好中文)
// 消除"显示后端参数名"问题:SmartHistory.summarize / resultLabel / 表格列头等共用
// ============================================================
const PARAM_LABELS = {
  // ---- 通用尺寸 ----
  thickness: '料厚', width: '宽度', length: '长度', perimeter: '周长',
  edge_perimeter: '刃口周长', part_area: '单件面积', area: '面积',
  // ---- 材料 ----
  material: '材料', material_name: '材料名称', materialKeyword: '材料关键词',
  die_material: '模具材料', sheet_material: '被冲材料',
  // ---- 力学性能 ----
  shear_strength: '抗剪强度', tensile_strength: '抗拉强度', yield_strength: '屈服强度',
  material_shear: '材料抗剪', hardness: '硬度',
  // ---- 力 ----
  force: '冲压力', punch_force: '冲裁力', bending_force: '弯曲力', bend_force: '弯曲力',
  drawing_force: '拉伸力', draw_force: '拉伸力', coining_force: '压印力',
  flange_force: '翻边力', rib_force: '压筋力',
  unload_force: '卸料力', eject_force: '推件力', total_force: '总力',
  force_tonnage: '吨位', tonnage: '吨位',
  // ---- 弯曲 ----
  bend_angle: '弯曲角度', bend_radius: '弯曲半径', bend_length: '弯曲线长',
  die_opening: '下模开口', bend_type: '弯曲类型',
  // ---- 拉伸 ----
  draw_diameter: '拉伸直径', draw_depth: '拉伸深度',
  // ---- 凸模/凹模 ----
  punch_area: '凸模截面积', punch_length: '凸模长度',
  die_size: '凹模尺寸', die_type: '模具类型',
  die_thickness: '固定板厚', pad_plate_thickness: '垫板厚',
  stripper_thickness: '卸料板厚', stripper_type: '卸料类型',
  stripper_height: '卸料板高', die_height: '凹模高', punch_height: '凸模高',
  guide_length: '导向长度',
  // ---- 弹簧/导柱 ----
  stroke: '行程', spring_type: '弹簧类型',
  post_diameter: '导柱直径', fit_type: '配合类型', guide_clearance: '导柱间隙',
  // ---- 闭合高度 ----
  closing_height: '闭合高度',
  // ---- 寿命/工况 ----
  speed: '冲压速度', lubrication: '润滑', die_life: '模具寿命',
  life: '寿命', cycles: '冲次',
  // ---- 排样 ----
  strip_width: '料宽', pitch: '步距', margin: '搭边', stations: '工位数',
  layout_type: '排样方式', layout: '排样图', utilization: '材料利用率',
  // ---- 压印/翻边/压筋 ----
  coining_area: '压印面积', coining_depth: '压印深度', coining_ratio: '压印比',
  hole_diameter: '预制孔径', flange_height: '翻边高度',
  rib_width: '筋宽', rib_length: '筋长', rib_height: '筋高',
  rib_section_area: '截面积', height_ratio: '高度比', form_factor: '形状系数',
  safety_factor: '安全系数',
  // ---- 电气(端子) ----
  voltage: '电压', current: '电流', terminal_type: '端子类型',
  process_route: '工艺路线', bend_count: '弯曲次数',
  // ---- 回弹/展开 ----
  springback: '回弹量', springback_angle: '回弹角',
  unfolded_length: '展开长度', unfold_length: '展开长度',
  // ---- 重量/成本 ----
  weight: '重量', material_cost: '材料费', total_cost: '总成本',
  // ---- 应力/应变 ----
  stress: '应力', strain: '应变',
  // ---- 功率/扭矩 ----
  power: '功率', torque: '扭矩',
  // ---- 压力中心 ----
  center: '压力中心', center_x: '中心X', center_y: '中心Y',
  // ---- 其他 ----
  expression: '表达式', t: '参数',
  // ---- 结果元信息 ----
  main_result: '主结果', main_label: '项目', main_unit: '单位',
  formula: '计算公式', safety_status: '安全状态',
  // ---- 报价/项目 ----
  product_type: '产品类型', complexity: '复杂度', quantity: '数量',
  // ---- 业务集成 ----
  vendor: '厂商', api_version: 'API版本', endpoint: '接口端点',
  integration_type: '集成类型',
  // ---- 文件路径 ----
  path: '文件路径', file_path: '文件路径', output_path: '输出路径',
  // ---- CAD ----
  command: 'CAD命令', ok: '状态', punch: '凸模', die: '凹模',
  clearance: '间隙', layout_stage: '设计阶段', tools: '工具列表',
};

// ============================================================
// 常用值快选预设(覆盖各页面高频参数)
// ============================================================
const SMART_THICKNESS = [0.3, 0.5, 0.8, 1.0, 1.5, 2.0, 3.0];        // 料厚 mm
const SMART_ANGLES = [30, 45, 60, 90, 120, 135];                      // 弯曲角度 °
const SMART_STATIONS = [4, 6, 8, 10, 12, 16];                         // 工位数
const SMART_STROKES = [5, 10, 20, 50, 100];                           // 冲压次数 万次
const SMART_HARDNESS = [55, 58, 60, 62, 64];                          // 刃口硬度 HRC
const SMART_PITCH = [8, 12, 16, 20, 30, 40];                          // 步距 mm
const SMART_STRIP_WIDTH = [16, 20, 24, 32, 40, 60];                   // 料宽 mm

// ============================================================
// 润滑条件(卡片化展示用,带描述与图标)
// ============================================================
const SMART_LUBRICATION = [
  { value: 'none',     label: '无润滑',   icon: 'circle-off', desc: '干摩擦 · 磨损大' },
  { value: 'light',    label: '轻度润滑', icon: 'droplet',    desc: '微量油膜' },
  { value: 'standard', label: '标准润滑', icon: 'droplets',   desc: '常规冲压油' },
  { value: 'good',     label: '良好润滑', icon: 'waves',      desc: '循环润滑系统' }
];

// ============================================================
// 排样方式(卡片化展示用,带示意图标)
// ============================================================
const SMART_LAYOUT_TYPES = [
  { value: 'single',   label: '单排',   icon: 'align-vertical-justify-center', desc: '一行一列 · 利用率中等' },
  { value: 'double',   label: '双排',   icon: 'columns-2',                     desc: '两列并行 · 利用率高' },
  { value: 'opposite', label: '对排',   icon: 'flip-horizontal-2',             desc: '头尾相对 · 节省料宽' },
  { value: 'cross',    label: '交叉排', icon: 'grid-3x3',                      desc: '交错排布 · 最高利用' }
];

// ============================================================
// 常用模具钢(die_life 页面卡片选择 + 自动回填硬度)
// ============================================================
const SMART_DIE_STEEL = [
  { name: 'SKD11',   label: 'SKD11',   desc: '冷作模具钢 · HRC 60-62', hardness: 61, category: '冷作钢' },
  { name: 'DC53',    label: 'DC53',    desc: 'SKD11 改进型 · HRC 62-64', hardness: 63, category: '冷作钢' },
  { name: 'D2',      label: 'D2',      desc: '美标冷作钢 · HRC 58-62',   hardness: 60, category: '冷作钢' },
  { name: 'Cr12MoV', label: 'Cr12MoV', desc: '国标冷作钢 · HRC 58-62',   hardness: 60, category: '冷作钢' },
  { name: 'ASP23',   label: 'ASP23',   desc: '粉末高速钢 · HRC 62-64',   hardness: 63, category: '高速钢' },
  { name: 'SKH9',    label: 'SKH9',    desc: '高速钢 · HRC 62-64',       hardness: 63, category: '高速钢' },
  { name: 'YG15',    label: 'YG15',    desc: '硬质合金 · HRC ≥ 80',      hardness: 80, category: '硬质合金' },
  { name: 'YG20',    label: 'YG20',    desc: '硬质合金 · HRC ≥ 80',      hardness: 80, category: '硬质合金' }
];

// ============================================================
// 场景模板(按页面分组,点击即填入典型参数组合)
// ============================================================
const SMART_SCENES = {
  // ---- 冲压专家(按计算类型分组)----
  stamping_expert: {
    punch_force: [
      { key: 'auto_terminal', label: '汽车端子',   icon: 'cable',        desc: '0.8mm 磷青铜 C5191', params: { thickness: 0.8, perimeter: 60,  shear_strength: 380 } },
      { key: 'connector',     label: '连接器端子', icon: 'plug',         desc: '0.5mm 黄铜 C2680',   params: { thickness: 0.5, perimeter: 40,  shear_strength: 350 } },
      { key: 'appliance',     label: '家电外壳',   icon: 'refrigerator', desc: '1.0mm SPCC 冷轧钢',  params: { thickness: 1.0, perimeter: 300, shear_strength: 320 } },
      { key: 'thick_plate',   label: '厚板冲裁',   icon: 'box',          desc: '3.0mm Q235 结构钢',  params: { thickness: 3.0, perimeter: 200, shear_strength: 400 } }
    ],
    bending_force: [
      { key: 'auto_terminal', label: '汽车端子',   icon: 'cable',        desc: '0.8mm 磷青铜', params: { thickness: 0.8, width: 12, bend_length: 8,  tensile_strength: 700 } },
      { key: 'connector',     label: '连接器端子', icon: 'plug',         desc: '0.5mm 黄铜',   params: { thickness: 0.5, width: 8,  bend_length: 5,  tensile_strength: 420 } },
      { key: 'bracket',       label: '支架件',     icon: 'frame',        desc: '1.5mm SPCC',   params: { thickness: 1.5, width: 40, bend_length: 30, tensile_strength: 420 } }
    ],
    bend_unfold: [
      { key: 'thin_bend',     label: '薄板小弯',   icon: 'corner-up-right',  desc: '0.5mm R1.0 / 90°', params: { thickness: 0.5, bend_radius: 1.0, bend_angle: 90, bend_length: 20, material: 'SPCC' } },
      { key: 'standard_bend', label: '标准 V 弯',  icon: 'corner-down-right', desc: '1.0mm R1.0 / 90°', params: { thickness: 1.0, bend_radius: 1.0, bend_angle: 90, bend_length: 50, material: 'SPCC' } },
      { key: 'sharp_bend',    label: '锐角弯',     icon: 'git-branch',        desc: '1.0mm R0.5 / 60°', params: { thickness: 1.0, bend_radius: 0.5, bend_angle: 60, bend_length: 30, material: 'SPCC' } }
    ],
    die_life: [
      { key: 'skd11_std', label: 'SKD11 标准', icon: 'shield',        desc: 'SKD11 / SPCC 1.0mm / 30 spm',  params: { die_material: 'SKD11', sheet_material: 'SPCC',   thickness: 1.0, speed: 30, die_type: 'blanking' } },
      { key: 'dc53_high', label: 'DC53 高寿命', icon: 'shield-check', desc: 'DC53 / SUS304 0.8mm / 60 spm', params: { die_material: 'DC53',  sheet_material: 'SUS304', thickness: 0.8, speed: 60, die_type: 'blanking' } },
      { key: 'yg15_wear', label: 'YG15 耐磨',  icon: 'gem',           desc: 'YG15 / SUS304 0.5mm / 120 spm', params: { die_material: 'YG15',  sheet_material: 'SUS304', thickness: 0.5, speed: 120, die_type: 'blanking' } }
    ]
  },

  // ---- 级进模排样(单层数组)----
  progressive_die: [
    { key: 'auto_terminal', label: '汽车端子',   icon: 'cable',        desc: '0.8mm C5191 / 步距 20mm / 8 工位',  params: { thickness: 0.8, strip_width: 32, pitch: 20, layout_type: 'single', margin: 1.5, stations: 8,  material: 'C5191', shear_strength: 380 } },
    { key: 'connector',     label: '连接器',     icon: 'plug',         desc: '0.5mm C2680 / 步距 12mm / 12 工位', params: { thickness: 0.5, strip_width: 24, pitch: 12, layout_type: 'double', margin: 1.0, stations: 12, material: 'C2680', shear_strength: 350 } },
    { key: 'appliance',     label: '家电支架',   icon: 'frame',        desc: '1.0mm SPCC / 步距 40mm / 6 工位',   params: { thickness: 1.0, strip_width: 60, pitch: 40, layout_type: 'single', margin: 2.0, stations: 6,  material: 'SPCC',  shear_strength: 320 } },
    { key: 'high_speed',    label: '高速冲压',   icon: 'zap',          desc: '0.3mm SUS304 / 步距 8mm / 16 工位', params: { thickness: 0.3, strip_width: 20, pitch: 8,  layout_type: 'double', margin: 1.0, stations: 16, material: 'SUS304', shear_strength: 520 } }
  ],

  // ---- 端子工具箱(按计算类型分组)----
  terminal_toolbox: {
    punch_force: [
      { key: 'auto_terminal', label: '汽车端子',   icon: 'cable',                desc: '0.8mm C5191 / 周长 60', params: { thickness: 0.8, perimeter: 60, shear_strength: 380 } },
      { key: 'connector',     label: '连接器',     icon: 'plug',                 desc: '0.5mm C2680 / 周长 40', params: { thickness: 0.5, perimeter: 40, shear_strength: 350 } }
    ],
    bending_force: [
      { key: 'terminal_bend',   label: '端子弯折',     icon: 'git-commit-horizontal', desc: '0.8mm C5191 / 宽 12', params: { thickness: 0.8, width: 12, bend_length: 8, tensile_strength: 700 } },
      { key: 'connector_bend',  label: '连接器弯折',   icon: 'git-commit-vertical',   desc: '0.5mm C2680 / 宽 8',  params: { thickness: 0.5, width: 8,  bend_length: 5, tensile_strength: 420 } }
    ],
    springback: [
      { key: 'thin_bend',     label: '薄板弯曲', icon: 'rotate-cw',  desc: '0.5mm R1.0 / 90°', params: { thickness: 0.5, bend_radius: 1.0, bend_angle: 90, material: 'C2680' } },
      { key: 'standard_bend', label: '标准弯曲', icon: 'rotate-ccw', desc: '0.8mm R1.0 / 90°', params: { thickness: 0.8, bend_radius: 1.0, bend_angle: 90, material: 'C5191' } }
    ],
    bend_unfold: [
      { key: 'thin_bend',     label: '薄板小弯',  icon: 'maximize',   desc: '0.5mm R1.0 / 90°', params: { thickness: 0.5, bend_radius: 1.0, bend_angle: 90, bend_length: 8,  material: 'C2680' } },
      { key: 'standard_bend', label: '标准 V 弯', icon: 'maximize-2', desc: '0.8mm R1.0 / 90°', params: { thickness: 0.8, bend_radius: 1.0, bend_angle: 90, bend_length: 12, material: 'C5191' } }
    ]
  },

  // ---- 模具寿命预测(单层数组,用于 die_life 页面)----
  die_life: [
    { key: 'skd11_std',  label: 'SKD11 标准工况', icon: 'shield',         desc: 'SKD11 / SPCC 1.0mm / 30 spm / 标准润滑',  params: { die_material: 'SKD11', sheet_material: 'SPCC',   thickness: 1.0, speed: 30,  die_type: 'blanking', hardness: 60, lubrication: 'standard' } },
    { key: 'dc53_high',  label: 'DC53 高寿命',    icon: 'shield-check',   desc: 'DC53 / SUS304 0.8mm / 60 spm / 良好润滑', params: { die_material: 'DC53',  sheet_material: 'SUS304', thickness: 0.8, speed: 60,  die_type: 'blanking', hardness: 63, lubrication: 'good' } },
    { key: 'yg15_mass',  label: 'YG15 大批量',    icon: 'gem',            desc: 'YG15 / SUS304 0.5mm / 120 spm / 良好润滑', params: { die_material: 'YG15',  sheet_material: 'SUS304', thickness: 0.5, speed: 120, die_type: 'blanking', hardness: 80, lubrication: 'good' } },
    { key: 'harsh',      label: '恶劣工况',       icon: 'alert-triangle', desc: 'SKD11 / 厚板 2.0mm / 20 spm / 无润滑',   params: { die_material: 'SKD11', sheet_material: 'Q235',   thickness: 2.0, speed: 20,  die_type: 'blanking', hardness: 58, lubrication: 'none' } }
  ]
};

// ============================================================
// SmartPresets 工具对象
// ============================================================
const SmartPresets = {
  _materialsCache: null,
  _materialsGrouped: null,

  /** 加载统一材料库并按 category 分组,带缓存 */
  async loadMaterials() {
    if (this._materialsCache) return this._materialsGrouped;
    try {
      const data = await API.get('/api/material/unified');
      const list = Array.isArray(data) ? data : (data && (data.items || data.data) || []);
      this._materialsCache = list;
      this._materialsGrouped = this._groupMaterials(list);
      return this._materialsGrouped;
    } catch (e) {
      this._materialsCache = [];
      this._materialsGrouped = {};
      return {};
    }
  },

  /** 按 category 分组材料 */
  _groupMaterials(list) {
    const groups = {};
    const order = [];
    list.forEach(m => {
      const cat = m.category || m.type || '其他';
      if (!groups[cat]) { groups[cat] = []; order.push(cat); }
      groups[cat].push(m);
    });
    // 保持分组出现顺序
    groups.__order = order;
    return groups;
  },

  /** 按名称查找材料属性(用于联动回填强度) */
  findMaterial(name) {
    if (!this._materialsCache || !name) return null;
    return this._materialsCache.find(m => (m.name || m.code) === name) || null;
  },

  /** 应用场景模板,返回新 params(字符串化以兼容现有表单) */
  applyScene(scene, params) {
    const next = { ...params };
    if (scene && scene.params) {
      Object.entries(scene.params).forEach(([k, v]) => { next[k] = String(v); });
    }
    return next;
  },

  /** 获取某页(某计算类型)的场景列表 */
  getScenes(page, calcType) {
    const pageScenes = SMART_SCENES[page];
    if (!pageScenes) return [];
    if (Array.isArray(pageScenes)) return pageScenes;
    return pageScenes[calcType] || [];
  },

  /** 材料被选中时,自动联动回填强度字段(返回需更新的字段映射) */
  getMaterialFill(materialName) {
    const m = this.findMaterial(materialName);
    if (!m) return {};
    const fill = {};
    if (m.shear_strength !== undefined) fill.shear_strength = String(m.shear_strength);
    if (m.tensile_strength !== undefined) fill.tensile_strength = String(m.tensile_strength);
    if (m.yield_strength !== undefined) fill.yield_strength = String(m.yield_strength);
    return fill;
  }
};

// ============================================================
// SmartHistory 智能历史记录(本地缓存最近使用的参数,用于一键回填)
// 数据按 pageKey + calcType 分桶,每桶最多保留 5 条
// ============================================================
const SmartHistory = {
  _STORAGE_KEY: 'mold_studio_smart_history_v1',
  _MAX_PER_BUCKET: 5,

  _load() {
    try {
      const raw = localStorage.getItem(this._STORAGE_KEY);
      return raw ? JSON.parse(raw) : {};
    } catch { return {}; }
  },

  _save(data) {
    try { localStorage.setItem(this._STORAGE_KEY, JSON.stringify(data)); } catch {}
  },

  _bucketKey(pageKey, calcType) {
    return calcType ? `${pageKey}::${calcType}` : pageKey;
  },

  /** 记录一次参数使用,自动去重+截断 */
  record(pageKey, params, calcType = '', meta = {}) {
    if (!pageKey || !params) return;
    const data = this._load();
    const bk = this._bucketKey(pageKey, calcType);
    const list = data[bk] || [];
    // 用参数 JSON 摘要去重
    const signature = JSON.stringify(params);
    const filtered = list.filter(it => JSON.stringify(it.params) !== signature);
    filtered.unshift({
      params: { ...params },
      meta,
      ts: Date.now()
    });
    data[bk] = filtered.slice(0, this._MAX_PER_BUCKET);
    this._save(data);
  },

  /** 获取某桶最近 N 条历史(默认 5) */
  recent(pageKey, calcType = '', limit = 5) {
    const data = this._load();
    const bk = this._bucketKey(pageKey, calcType);
    return (data[bk] || []).slice(0, limit);
  },

  /** 清空某桶 */
  clear(pageKey, calcType = '') {
    const data = this._load();
    const bk = this._bucketKey(pageKey, calcType);
    delete data[bk];
    this._save(data);
  },

  /** 友好时间格式化 */
  formatTime(ts) {
    if (!ts) return '';
    const diff = Date.now() - ts;
    if (diff < 60000) return '刚刚';
    if (diff < 3600000) return Math.floor(diff / 60000) + ' 分钟前';
    if (diff < 86400000) return Math.floor(diff / 3600000) + ' 小时前';
    const d = new Date(ts);
    return `${d.getMonth() + 1}/${d.getDate()} ${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}`;
  },

  /** 历史项的简短摘要文本(取前 3 个数值字段,使用中文标签) */
  summarize(params) {
    if (!params) return '';
    const entries = Object.entries(params).filter(([, v]) => v !== '' && v !== null && v !== undefined);
    return entries.slice(0, 3).map(([k, v]) => `${this._labelOf(k)}=${v}`).join(' · ');
  },

  /** 参数 key → 中文标签(供 summarize / 各页面复用) */
  _labelOf(key) {
    const k = String(key);
    return (typeof PARAM_LABELS !== 'undefined' && PARAM_LABELS[k]) || k;
  }
};

// ============================================================
// SmartSuggest 参数智能建议浮层
// 调用后端 /api/smart/recommend-params 获取基于历史+手册的推荐值
// ============================================================
const SmartSuggest = {
  _cache: {},

  /** 获取参数推荐(带 60s 缓存) */
  async recommend(pageKey, calcType, currentParams = {}) {
    const cacheKey = `${pageKey}::${calcType}::${JSON.stringify(currentParams)}`;
    const cached = this._cache[cacheKey];
    if (cached && Date.now() - cached.ts < 60000) return cached.data;

    try {
      const data = await API.get('/api/smart/recommend-params', {
        page: pageKey,
        calc_type: calcType,
        current: JSON.stringify(currentParams)
      });
      this._cache[cacheKey] = { ts: Date.now(), data };
      return data || {};
    } catch {
      return {};
    }
  },

  /** 获取相似历史记录 */
  async similarHistory(pageKey, calcType, params = {}, limit = 3) {
    try {
      const data = await API.get('/api/smart/similar-history', {
        page: pageKey,
        calc_type: calcType,
        params: JSON.stringify(params),
        limit
      });
      return Array.isArray(data?.items) ? data.items : [];
    } catch {
      return [];
    }
  }
};

// ============================================================
// SceneBarHelper 场景模板栏渲染辅助
// 在 Alpine 页面组件中通过 SmartPresets.getScenes() 拉取场景列表
// applyScene(scene) 自动合并 params 并记录到 SmartHistory
// ============================================================
const SceneBarHelper = {
  /** 应用场景模板到当前 params,返回新对象 */
  apply(pageKey, scene, currentParams, calcType = '') {
    const merged = SmartPresets.applyScene(scene, currentParams);
    SmartHistory.record(pageKey, merged, calcType, { source: 'scene', sceneKey: scene.key });
    return merged;
  }
};

// ============================================================
// SmartAIButton 全局页面级 AI 浮动按钮
// 在页面右下角显示,点击携带当前页面上下文进入 AI 聊天
// 通过 window.SmartAIButton.open(pageKey, params, calcType) 调用
// ============================================================
const SmartAIButton = {
  /**
   * 打开 AI 聊天,携带当前页面上下文
   * @param {string} pageKey 当前页面 key(如 'engineering')
   * @param {object} params 当前页面参数
   * @param {string} calcType 计算类型(可选)
   * @param {string} question 用户问题(可选,默认让 AI 主动分析)
   */
  async open(pageKey, params = {}, calcType = '', question = '') {
    // 把上下文存到 sessionStorage,AI 聊天页加载时读取
    const context = {
      pageKey,
      pageTitle: (window.PAGE_NAMES && window.PAGE_NAMES[pageKey]) || pageKey,
      calcType,
      params,
      ts: Date.now()
    };
    sessionStorage.setItem('ai_chat_context', JSON.stringify(context));

    // 跳转到 AI 聊天页
    if (window.App && typeof App.navigate === 'function') {
      App.navigate('ai_chat');
    } else {
      location.hash = '#/ai_chat';
    }

    // 如果有预设问题,存到 sessionStorage 由 ai_chat.js 读取并发送
    if (question) {
      sessionStorage.setItem('ai_chat_pending_question', question);
    }
  },

  /** 一键应用 AI 返回的建议参数到当前页面(通过自定义事件通知) */
  applySuggestion(pageKey, suggestedParams) {
    window.dispatchEvent(new CustomEvent('smart-ai-apply', {
      detail: { pageKey, params: suggestedParams }
    }));
  }
};

// ============================================================
// 扩展场景模板:terminal_design / quotation / project / business_integration / export_center
// ============================================================
// ---- 端子设计(按端子类型分组)----
SMART_SCENES.terminal_design = [
  // 原有 5 个场景（保留向后兼容）
  { key: 'faston',        label: 'FASTON 快接端子', icon: 'plug',              desc: '0.8mm C5191 / 4.8mm 插片', params: { terminal_type: 'faston', material: 'C5191', thickness: 0.8, width: 12, bend_count: 2, voltage: 600, current: 15 } },
  { key: 'cold_press',    label: '冷压端子',       icon: 'link',              desc: '0.6mm C2680 / 压接式',     params: { terminal_type: 'cold_press', material: 'C2680', thickness: 0.6, width: 8,  bend_count: 1, voltage: 300, current: 10 } },
  { key: 'spring_contact',label: '弹片接触端子',   icon: 'zap',               desc: '0.5mm SUS301 / 弹片式',    params: { terminal_type: 'spring_contact', material: 'SUS301', thickness: 0.5, width: 6,  bend_count: 3, voltage: 50,  current: 3 } },
  { key: 'pcb_pin',       label: 'PCB 焊接端子',   icon: 'circuit-board',     desc: '0.4mm C2680 / 插板焊接',   params: { terminal_type: 'pcb_pin', material: 'C2680', thickness: 0.4, width: 5,  bend_count: 1, voltage: 100, current: 5 } },
  { key: 'auto_terminal', label: '汽车电源端子',   icon: 'cable',             desc: '0.8mm C5191 / 大电流',     params: { terminal_type: 'auto_terminal', material: 'C5191', thickness: 0.8, width: 15, bend_count: 2, voltage: 12,  current: 30 } },
  // 新增 7 个场景（对齐 v2 端子库扩展）
  { key: 'faston_locked',   label: '带锁插簧端子',   icon: 'lock',            desc: '0.6mm C5191 / 防脱落 / 电机专用',    params: { terminal_type: 'faston_locked',   material: 'C5191',   thickness: 0.6, width: 6.3,  bend_count: 3, voltage: 250, current: 16 } },
  { key: 'high_temp',       label: '耐高温端子',     icon: 'flame',           desc: '0.5mm SUS301 / 200℃ / 发热盘',       params: { terminal_type: 'faston_high_temp', material: 'SUS301', thickness: 0.5, width: 6.3,  bend_count: 2, voltage: 250, current: 10 } },
  { key: 'pin_header',      label: 'PCB 排针端子',   icon: 'grid-3x3',        desc: '0.3mm C5191 / 2.54mm 间距 / 多Pin',  params: { terminal_type: 'pin_header',      material: 'C5191',   thickness: 0.3, width: 2.54, bend_count: 0, voltage: 50,  current: 3 } },
  { key: 'waterproof',      label: '防水连接器',     icon: 'droplet',         desc: '0.5mm C5191 / IP67 / 净水器',        params: { terminal_type: 'waterproof_connector', material: 'C5191', thickness: 0.5, width: 8, bend_count: 1, voltage: 24, current: 5 } },
  { key: 'thermostat',      label: '温控器端子',     icon: 'thermometer',     desc: '0.3mm C17200 / 180℃ / 双金属',       params: { terminal_type: 'thermostat_terminal', material: 'C17200', thickness: 0.3, width: 6.3, bend_count: 4, voltage: 250, current: 16 } },
  { key: 'safety_ground',   label: '安规接地端子',   icon: 'shield-check',    desc: '0.8mm H62 / ≤0.1Ω / GB4706.1',       params: { terminal_type: 'safety_ground_terminal', material: 'H62', thickness: 0.8, width: 10, bend_count: 1, voltage: 250, current: 25 } },
  { key: 'motor_vibration', label: '电机抗震端子',   icon: 'vibrate',         desc: '0.6mm C5191 / 带锁 / 10G抗振',       params: { terminal_type: 'motor_vibration_terminal', material: 'C5191', thickness: 0.6, width: 4.8, bend_count: 2, voltage: 250, current: 10 } }
];

// ---- 端子类型卡片化(用于卡片选择) ----
const SMART_TERMINAL_TYPES = [
  // 原有 5 个（保留向后兼容）
  { value: 'faston',         label: 'FASTON 快接',  icon: 'plug',          desc: '4.8/6.3mm 插片 · 家电/汽车' },
  { value: 'cold_press',     label: '冷压端子',    icon: 'link',          desc: '压接式 · 线束连接' },
  { value: 'spring_contact', label: '弹片接触',    icon: 'zap',           desc: '弹性接触 · 连接器' },
  { value: 'pcb_pin',        label: 'PCB 焊接',    icon: 'circuit-board', desc: '插件焊接 · 电路板' },
  { value: 'auto_terminal',  label: '汽车电源',    icon: 'cable',         desc: '大电流 · 整车线束' },
  // 新增 7 个（对齐 v2 端子库扩展）
  { value: 'faston_locked',         label: '带锁插簧',   icon: 'lock',            desc: '防脱落 · 电机/震动家电' },
  { value: 'faston_high_temp',      label: '耐高温端子', icon: 'flame',           desc: '200℃ · 发热盘/温控器' },
  { value: 'pin_header',            label: 'PCB 排针',   icon: 'grid-3x3',        desc: '2.54mm 间距 · 多Pin' },
  { value: 'waterproof_connector',  label: '防水连接器', icon: 'droplet',         desc: 'IP67 · 加湿器/净水器' },
  { value: 'thermostat_terminal',   label: '温控器端子', icon: 'thermometer',     desc: '180℃ · 双金属/温控' },
  { value: 'safety_ground_terminal',label: '安规接地',   icon: 'shield-check',    desc: '≤0.1Ω · GB4706.1 合规' },
  { value: 'motor_vibration_terminal', label: '电机抗震', icon: 'vibrate',       desc: '带锁 · 10G 抗振' }
];

// ---- 端子工艺路线卡片(v2 新增：自动化量产/手工/焊板/对插四类) ----
const SMART_PROCESS_ROUTES = [
  { value: 'automatic', label: '连绕量产', icon: 'fast-forward',  desc: '全自动端子机 · 横带连带 · 300~800冲次/分' },
  { value: 'manual',    label: '散粒手工', icon: 'hand',          desc: '半自动压接 · 小批量/售后 · 30~60次/分' },
  { value: 'solder',    label: '焊板式',   icon: 'circuit-board', desc: 'PCB焊接 · 板端对线束 · SMT线体节拍' },
  { value: 'inline',    label: '对插组装', icon: 'plug-zap',      desc: '线束公母对插 · 内部线束中转 · 30~60次/分' }
];

// ---- 报价管理场景模板 ----
SMART_SCENES.quotation = [
  { key: 'auto_terminal',  label: '汽车端子报价', icon: 'cable',       desc: 'C5191 / 0.8mm / 50万件/月', params: { product_type: 'auto_terminal',  material: 'C5191', thickness: 0.8, weight: 0.003, quantity: 500000, complexity: 'medium' } },
  { key: 'connector',      label: '连接器报价',   icon: 'plug',        desc: 'C2680 / 0.5mm / 100万件/月', params: { product_type: 'connector',      material: 'C2680', thickness: 0.5, weight: 0.001, quantity: 1000000, complexity: 'high' } },
  { key: 'appliance',      label: '家电支架报价', icon: 'frame',       desc: 'SPCC / 1.0mm / 10万件/月',   params: { product_type: 'appliance',      material: 'SPCC',  thickness: 1.0, weight: 0.050, quantity: 100000, complexity: 'low' } },
  { key: 'precision_part', label: '精密件报价',   icon: 'crosshair',   desc: 'SUS304 / 0.3mm / 30万件/月', params: { product_type: 'precision_part', material: 'SUS304', thickness: 0.3, weight: 0.002, quantity: 300000, complexity: 'high' } }
];

// ---- 报价复杂度卡片 ----
const SMART_QUOTE_COMPLEXITY = [
  { value: 'low',    label: '简单件', icon: 'circle',       desc: '单工序 · 1-3 工位 · 公差 ±0.05' },
  { value: 'medium', label: '中等件', icon: 'circle-dot',   desc: '复合模 · 4-8 工位 · 公差 ±0.03' },
  { value: 'high',   label: '复杂件', icon: 'target',       desc: '级进模 · 8+ 工位 · 公差 ±0.01' }
];

// ---- 项目管理场景模板 ----
SMART_SCENES.project = [
  { key: 'auto_terminal',  label: '汽车端子项目', icon: 'cable',           desc: '50万件/月 · 6个月 · 级进模', params: { product_type: 'auto_terminal',  estimated_duration: 180, complexity: 'medium', team_size: 4 } },
  { key: 'connector',      label: '连接器项目',   icon: 'plug',            desc: '100万件/月 · 4个月 · 级进模', params: { product_type: 'connector',      estimated_duration: 120, complexity: 'high',   team_size: 5 } },
  { key: 'appliance',      label: '家电支架项目', icon: 'frame',           desc: '10万件/月 · 3个月 · 复合模',  params: { product_type: 'appliance',      estimated_duration: 90,  complexity: 'low',    team_size: 3 } },
  { key: 'precision_part', label: '精密件项目',   icon: 'crosshair',       desc: '30万件/月 · 5个月 · 级进模',  params: { product_type: 'precision_part', estimated_duration: 150, complexity: 'high',   team_size: 5 } }
];

// ---- 项目状态卡片 ----
const SMART_PROJECT_STATUS = [
  { value: 'planning',   label: '规划中', icon: 'clipboard',    desc: '需求确认 · 方案设计' },
  { value: 'in_progress',label: '进行中', icon: 'loader',       desc: '设计/制造/调试中' },
  { value: 'testing',    label: '测试中', icon: 'flask-conical',desc: '试模/样件验证' },
  { value: 'completed',  label: '已完成', icon: 'check-circle', desc: '交付/验收完成' },
  { value: 'on_hold',    label: '暂停',   icon: 'pause-circle', desc: '暂停等待资源' }
];

// ---- 业务集成场景模板 ----
SMART_SCENES.business_integration = [
  { key: 'kingdee',  label: '金蝶 ERP',  icon: 'database',   desc: '金蝶 K3 Cloud · 物料/订单同步', params: { integration_type: 'erp', vendor: 'kingdee',  api_version: 'K3_Cloud' } },
  { key: 'sap',      label: 'SAP ERP',   icon: 'server',     desc: 'SAP S/4HANA · 工单/库存同步',   params: { integration_type: 'erp', vendor: 'sap',       api_version: 'S4HANA' } },
  { key: 'mes_local',label: '本地 MES',  icon: 'factory',    desc: '车间制造执行 · 工序/质检',     params: { integration_type: 'mes', vendor: 'local',     api_version: '1.0' } },
  { key: 'wms',      label: 'WMS 仓储',  icon: 'warehouse',  desc: '仓储管理 · 入库/出库/盘点',     params: { integration_type: 'wms', vendor: 'local',     api_version: '1.0' } }
];

// ---- 业务集成类型卡片 ----
const SMART_INTEGRATION_TYPES = [
  { value: 'erp', label: 'ERP 系统', icon: 'database',  desc: '企业资源计划 · 订单/物料/工单' },
  { value: 'mes', label: 'MES 系统', icon: 'factory',   desc: '制造执行 · 工序/质检/设备' },
  { value: 'wms', label: 'WMS 系统', icon: 'warehouse', desc: '仓储管理 · 出入库/盘点' },
  { value: 'crm', label: 'CRM 系统', icon: 'users',     desc: '客户关系 · 客户/商机/合同' }
];

// ---- 导出中心场景模板 ----
SMART_SCENES.export_center = [
  { key: 'calc_history',  label: '计算历史导出', icon: 'file-text',   desc: '近 30 天计算记录 · Excel', params: { export_type: 'calc_history',  format: 'xlsx', date_range: 30 } },
  { key: 'quotation_all', label: '报价单导出',   icon: 'receipt',    desc: '全部报价单 · PDF 批量',    params: { export_type: 'quotation',     format: 'pdf',  status: 'all' } },
  { key: 'project_report',label: '项目报告导出', icon: 'folder',     desc: '项目进度 · Word 周报',     params: { export_type: 'project',       format: 'docx', report_type: 'weekly' } },
  { key: 'material_list', label: '材料清单导出', icon: 'package',    desc: '材料库全量 · Excel',       params: { export_type: 'material',      format: 'xlsx', scope: 'all' } }
];

// ---- 备份场景模板 ----
SMART_SCENES.backup = [
  { key: 'full',     label: '全量备份', icon: 'database',     desc: '数据库 + 配置 + 图纸 + 日志', params: { backup_type: 'full',     include_logs: true,  include_drawings: true } },
  { key: 'db_only',  label: '仅数据库', icon: 'hard-drive',   desc: '仅 calculation_history.db',   params: { backup_type: 'db_only',  include_logs: false, include_drawings: false } },
  { key: 'config',   label: '配置备份', icon: 'settings-2',   desc: 'config.json + ai_prompts',    params: { backup_type: 'config',   include_logs: false, include_drawings: false } }
];

// ---- 通知中心智能分级 ----
const SMART_NOTIFICATION_LEVELS = [
  { value: 'urgent', label: '紧急', icon: 'alert-octagon', desc: '系统错误 · 立即处理', color: 'danger' },
  { value: 'warning',label: '警告', icon: 'alert-triangle',desc: '异常预警 · 当日处理', color: 'warning' },
  { value: 'info',   label: '通知', icon: 'info',          desc: '业务消息 · 知晓即可', color: 'info' },
  { value: 'success',label: '成功', icon: 'check-circle',  desc: '操作完成 · 自动归档', color: 'success' }
];

// ---- 系统管理角色模板 ----
const SMART_ROLE_TEMPLATES = [
  { value: 'admin',        label: '管理员',   icon: 'shield-check', desc: '全部权限 · 系统配置/用户管理' },
  { value: 'designer',     label: '设计工程师', icon: 'pen-tool',    desc: '设计核心 · 计算/绘图/AI' },
  { value: 'project_mgr',  label: '项目经理', icon: 'folder-kanban',desc: '业务管理 · 报价/项目/统计' },
  { value: 'viewer',       label: '只读用户', icon: 'eye',          desc: '查看权限 · 不可修改' }
];

// ---- 3D 模具验证预设视角 ----
const SMART_3D_VIEWS = [
  { value: 'iso',     label: '等轴测',   icon: 'box',           desc: '默认三维视角' },
  { value: 'top',     label: '俯视',     icon: 'square',        desc: '从上方俯瞰' },
  { value: 'front',   label: '前视',     icon: 'rectangle-horizontal', desc: '正面视图' },
  { value: 'section', label: '剖面',     icon: 'layers',        desc: '剖面透视' },
  { value: 'explode', label: '爆炸图',   icon: 'grid-3x3',      desc: '零件分解' }
];

// ---- 健康检查修复建议 ----
const SMART_HEALTH_FIXES = [
  { issue: 'database_locked', label: '数据库锁定', fix: '清理 WAL/SHM 文件', icon: 'database' },
  { issue: 'disk_full',       label: '磁盘空间不足', fix: '清理日志与备份', icon: 'hard-drive' },
  { issue: 'ai_unconfigured', label: 'AI 未配置',   fix: '一键配置默认 LLM', icon: 'sparkles' },
  { issue: 'log_bloat',       label: '日志过大',   fix: '归档并压缩旧日志', icon: 'file-text' }
];

// ---- 材料管理场景模板(按应用工况分组)----
SMART_SCENES.material = [
  { key: 'auto_terminal',  label: '汽车端子',   icon: 'cable',       desc: 'C5191 磷青铜 · 高强度导电',     params: { application: 'auto_terminal',  category: '铜合金',    thickness: 0.8 } },
  { key: 'connector',      label: '连接器',     icon: 'plug',        desc: 'C2680 黄铜 · 易成形高产',       params: { application: 'connector',      category: '铜合金',    thickness: 0.5 } },
  { key: 'appliance',      label: '家电支架',   icon: 'frame',       desc: 'SPCC 冷轧钢 · 成本优先',        params: { application: 'appliance',      category: '碳钢',     thickness: 1.0 } },
  { key: 'precision_part', label: '精密件',     icon: 'crosshair',   desc: 'SUS304 不锈钢 · 高稳定性',      params: { application: 'precision_part', category: '不锈钢', thickness: 0.3 } }
];

// ---- 材料工况卡片(用于按工况推荐材料)----
const SMART_MATERIAL_APPLICATIONS = [
  { value: 'auto_terminal',  label: '汽车端子',   icon: 'cable',     desc: '高强度+良好导电 · 50-100万件/月' },
  { value: 'connector',      label: '连接器',     icon: 'plug',      desc: '易成形+高插拔寿命 · 100万件/月以上' },
  { value: 'appliance',      label: '家电支架',   icon: 'frame',     desc: '通用结构+成本最低 · 10万件/月' },
  { value: 'precision_part', label: '精密件',     icon: 'crosshair', desc: '高稳定性+耐腐蚀 · 30万件/月' }
];

// ---- 材料分类卡片(扩展原有 steel/stainless/copper/aluminum/spring)----
const SMART_MATERIAL_CATEGORIES = [
  { value: '',          label: '全部',     icon: 'layers',       desc: '所有材料' },
  { value: '碳钢',      label: '碳钢',     icon: 'shield',       desc: '碳钢/结构钢 · 通用结构件' },
  { value: '不锈钢',    label: '不锈钢',   icon: 'shield-check', desc: '耐腐蚀 · 精密件/外观件' },
  { value: '铜合金',    label: '铜合金',   icon: 'circle-dot',   desc: '导电良好 · 端子/连接器' },
  { value: '铝合金',    label: '铝合金',   icon: 'hexagon',      desc: '轻量化 · 汽车/3C' },
  { value: '弹簧钢',    label: '弹簧钢',   icon: 'zap',          desc: '高弹性 · 弹片/接触件' },
  { value: '模具钢',    label: '模具钢',   icon: 'wrench',       desc: '模具材料 · Cr12MoV/SKD11' },
  { value: '钛合金',    label: '钛合金',   icon: 'atom',         desc: '高强度轻量化 · TC4' }
];

// ---- 图纸管理场景模板(按图纸类型快速筛选+应用规范)----
SMART_SCENES.drawing_management = [
  { key: 'auto_terminal',  label: '汽车端子图纸', icon: 'cable',     desc: '0.8mm C5191 · 级进模排样',     params: { category: 'terminal',  material: 'C5191', thickness: 0.8 } },
  { key: 'connector',      label: '连接器图纸',   icon: 'plug',      desc: '0.5mm C2680 · 高产多工位',     params: { category: 'terminal',  material: 'C2680', thickness: 0.5 } },
  { key: 'appliance',      label: '家电支架图纸', icon: 'frame',     desc: '1.0mm SPCC · 复合模',          params: { category: 'punch',     material: 'SPCC',  thickness: 1.0 } },
  { key: 'bending_part',   label: '弯曲件图纸',   icon: 'git-commit-horizontal', desc: 'V/U/W 弯曲 · 多步成形', params: { category: 'bending' } },
  { key: 'forming_part',   label: '成形件图纸',   icon: 'box',       desc: '拉伸/翻边/压筋',               params: { category: 'forming' } },
  { key: 'assembly',       label: '装配图',       icon: 'puzzle',    desc: '模具装配 · BOM 清单',          params: { category: 'assembly' } }
];

// ---- 图纸分类卡片(智能分类)----
const SMART_DRAWING_CATEGORIES = [
  { value: '',          label: '全部',     icon: 'layers',       desc: '所有图纸' },
  { value: 'punch',     label: '冲裁',     icon: 'scissors',     desc: '冲孔/落料工序图' },
  { value: 'bending',   label: '弯曲',     icon: 'git-commit-horizontal', desc: 'V/U/W 弯曲成形图' },
  { value: 'forming',   label: '成型',     icon: 'box',          desc: '拉伸/翻边/压筋图' },
  { value: 'assembly',  label: '装配',     icon: 'puzzle',       desc: '模具总装图' },
  { value: 'terminal',  label: '端子',     icon: 'cpu',          desc: '端子/连接器零件图' },
  { value: '110系列端子', label: '110系列',  icon: 'zap',         desc: '微电流信号 2.8mm' },
  { value: '187系列端子', label: '187系列',  icon: 'zap',         desc: '中小电流 4.75mm' },
  { value: '205系列端子', label: '205系列',  icon: 'zap',         desc: '欧规辅助电源 5.2mm' },
  { value: '250系列端子', label: '250系列',  icon: 'zap',         desc: '主力电源 6.35mm' },
  { value: '312系列端子', label: '312系列',  icon: 'zap',         desc: '大电流 7.92mm' },
  { value: '375系列端子', label: '375系列',  icon: 'zap',         desc: '超大电流 9.5mm' },
  { value: '辅助类端子',  label: '辅助类',   icon: 'plug',        desc: 'OT/U型/管型端子' },
];

// ---- CAD 工具场景模板(按设计阶段推荐工具)----
SMART_SCENES.cad_tools = [
  { key: 'blanking_design', label: '冲裁模设计',   icon: 'scissors',  desc: '凸凹模/冲头/漏料孔',     params: { stage: 'blanking',  tools: ['punch_designer', 'die_clearance', 'strip_layout'] } },
  { key: 'bending_design',  label: '弯曲模设计',   icon: 'git-commit-horizontal', desc: '弯曲半径/回弹补偿', params: { stage: 'bending',   tools: ['bend_compensate', 'k_factor_calc'] } },
  { key: 'progressive',     label: '级进模排样',   icon: 'layers',    desc: '条料排样/工位分配',       params: { stage: 'layout',    tools: ['strip_layout', 'station_planner', 'utilization_calc'] } },
  { key: 'assembly_check',  label: '装配检查',     icon: 'puzzle',    desc: '干涉检查/BOM 校对',       params: { stage: 'assembly',  tools: ['interference_check', 'bom_export'] } }
];

// ---- CAD 工具列表(按上下文推荐)----
const SMART_CAD_TOOLS = [
  { value: 'punch_designer',    label: '凸模生成器',     icon: 'square',       desc: '基于刃口形状自动生成凸模',         stage: ['blanking'] },
  { value: 'die_clearance',     label: '凹模间隙计算',   icon: 'move',         desc: '按材料+厚度推荐合理间隙',           stage: ['blanking'] },
  { value: 'strip_layout',      label: '条料排样',       icon: 'align-justify', desc: '自动排样+利用率计算',               stage: ['blanking', 'layout'] },
  { value: 'bend_compensate',   label: '回弹补偿',       icon: 'rotate-cw',    desc: '弯曲回弹量自动补偿',                 stage: ['bending'] },
  { value: 'k_factor_calc',     label: 'K 因子计算',     icon: 'calculator',   desc: '中性层系数自动查表',                 stage: ['bending'] },
  { value: 'station_planner',   label: '工位规划器',     icon: 'layers-3',     desc: '级进模工位自动分配',                 stage: ['layout'] },
  { value: 'utilization_calc',  label: '利用率计算',     icon: 'pie-chart',    desc: '材料利用率实时计算',                 stage: ['layout'] },
  { value: 'interference_check',label: '干涉检查',       icon: 'alert-triangle', desc: '装配干涉一键检测',                  stage: ['assembly'] },
  { value: 'bom_export',        label: 'BOM 导出',       icon: 'file-text',    desc: '零件清单自动生成',                   stage: ['assembly'] }
];

// ---- 3D 模具验证场景模板 ----
SMART_SCENES.mold_3d = [
  { key: 'progressive_demo', label: '级进模演示',   icon: 'layers',    desc: '8 工位级进模 · 含送料/冲裁/弯曲', params: { mold_type: 'progressive', stations: 8,  view: 'iso' } },
  { key: 'compound_demo',    label: '复合模演示',   icon: 'box',       desc: '冲裁+弯曲一体 · 单工序',          params: { mold_type: 'compound',  stations: 1,  view: 'iso' } },
  { key: 'drawing_demo',     label: '拉伸模演示',   icon: 'arrow-down-to-line', desc: '圆筒拉伸 · 三步成形',     params: { mold_type: 'drawing',   stations: 3,  view: 'section' } },
  { key: 'assembly_explode', label: '装配爆炸图',   icon: 'grid-3x3',  desc: '全零件分解 · BOM 联动',           params: { mold_type: 'assembly', view: 'explode' } }
];

// ---- 导出中心模板(已存在 export_center,这里补充批量预设)----
const SMART_EXPORT_PRESETS = [
  { value: 'calc_history_excel',  label: '计算历史 Excel', icon: 'file-text',   desc: '近 30 天 · 含参数/结果/时间',     params: { type: 'calc_history',  format: 'xlsx', days: 30 } },
  { value: 'quotation_pdf_batch', label: '报价单 PDF 批量', icon: 'receipt',    desc: '全部待审批报价 · 批量生成 PDF',  params: { type: 'quotation',     format: 'pdf',  status: 'pending' } },
  { value: 'project_report_docx', label: '项目周报 Word',   icon: 'folder',     desc: '本周项目进度 · 含图表',           params: { type: 'project',       format: 'docx', period: 'weekly' } },
  { value: 'material_list_xlsx',  label: '材料清单 Excel',  icon: 'package',    desc: '全量材料库 · 含力学性能',         params: { type: 'material',      format: 'xlsx', scope: 'all' } },
  { value: 'drawing_archive_zip', label: '图纸归档 ZIP',    icon: 'file-archive', desc: '全部图纸 + 版本历史',            params: { type: 'drawing',       format: 'zip',  scope: 'all' } }
];

// ---- 通知中心智能快捷处理 ----
const SMART_NOTIFICATION_ACTIONS = [
  { value: 'acknowledge', label: '已知悉',   icon: 'check',         desc: '标记已读,无需进一步操作' },
  { value: 'defer',       label: '稍后处理', icon: 'clock',         desc: '延后 2 小时再次提醒' },
  { value: 'assign',      label: '指派他人', icon: 'user-plus',     desc: '转交给团队成员处理' },
  { value: 'resolve',     label: '立即解决', icon: 'check-circle',  desc: '跳转到详情页处理' }
];

// ---- 系统管理权限向导 ----
const SMART_PERMISSION_WIZARD = [
  { step: 1, label: '选择角色模板',   icon: 'shield-check',  desc: '从预设角色中选择基础权限' },
  { step: 2, label: '调整模块权限',   icon: 'sliders',       desc: '按需开启/关闭模块访问' },
  { step: 3, label: '设置数据范围',   icon: 'database',      desc: '限定可见项目/客户范围' },
  { step: 4, label: '确认并应用',     icon: 'check-circle',  desc: '预览权限摘要并保存' }
];

// ---- 备份策略智能推荐 ----
const SMART_BACKUP_STRATEGIES = [
  { value: 'daily_full',    label: '每日全量',   icon: 'database',     desc: '每天凌晨自动全量备份 · 占用空间大' },
  { value: 'weekly_inc',    label: '每周增量',   icon: 'layers',       desc: '每周全量+每日增量 · 推荐',         recommended: true },
  { value: 'manual',        label: '手动备份',   icon: 'hand',         desc: '仅手动触发 · 适合数据量小' },
  { value: 'cloud_sync',    label: '云同步',     icon: 'cloud',        desc: '实时同步到云存储 · 需配置' }
];

// ---- 帮助中心智能搜索分类 ----
const SMART_HELP_CATEGORIES = [
  { value: 'getting_started', label: '快速上手',   icon: 'rocket',       desc: '安装/登录/首次使用' },
  { value: 'calculation',     label: '计算功能',   icon: 'calculator',   desc: '冲压力/弯曲/展开等' },
  { value: 'mold_design',     label: '模具设计',   icon: 'box',          desc: '级进模/复合模/模具钢' },
  { value: 'quotation',       label: '报价管理',   icon: 'receipt',      desc: '客户/报价单/成本' },
  { value: 'ai_assistant',    label: 'AI 助手',    icon: 'sparkles',     desc: 'AI 聊天/审图/选材' },
  { value: 'troubleshooting', label: '故障排查',   icon: 'wrench',       desc: '常见错误/性能问题' }
];

// ---- 设置页配置向导 ----
const SMART_SETUP_WIZARD = [
  { step: 1, label: '基本配置',     icon: 'settings-2',  desc: '工作目录/语言/主题' },
  { step: 2, label: '数据库配置',   icon: 'database',    desc: '数据库位置/备份策略' },
  { step: 3, label: 'AI 配置',      icon: 'sparkles',    desc: 'LLM 提供商/API Key' },
  { step: 4, label: '集成配置',     icon: 'plug',        desc: 'ERP/MES/CAD 集成' },
  { step: 5, label: '完成',         icon: 'check-circle', desc: '保存并开始使用' }
];

// ---- AI 设置模型推荐 ----
const SMART_LLM_RECOMMENDATIONS = [
  { value: 'deepseek', label: 'DeepSeek',  icon: 'sparkles', desc: '性价比之王 · 中文表现优秀 · 推荐首选', recommended: true,  cost: '低', speed: '快' },
  { value: 'qwen',     label: '通义千问',   icon: 'sparkles', desc: '阿里开源 · 多模态支持 · 工业领域优化',  recommended: false, cost: '中', speed: '中' },
  { value: 'gpt4o',    label: 'GPT-4o',    icon: 'sparkles', desc: 'OpenAI · 综合能力最强 · 价格较高',      recommended: false, cost: '高', speed: '中' },
  { value: 'glm',      label: '智谱 GLM',   icon: 'sparkles', desc: '国产开源 · 可本地部署 · 数据安全',      recommended: false, cost: '低', speed: '快' }
];

// 暴露到全局
window.PARAM_LABELS = PARAM_LABELS;
window.SMART_THICKNESS = SMART_THICKNESS;
window.SMART_ANGLES = SMART_ANGLES;
window.SMART_STATIONS = SMART_STATIONS;
window.SMART_STROKES = SMART_STROKES;
window.SMART_HARDNESS = SMART_HARDNESS;
window.SMART_PITCH = SMART_PITCH;
window.SMART_STRIP_WIDTH = SMART_STRIP_WIDTH;
window.SMART_LUBRICATION = SMART_LUBRICATION;
window.SMART_LAYOUT_TYPES = SMART_LAYOUT_TYPES;
window.SMART_DIE_STEEL = SMART_DIE_STEEL;
window.SMART_SCENES = SMART_SCENES;
window.SMART_TERMINAL_TYPES = SMART_TERMINAL_TYPES;
window.SMART_PROCESS_ROUTES = SMART_PROCESS_ROUTES;
window.SMART_QUOTE_COMPLEXITY = SMART_QUOTE_COMPLEXITY;
window.SMART_PROJECT_STATUS = SMART_PROJECT_STATUS;
window.SMART_INTEGRATION_TYPES = SMART_INTEGRATION_TYPES;
window.SMART_NOTIFICATION_LEVELS = SMART_NOTIFICATION_LEVELS;
window.SMART_ROLE_TEMPLATES = SMART_ROLE_TEMPLATES;
window.SMART_3D_VIEWS = SMART_3D_VIEWS;
window.SMART_HEALTH_FIXES = SMART_HEALTH_FIXES;
window.SMART_MATERIAL_APPLICATIONS = SMART_MATERIAL_APPLICATIONS;
window.SMART_MATERIAL_CATEGORIES = SMART_MATERIAL_CATEGORIES;
window.SMART_DRAWING_CATEGORIES = SMART_DRAWING_CATEGORIES;
window.SMART_CAD_TOOLS = SMART_CAD_TOOLS;
window.SMART_EXPORT_PRESETS = SMART_EXPORT_PRESETS;
window.SMART_NOTIFICATION_ACTIONS = SMART_NOTIFICATION_ACTIONS;
window.SMART_PERMISSION_WIZARD = SMART_PERMISSION_WIZARD;
window.SMART_BACKUP_STRATEGIES = SMART_BACKUP_STRATEGIES;
window.SMART_HELP_CATEGORIES = SMART_HELP_CATEGORIES;
window.SMART_SETUP_WIZARD = SMART_SETUP_WIZARD;
window.SMART_LLM_RECOMMENDATIONS = SMART_LLM_RECOMMENDATIONS;
window.SmartPresets = SmartPresets;
window.SmartHistory = SmartHistory;
window.SmartSuggest = SmartSuggest;
window.SceneBarHelper = SceneBarHelper;
window.SmartAIButton = SmartAIButton;