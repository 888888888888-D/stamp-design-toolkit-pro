/**
 * 3D 模具冲压中心 —— 前端核心
 *
 * 功能：
 *  - Three.js 参数化模具渲染（从后端 /api/stamping-3d/build 获取组件）
 *  - 冲压过程仿真动画（60 帧关键帧驱动）
 *  - 力-位移曲线实时绘制
 *  - 组件选择 / 隔离 / 显隐 / 爆炸视图
 *  - 干涉检查、工艺力计算、3D 导出（STL/OBJ/Three.js）
 *  - 截图导出
 */

function stamping3dCenterPage() {
  // 标记对象跳过 Alpine/Vue 响应式代理：THREE 对象若被 Proxy 包裹，
  // WebGLRenderer 读取 modelViewMatrix 等只读属性时会抛 TypeError。
  const raw = (obj) => {
    if (obj && typeof obj === 'object') {
      try { Object.defineProperty(obj, '__v_skip', { value: true, configurable: true }); } catch (e) { /* ignore */ }
    }
    return obj;
  };
  return {
    // ---- 状态 ----
    config: {
      die_type: 'blanking',
      part_thickness: 0.5,
      part_material: 'C5191',
      production_volume: 'medium',
      die_length: 250,
      die_width: 200,
      punch_diameter: 10,
      punch_length: 60,
      spm: 200,
      stripper_stroke: 12,
      bend_angle: 90,
      bend_radius: 2.0,
      draw_diameter: 30,
      draw_depth: 15,
    },
    dieTypes: [],
    materials: [],
    exportFormats: [],
    exportFormat: 'stl',
    exportFilename: 'stamping_die',
    exportResult: null,
    exporting: false,

    components: [],
    componentGroups: {},
    modelStats: {},
    modelBuilt: false,
    building: false,

    simulationResult: null,
    simulationReady: false,
    simPlaying: false,
    simFrame: 0,
    simSpeed: 1,
    simRAF: null,
    simLastTime: 0,

    analysisResult: null,
    analyzing: false,

    selectedId: null,
    selectedComponent: null,
    isolatedId: null,

    rightTab: 'params',
    autoRotate: false,
    pipelineRunning: false,
    statusMessage: '就绪',

    // Three.js 内部（不绑定到 Alpine 响应式）
    _scene: null,
    _camera: null,
    _renderer: null,
    _controls: null,
    _meshMap: raw({}),       // id -> mesh（跳过响应式代理）
    _originalY: raw({}),     // id -> 原始 Y 位置
    _raycaster: null,
    _mouse: null,
    _animationId: null,
    _forceChartCtx: null,

    // ==================================================================
    // 初始化
    // ==================================================================
    async init() {
      await this.loadConfig();
      await this.initThree();
      this.drawForceChart();
      this.statusMessage = '3D 引擎就绪，点击"构建模型"开始';
    },

    async loadConfig() {
      try {
        const resp = await API.request('GET', '/api/stamping-3d/config');
        if (resp.success) {
          this.dieTypes = resp.data.die_types || [];
          this.materials = resp.data.materials || [];
          this.exportFormats = resp.data.export_formats || [];
          if (resp.data.default_config) {
            Object.assign(this.config, resp.data.default_config);
          }
        }
      } catch (e) {
        console.error('加载配置失败', e);
        // 降级数据
        this.dieTypes = [
          { key: 'blanking', label: '冲裁模', desc: '冲孔落料切边' },
          { key: 'bending', label: '弯曲模', desc: 'V形U形弯曲' },
          { key: 'drawing', label: '拉深模', desc: '圆筒拉深成型' },
          { key: 'progressive', label: '级进模', desc: '多工位连续冲压' },
          { key: 'compound', label: '复合模', desc: '冲孔落料复合' },
        ];
        this.materials = [
          { key: 'C5191', name: '磷青铜 C5191' },
          { key: 'SPCC', name: '冷轧板 SPCC' },
          { key: 'SUS301', name: '不锈钢 SUS301' },
        ];
      }
    },

    // ==================================================================
    // Three.js 初始化
    // ==================================================================
    async initThree() {
      const container = document.getElementById('s3d-container');
      if (!container) return;

      // 动态加载 Three.js
      await this._loadThreeLibs();

      const loading = document.getElementById('s3d-loading');
      if (loading) loading.style.display = 'none';

      const width = container.clientWidth;
      const height = container.clientHeight;

      this._scene = raw(new THREE.Scene());
      this._scene.background = new THREE.Color(0x0a0e17);
      this._scene.fog = new THREE.Fog(0x0a0e17, 600, 1200);

      this._camera = raw(new THREE.PerspectiveCamera(45, width / height, 0.1, 5000));
      this._camera.position.set(350, 280, 350);
      this._camera.lookAt(0, 80, 0);

      this._renderer = raw(new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true }));
      this._renderer.setSize(width, height);
      this._renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
      this._renderer.shadowMap.enabled = true;
      this._renderer.shadowMap.type = THREE.PCFSoftShadowMap;
      container.appendChild(this._renderer.domElement);

      // 光照
      const ambient = new THREE.AmbientLight(0xffffff, 0.4);
      this._scene.add(ambient);

      const dirLight = new THREE.DirectionalLight(0xffffff, 0.8);
      dirLight.position.set(200, 400, 200);
      dirLight.castShadow = true;
      dirLight.shadow.mapSize.width = 2048;
      dirLight.shadow.mapSize.height = 2048;
      dirLight.shadow.camera.left = -300;
      dirLight.shadow.camera.right = 300;
      dirLight.shadow.camera.top = 300;
      dirLight.shadow.camera.bottom = -300;
      this._scene.add(dirLight);

      const fillLight = new THREE.DirectionalLight(0x4a9eff, 0.3);
      fillLight.position.set(-200, 150, -200);
      this._scene.add(fillLight);

      // 网格地面
      const grid = new THREE.GridHelper(600, 30, 0x2a3a5a, 0x1a2540);
      grid.position.y = -5;
      this._scene.add(grid);

      // 控制器
      if (THREE.OrbitControls) {
        this._controls = raw(new THREE.OrbitControls(this._camera, this._renderer.domElement));
        this._controls.enableDamping = true;
        this._controls.dampingFactor = 0.08;
        this._controls.target.set(0, 80, 0);
        this._controls.minDistance = 100;
        this._controls.maxDistance = 1000;
      }

      // 射线拾取
      this._raycaster = raw(new THREE.Raycaster());
      this._mouse = raw(new THREE.Vector2());
      this._renderer.domElement.addEventListener('click', (e) => this._onCanvasClick(e));

      // 窗口 resize
      window.addEventListener('resize', () => this._onResize());

      // 启动渲染循环
      this._animate();

      // 初始化力曲线 canvas
      setTimeout(() => {
        const chart = document.getElementById('s3d-force-chart');
        if (chart) this._forceChartCtx = raw(chart.getContext('2d'));
      }, 500);
    },

    async _loadThreeLibs() {
      if (window.THREE && window.THREE.OrbitControls) return;
      // 本地加载（离线可用，桌面端不依赖外部 CDN）
      await new Promise((resolve, reject) => {
        const s = document.createElement('script');
        s.src = '/static/vendor/three/r128/three.min.js';
        s.onload = resolve;
        s.onerror = reject;
        document.head.appendChild(s);
      });
      await new Promise((resolve, reject) => {
        const s = document.createElement('script');
        s.src = '/static/vendor/three/r128/OrbitControls.js';
        s.onload = resolve;
        s.onerror = reject;
        document.head.appendChild(s);
      });
    },

    _animate() {
      this._animationId = requestAnimationFrame(() => this._animate());
      if (this._controls) {
        if (this.autoRotate) this._controls.autoRotate = true;
        else this._controls.autoRotate = false;
        this._controls.update();
      }
      if (this._renderer && this._scene && this._camera) {
        this._renderer.render(this._scene, this._camera);
      }
    },

    _onResize() {
      const container = document.getElementById('s3d-container');
      if (!container || !this._camera || !this._renderer) return;
      const w = container.clientWidth;
      const h = container.clientHeight;
      this._camera.aspect = w / h;
      this._camera.updateProjectionMatrix();
      this._renderer.setSize(w, h);
    },

    _onCanvasClick(event) {
      if (!this._raycaster || !this._camera) return;
      const rect = this._renderer.domElement.getBoundingClientRect();
      this._mouse.x = ((event.clientX - rect.left) / rect.width) * 2 - 1;
      this._mouse.y = -((event.clientY - rect.top) / rect.height) * 2 + 1;
      this._raycaster.setFromCamera(this._mouse, this._camera);
      const meshes = Object.values(this._meshMap);
      const intersects = this._raycaster.intersectObjects(meshes, true);
      if (intersects.length > 0) {
        let obj = intersects[0].object;
        while (obj.parent && !obj.userData.componentId) obj = obj.parent;
        if (obj.userData.componentId) {
          this.selectComponentById(obj.userData.componentId);
        }
      }
    },

    // ==================================================================
    // 模型构建与渲染
    // ==================================================================
    async buildModel() {
      this.building = true;
      this.statusMessage = '正在构建 3D 模型...';
      try {
        const resp = await API.request('POST', '/api/stamping-3d/build', { body: this.config });
        if (resp.success && resp.data) {
          this.components = resp.data.components || [];
          this.modelStats = resp.data.stats || {};
          this._groupComponents();
          this._renderComponents();
          this.modelBuilt = true;
          this.simulationReady = false;
          this.simulationResult = null;
          this.analysisResult = null;
          this.statusMessage = `模型构建完成：${this.components.length} 个组件，${(this.modelStats.total_weight_g / 1000).toFixed(2)} kg`;
        } else {
          this.statusMessage = '模型构建失败: ' + (resp.error || '未知错误');
        }
      } catch (e) {
        console.error(e);
        this.statusMessage = '模型构建异常: ' + e.message;
      } finally {
        this.building = false;
      }
    },

    _groupComponents() {
      const groups = {};
      for (const c of this.components) {
        const g = c.group || 'other';
        if (!groups[g]) groups[g] = [];
        groups[g].push(c);
      }
      this.componentGroups = groups;
    },

    _renderComponents() {
      // 清除旧 mesh
      for (const id in this._meshMap) {
        this._scene.remove(this._meshMap[id]);
      }
      this._meshMap = raw({});
      this._originalY = raw({});

      for (const comp of this.components) {
        const mesh = this._createComponentMesh(comp);
        if (mesh) {
          mesh.userData.componentId = comp.id;
          mesh.userData.component = comp;
          this._scene.add(mesh);
          this._meshMap[comp.id] = mesh;
          this._originalY[comp.id] = mesh.position.y;
        }
      }

      // 调整相机目标到模型中心
      if (this.components.length > 0 && this._controls) {
        const bbox = this._computeSceneBBox();
        if (bbox) {
          this._controls.target.set(
            (bbox.min.x + bbox.max.x) / 2,
            (bbox.min.y + bbox.max.y) / 2,
            (bbox.min.z + bbox.max.z) / 2
          );
        }
      }
    },

    _createComponentMesh(comp) {
      const pos = comp.position || { x: 0, y: 0, z: 0 };
      const dims = comp.dimensions || {};
      const color = comp.color || 0x888888;
      const shape = comp.shape || 'box';

      const material = new THREE.MeshPhysicalMaterial({
        color: color,
        metalness: 0.4,
        roughness: 0.5,
        clearcoat: 0.2,
        clearcoatRoughness: 0.3,
      });

      let geometry;
      if (shape === 'box') {
        const w = dims.width || dims.length || 100;
        const h = dims.height || dims.thickness || 20;
        const d = dims.depth || 100;
        geometry = new THREE.BoxGeometry(w, h, d);
      } else if (shape === 'cylinder') {
        const r = (dims.diameter || 10) / 2;
        const h = dims.height || dims.length || 50;
        geometry = new THREE.CylinderGeometry(r, r, h, 24);
      } else if (shape === 'tube') {
        // 圆管用圆柱近似（CSG 挖洞需要额外库），用半透明材质暗示
        const r = (dims.diameter || 30) / 2;
        const h = dims.height || dims.length || 50;
        geometry = new THREE.CylinderGeometry(r, r, h, 24, 1, true);
        material.side = THREE.DoubleSide;
        material.transparent = true;
        material.opacity = 0.85;
      } else if (shape === 'torus') {
        const r = (dims.diameter || 30) / 2;
        const tube = (dims.wire_diameter || 3) / 2;
        geometry = new THREE.TorusGeometry(r, tube, 12, 32);
      } else {
        // custom 降级为圆柱
        const r = (dims.diameter || 25) / 2;
        const h = dims.height || 80;
        geometry = new THREE.CylinderGeometry(r, r, h, 16);
      }

      const mesh = new THREE.Mesh(geometry, material);
      mesh.position.set(pos.x, pos.y, pos.z);
      mesh.castShadow = true;
      mesh.receiveShadow = true;

      // 弹簧特殊处理：用螺旋线 TubeGeometry
      if (comp.comp_type === 'spring' || (comp.name && comp.name.includes('弹簧'))) {
        return this._createSpringMesh(comp, color);
      }

      // 螺钉：圆柱 + 头部
      if (comp.comp_type === 'bolt' || (comp.name && comp.name.includes('螺钉'))) {
        return this._createBoltMesh(comp, color);
      }

      return mesh;
    },

    _createSpringMesh(comp, color) {
      const pos = comp.position || { x: 0, y: 0, z: 0 };
      const dims = comp.dimensions || {};
      const radius = (dims.diameter || 20) / 2;
      const height = dims.height || dims.length || 40;
      const wireRadius = (dims.wire_diameter || 2.5) / 2;
      const turns = dims.turns || 6;

      const points = [];
      const segments = turns * 20;
      for (let i = 0; i <= segments; i++) {
        const t = i / segments;
        const angle = t * turns * Math.PI * 2;
        points.push(new THREE.Vector3(
          Math.cos(angle) * radius,
          -height / 2 + t * height,
          Math.sin(angle) * radius
        ));
      }
      const curve = new THREE.CatmullRomCurve3(points);
      const geometry = new THREE.TubeGeometry(curve, segments, wireRadius, 8, false);
      const material = new THREE.MeshPhysicalMaterial({
        color: color, metalness: 0.6, roughness: 0.4,
      });
      const mesh = new THREE.Mesh(geometry, material);
      mesh.position.set(pos.x, pos.y, pos.z);
      mesh.castShadow = true;
      return mesh;
    },

    _createBoltMesh(comp, color) {
      const pos = comp.position || { x: 0, y: 0, z: 0 };
      const dims = comp.dimensions || {};
      const r = (dims.diameter || 8) / 2;
      const h = dims.height || dims.length || 40;
      const headR = r * 1.6;
      const headH = r * 1.2;

      const group = new THREE.Group();
      const mat = new THREE.MeshPhysicalMaterial({ color: color, metalness: 0.7, roughness: 0.3 });

      const shaft = new THREE.Mesh(new THREE.CylinderGeometry(r, r, h, 12), mat);
      shaft.position.y = 0;
      shaft.castShadow = true;
      group.add(shaft);

      const head = new THREE.Mesh(new THREE.CylinderGeometry(headR, headR, headH, 6), mat);
      head.position.y = h / 2 + headH / 2;
      head.castShadow = true;
      group.add(head);

      group.position.set(pos.x, pos.y, pos.z);
      return group;
    },

    _computeSceneBBox() {
      const meshes = Object.values(this._meshMap);
      if (meshes.length === 0) return null;
      const box = new THREE.Box3();
      for (const m of meshes) box.expandByObject(m);
      return box;
    },

    // ==================================================================
    // 仿真
    // ==================================================================
    async runSimulation() {
      if (!this.modelBuilt) {
        this.statusMessage = '请先构建模型';
        return;
      }
      this.statusMessage = '正在运行冲压仿真...';
      try {
        const resp = await API.request('POST', '/api/stamping-3d/simulate', { body: this.config });
        if (resp.success && resp.data) {
          this.simulationResult = resp.data;
          this.simulationReady = true;
          this.simFrame = 0;
          this.statusMessage = `仿真完成：最大力 ${resp.data.summary.max_force_kN} kN，推荐压机 ${resp.data.summary.recommended_press_tons} 吨`;
          this.drawForceChart();
        }
      } catch (e) {
        console.error(e);
        this.statusMessage = '仿真异常: ' + e.message;
      }
    },

    toggleSimulation() {
      if (!this.simulationReady) return;
      this.simPlaying = !this.simPlaying;
      if (this.simPlaying) {
        this.simLastTime = performance.now();
        this._simLoop();
      } else if (this.simRAF) {
        cancelAnimationFrame(this.simRAF);
        this.simRAF = null;
      }
    },

    _simLoop() {
      if (!this.simPlaying) return;
      const now = performance.now();
      const dt = (now - this.simLastTime) / 1000;
      this.simLastTime = now;

      // 60 帧对应一个循环，按速度推进
      const cycleTime = this.simulationResult?.summary?.cycle_time_s || 0.3;
      const framesPerSec = 60 / cycleTime * this.simSpeed;
      this.simFrame = (this.simFrame + dt * framesPerSec) % 60;
      this.seekFrame();

      this.simRAF = requestAnimationFrame(() => this._simLoop());
    },

    seekFrame() {
      if (!this.simulationResult || !this.simulationResult.frames) return;
      const idx = Math.min(59, Math.max(0, Math.floor(this.simFrame)));
      const frame = this.simulationResult.frames[idx];
      if (!frame) return;

      // 更新 UI
      const phaseEl = document.getElementById('s3d-phase');
      const phaseText = document.getElementById('s3d-phase-text');
      const forceEl = document.getElementById('s3d-force');
      const forceVal = document.getElementById('s3d-force-val');
      if (phaseEl) phaseEl.style.display = 'block';
      if (forceEl) forceEl.style.display = 'block';
      if (phaseText) phaseText.textContent = '阶段: ' + this._phaseLabel(frame.phase);
      if (forceVal) forceVal.textContent = frame.punch_force.toFixed(1) + ' kN';

      // 驱动 3D：凸模和卸料板跟随
      for (const id in this._meshMap) {
        const mesh = this._meshMap[id];
        const comp = mesh.userData.component;
        if (!comp) continue;
        const origY = this._originalY[id];
        if (origY === undefined) continue;

        if (comp.comp_type === 'punch' || (comp.name && comp.name.includes('凸模'))) {
          mesh.position.y = origY + frame.punch_position;
        } else if (comp.name && (comp.name.includes('卸料板') || comp.name.includes('压料板'))) {
          mesh.position.y = origY + frame.stripper_position;
        }
      }

      // 更新力曲线指示器
      this._drawForceIndicator(idx);
    },

    resetSimulation() {
      this.simPlaying = false;
      if (this.simRAF) cancelAnimationFrame(this.simRAF);
      this.simFrame = 0;
      this.seekFrame();
      // 恢复原始位置
      for (const id in this._meshMap) {
        this._meshMap[id].position.y = this._originalY[id];
      }
      const phaseEl = document.getElementById('s3d-phase');
      const forceEl = document.getElementById('s3d-force');
      if (phaseEl) phaseEl.style.display = 'none';
      if (forceEl) forceEl.style.display = 'none';
    },

    updateSimSpeed() {
      // 速度已通过 x-model 绑定
    },

    _phaseLabel(phase) {
      const map = {
        open: '开模', approach: '接近', contact: '接触',
        cutting: '冲裁', stripping: '卸料', return: '回程',
      };
      return map[phase] || phase;
    },

    // ==================================================================
    // 力-位移曲线
    // ==================================================================
    drawForceChart() {
      if (!this._forceChartCtx) {
        const chart = document.getElementById('s3d-force-chart');
        if (chart) this._forceChartCtx = raw(chart.getContext('2d'));
      }
      const ctx = this._forceChartCtx;
      if (!ctx) return;
      const canvas = ctx.canvas;
      const w = canvas.width = canvas.clientWidth * 2;
      const h = canvas.height = canvas.clientHeight * 2;
      ctx.clearRect(0, 0, w, h);
      ctx.scale(1, 1);

      // 背景
      ctx.fillStyle = '#0d1424';
      ctx.fillRect(0, 0, w, h);

      // 网格
      ctx.strokeStyle = '#1a2540';
      ctx.lineWidth = 1;
      for (let i = 0; i <= 4; i++) {
        const y = (h - 20) * i / 4 + 10;
        ctx.beginPath();
        ctx.moveTo(30, y);
        ctx.lineTo(w - 10, y);
        ctx.stroke();
      }

      if (!this.simulationResult || !this.simulationResult.frames) {
        ctx.fillStyle = '#8ba4c7';
        ctx.font = '20px sans-serif';
        ctx.textAlign = 'center';
        ctx.fillText('运行仿真后显示力-位移曲线', w / 2, h / 2);
        return;
      }

      const frames = this.simulationResult.frames;
      const maxForce = Math.max(...frames.map(f => f.punch_force)) * 1.1 || 1;

      // 曲线
      ctx.beginPath();
      ctx.strokeStyle = '#ff6b6b';
      ctx.lineWidth = 2.5;
      frames.forEach((f, i) => {
        const x = 30 + (w - 40) * i / (frames.length - 1);
        const y = h - 15 - (h - 30) * f.punch_force / maxForce;
        if (i === 0) ctx.moveTo(x, y);
        else ctx.lineTo(x, y);
      });
      ctx.stroke();

      // 填充
      ctx.lineTo(w - 10, h - 15);
      ctx.lineTo(30, h - 15);
      ctx.closePath();
      ctx.fillStyle = 'rgba(255,107,107,0.1)';
      ctx.fill();

      // Y 轴标签
      ctx.fillStyle = '#8ba4c7';
      ctx.font = '18px sans-serif';
      ctx.textAlign = 'right';
      for (let i = 0; i <= 4; i++) {
        const val = maxForce * (1 - i / 4);
        const y = (h - 20) * i / 4 + 10;
        ctx.fillText(val.toFixed(0) + 'kN', 28, y + 6);
      }

      // X 轴标签
      ctx.textAlign = 'center';
      ctx.fillText('0%', 30, h - 2);
      ctx.fillText('50%', w / 2, h - 2);
      ctx.fillText('100%', w - 10, h - 2);
    },

    _drawForceIndicator(idx) {
      if (!this._forceChartCtx || !this.simulationResult) return;
      this.drawForceChart();
      const ctx = this._forceChartCtx;
      const w = ctx.canvas.width;
      const h = ctx.canvas.height;
      const frames = this.simulationResult.frames;
      const x = 30 + (w - 40) * idx / (frames.length - 1);
      const maxForce = Math.max(...frames.map(f => f.punch_force)) * 1.1 || 1;
      const y = h - 15 - (h - 30) * frames[idx].punch_force / maxForce;

      ctx.beginPath();
      ctx.arc(x, y, 6, 0, Math.PI * 2);
      ctx.fillStyle = '#ff6b6b';
      ctx.fill();
      ctx.strokeStyle = '#fff';
      ctx.lineWidth = 2;
      ctx.stroke();

      // 垂直指示线
      ctx.beginPath();
      ctx.strokeStyle = 'rgba(255,107,107,0.4)';
      ctx.lineWidth = 1;
      ctx.setLineDash([4, 4]);
      ctx.moveTo(x, 10);
      ctx.lineTo(x, h - 15);
      ctx.stroke();
      ctx.setLineDash([]);
    },

    // ==================================================================
    // 几何分析
    // ==================================================================
    async runAnalysis() {
      if (!this.modelBuilt) return;
      this.analyzing = true;
      this.statusMessage = '正在进行几何分析...';
      try {
        const resp = await API.request('POST', '/api/stamping-3d/analyze', {
          body: { components: this.components },
        });
        if (resp.success && resp.data) {
          this.analysisResult = resp.data;
          this.statusMessage = '分析完成: ' + resp.data.summary;
        }
      } catch (e) {
        console.error(e);
        this.statusMessage = '分析异常: ' + e.message;
      } finally {
        this.analyzing = false;
      }
    },

    // ==================================================================
    // 一键全流程
    // ==================================================================
    async runFullPipeline() {
      this.pipelineRunning = true;
      this.statusMessage = '全流程执行中：建模 → 仿真 → 分析...';
      try {
        const resp = await API.request('POST', '/api/stamping-3d/full', { body: this.config });
        if (resp.success && resp.data) {
          // 建模
          if (resp.data.model) {
            this.components = resp.data.model.components || [];
            this.modelStats = resp.data.model.stats || {};
            this._groupComponents();
            this._renderComponents();
            this.modelBuilt = true;
          }
          // 仿真
          if (resp.data.simulation) {
            this.simulationResult = resp.data.simulation;
            this.simulationReady = true;
            this.drawForceChart();
          }
          // 分析
          if (resp.data.analysis) {
            this.analysisResult = resp.data.analysis;
          }
          const s = resp.data.summary || {};
          this.statusMessage = `全流程完成：${s.components}组件 / ${(s.weight_g / 1000).toFixed(2)}kg / ${s.max_force_kN}kN / 推荐${s.press_tons}吨压机`;
        }
      } catch (e) {
        console.error(e);
        this.statusMessage = '全流程异常: ' + e.message;
      } finally {
        this.pipelineRunning = false;
      }
    },

    // ==================================================================
    // 导出
    // ==================================================================
    async exportModel() {
      if (!this.modelBuilt) return;
      this.exporting = true;
      this.exportResult = null;
      try {
        const resp = await API.request('POST', '/api/stamping-3d/export', {
          body: {
            assembly: { components: this.components, stats: this.modelStats },
            format: this.exportFormat,
            filename: this.exportFilename || 'stamping_die',
          },
        });
        if (resp.success && resp.data) {
          this.exportResult = resp.data;
          this.statusMessage = '导出成功: ' + resp.data.path;
        } else {
          this.statusMessage = '导出失败: ' + (resp.error || '未知错误');
        }
      } catch (e) {
        console.error(e);
        this.statusMessage = '导出异常: ' + e.message;
      } finally {
        this.exporting = false;
      }
    },

    get exportFormatDesc() {
      const fmt = this.exportFormats.find(f => f.key === this.exportFormat);
      return fmt ? fmt.desc : '';
    },

    exportScreenshot() {
      if (!this._renderer) return;
      this._renderer.render(this._scene, this._camera);
      const dataURL = this._renderer.domElement.toDataURL('image/png');
      const a = document.createElement('a');
      a.href = dataURL;
      a.download = `stamping_3d_${Date.now()}.png`;
      a.click();
      this.statusMessage = '截图已导出';
    },

    // ==================================================================
    // 组件交互
    // ==================================================================
    selectComponent(comp) {
      this.selectedId = comp.id;
      this.selectedComponent = comp;
      // 高亮
      for (const id in this._meshMap) {
        const mesh = this._meshMap[id];
        if (mesh.material) {
          mesh.material.emissive = new THREE.Color(id === comp.id ? 0x4a9eff : 0x000000);
          mesh.material.emissiveIntensity = id === comp.id ? 0.3 : 0;
        }
      }
    },

    selectComponentById(id) {
      const comp = this.components.find(c => c.id === id);
      if (comp) this.selectComponent(comp);
    },

    isolateComponent(comp) {
      if (this.isolatedId === comp.id) {
        // 取消隔离
        this.isolatedId = null;
        for (const id in this._meshMap) this._meshMap[id].visible = true;
      } else {
        this.isolatedId = comp.id;
        for (const id in this._meshMap) {
          this._meshMap[id].visible = (id === comp.id);
        }
      }
    },

    toggleComponentVisibility(comp) {
      const mesh = this._meshMap[comp.id];
      if (mesh) mesh.visible = !mesh.visible;
    },

    groupLabel(g) {
      const map = { upper: '上模部分', lower: '下模部分', guide: '导向部分', elastic: '弹性元件', fastener: '紧固件', other: '其他' };
      return map[g] || g;
    },

    dimLabel(key) {
      const map = {
        width: '宽度', length: '长度', height: '高度', thickness: '厚度',
        depth: '深度', diameter: '直径', inner_diameter: '内径',
        outer_diameter: '外径', wire_diameter: '线径', turns: '圈数',
      };
      return map[key] || key;
    },

    // ==================================================================
    // 视图控制
    // ==================================================================
    resetCamera() {
      if (this._camera && this._controls) {
        this._camera.position.set(350, 280, 350);
        this._controls.target.set(0, 80, 0);
        this._controls.update();
      }
    },

    toggleAutoRotate() {
      this.autoRotate = !this.autoRotate;
    },

    switchDieType(key) {
      this.config.die_type = key;
    },

    // 清理
    destroy() {
      if (this._animationId) cancelAnimationFrame(this._animationId);
      if (this.simRAF) cancelAnimationFrame(this.simRAF);
      if (this._renderer) {
        this._renderer.dispose();
        this._renderer.domElement.remove();
      }
    },
  };
}
