/* ============================================================
   mold_3d_visualization.js —— 3D 模具冲压可视化引擎
   基于 Three.js 的冲压模具三维交互展示
   ============================================================ */

/** 模具组件颜色映射 */
const COMPONENT_COLORS = {
  '上模座':      0x3a7bd5,
  '上垫板':      0x5a9cf5,
  '凸模固定板':  0x4a8ce5,
  '卸料板':      0x6aacff,
  '凸模':        0xff6b6b,
  '凹模':        0x845ef7,
  '凹模垫板':    0x7a6af7,
  '下模座':      0x2a6bc5,
  '导柱':        0x95a5a6,
  '导套':        0xbdc3c7,
  '矩形弹簧':    0xf39c12,
  '圆柱销':      0x95a5a6,
  '内六角螺钉':  0x7f8c8d,
};

/** 材料数据库（与后端 engine.py 一致） */
const MATERIALS = {
  'C5191':  { name: '磷青铜 C5191',  density: 8.80, shear: 380, modulus: 110, color: 0xd4a574 },
  'C5210':  { name: '磷青铜 C5210',  density: 8.80, shear: 400, modulus: 110, color: 0xc49a6c },
  'C17200': { name: '铍铜 C17200',   density: 8.25, shear: 550, modulus: 128, color: 0xb8926a },
  'C2680':  { name: '黄铜 C2680',    density: 8.50, shear: 320, modulus: 105, color: 0xe8c84a },
  'SUS301': { name: '不锈钢 SUS301', density: 7.93, shear: 530, modulus: 193, color: 0x8cb4d0 },
  'Q235':   { name: '碳钢 Q235',     density: 7.85, shear: 380, modulus: 210, color: 0x7a8a9a },
  'SPCC':   { name: '冷轧板 SPCC',   density: 7.85, shear: 320, modulus: 210, color: 0x8a9aaa },
};

/* ============================================================
   Three.js 场景管理器
   ============================================================ */
class ThreeScene {
  constructor(containerId) {
    this.container = document.getElementById(containerId);
    if (!this.container) return;
    this.scene = null;
    this.camera = null;
    this.renderer = null;
    this.controls = null;
    this.raycaster = null;
    this.mouse = null;
    this.clock = null;
    this.animationId = null;
    this.autoRotate = false;
    this.displayMode = 'solid';
    this.showLabels = false;
    this.showAnimation = false;
    this.components = {};     // name -> THREE.Mesh
    this.componentData = {};  // name -> die component data
    this.labelSprites = {};   // name -> THREE.Sprite
    this.labelObjects = [];   // label group
    this.explodeOffsets = {}; // name -> {x, y, z}
    this.animProgress = 0;
    this.selectedName = null;
    this._resizeHandler = null;
    this._ready = false;
    this._onSelect = null;    // callback(name)
    this._threejsReady = false;

    this._init();
  }

  async _init() {
    try {
      // 加载 Three.js 核心库（本地资源，离线可用）
      if (typeof THREE === 'undefined') {
        await this._loadScript('/static/vendor/three/r128/three.min.js');
      }
      // 加载 OrbitControls
      if (typeof THREE.OrbitControls === 'undefined') {
        await this._loadScript('/static/vendor/three/r128/OrbitControls.js');
      }
      this._threejsReady = true;
      this._initScene();
      this._initLighting();
      this._initGrid();
      this._initRaycaster();
      this._startLoop();
      this._ready = true;
      // 隐藏加载提示
      const loading = document.getElementById('three-loading');
      if (loading) loading.style.display = 'none';
    } catch (e) {
      console.error('[3D] Three.js 初始化失败:', e);
      const loading = document.getElementById('three-loading');
      if (loading) loading.innerHTML = '<span style="color:#ff4d4f;">3D 引擎加载失败，请检查本地资源文件是否完整</span>';
    }
  }

  _loadScript(url) {
    return new Promise((resolve, reject) => {
      const script = document.createElement('script');
      script.src = url;
      script.async = true;
      script.onload = resolve;
      script.onerror = reject;
      document.head.appendChild(script);
    });
  }

  _initScene() {
    const w = this.container.clientWidth || 800;
    const h = this.container.clientHeight || 600;

    this.scene = new THREE.Scene();
    this.scene.background = new THREE.Color(0x0a0e17);

    this.camera = new THREE.PerspectiveCamera(40, w / h, 0.1, 1000);
    this.camera.position.set(250, 200, 350);
    this.camera.lookAt(0, 0, 0);

    this.renderer = new THREE.WebGLRenderer({ antialias: true, alpha: false });
    this.renderer.setSize(w, h);
    this.renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    this.renderer.shadowMap.enabled = true;
    this.renderer.shadowMap.type = THREE.PCFSoftShadowMap;
    this.renderer.toneMapping = THREE.ACESFilmicToneMapping;
    this.renderer.toneMappingExposure = 1.2;
    this.container.appendChild(this.renderer.domElement);

    this.controls = new THREE.OrbitControls(this.camera, this.renderer.domElement);
    this.controls.enableDamping = true;
    this.controls.dampingFactor = 0.08;
    this.controls.minDistance = 100;
    this.controls.maxDistance = 800;
    this.controls.target.set(0, 40, 0);

    this.clock = new THREE.Clock();

    // 响应式
    this._resizeHandler = () => this._onResize();
    window.addEventListener('resize', this._resizeHandler);
  }

  _onResize() {
    const w = this.container.clientWidth || 800;
    const h = this.container.clientHeight || 600;
    this.camera.aspect = w / h;
    this.camera.updateProjectionMatrix();
    this.renderer.setSize(w, h);
  }

  _initLighting() {
    // 环境光
    const ambient = new THREE.AmbientLight(0x404060, 0.4);
    this.scene.add(ambient);

    // 主方向光
    const dirLight = new THREE.DirectionalLight(0xffffff, 0.8);
    dirLight.position.set(200, 300, 200);
    dirLight.castShadow = true;
    dirLight.shadow.mapSize.width = 2048;
    dirLight.shadow.mapSize.height = 2048;
    this.scene.add(dirLight);

    // 补光
    const fillLight = new THREE.DirectionalLight(0x4488ff, 0.3);
    fillLight.position.set(-150, 100, -100);
    this.scene.add(fillLight);

    // 背光
    const backLight = new THREE.DirectionalLight(0x8888ff, 0.2);
    backLight.position.set(0, 50, -200);
    this.scene.add(backLight);

    // 半球光
    const hemiLight = new THREE.HemisphereLight(0x4488ff, 0x002244, 0.4);
    this.scene.add(hemiLight);
  }

  _initGrid() {
    // 网格地面
    const gridHelper = new THREE.GridHelper(500, 20, 0x1a3a6a, 0x0d1f3d);
    gridHelper.position.y = -2;
    this.scene.add(gridHelper);

    // 辅助轴线
    const axesHelper = new THREE.AxesHelper(80);
    axesHelper.position.y = -1;
    this.scene.add(axesHelper);
  }

  _initRaycaster() {
    this.raycaster = new THREE.Raycaster();
    this.mouse = new THREE.Vector2();

    this.renderer.domElement.addEventListener('click', (e) => {
      const rect = this.renderer.domElement.getBoundingClientRect();
      this.mouse.x = ((e.clientX - rect.left) / rect.width) * 2 - 1;
      this.mouse.y = -((e.clientY - rect.top) / rect.height) * 2 + 1;
      this._onClick();
    });

    this.renderer.domElement.addEventListener('mousemove', (e) => {
      const rect = this.renderer.domElement.getBoundingClientRect();
      this.mouse.x = ((e.clientX - rect.left) / rect.width) * 2 - 1;
      this.mouse.y = -((e.clientY - rect.top) / rect.height) * 2 + 1;
    });
  }

  _onClick() {
    this.raycaster.setFromCamera(this.mouse, this.camera);
    const meshes = Object.values(this.components);
    const intersects = this.raycaster.intersectObjects(meshes);

    if (intersects.length > 0) {
      const hit = intersects[0].object;
      // 找到对应的组件名称
      for (const [name, mesh] of Object.entries(this.components)) {
        if (mesh === hit || mesh.children.includes(hit)) {
          this._selectComponent(name);
          return;
        }
      }
    }
    this._deselectAll();
  }

  _selectComponent(name) {
    this.selectedName = name;
    // 高亮
    for (const [n, mesh] of Object.entries(this.components)) {
      if (n === name) {
        mesh.material.emissive.setHex(0x4488ff);
        mesh.material.emissiveIntensity = 0.3;
      } else {
        mesh.material.emissive.setHex(0x000000);
        mesh.material.emissiveIntensity = 0;
      }
    }
    if (this._onSelect) this._onSelect(name);
  }

  _deselectAll() {
    this.selectedName = null;
    for (const mesh of Object.values(this.components)) {
      mesh.material.emissive.setHex(0x000000);
      mesh.material.emissiveIntensity = 0;
    }
    if (this._onSelect) this._onSelect(null);
  }

  onSelect(callback) {
    this._onSelect = callback;
  }

  _startLoop() {
    const animate = () => {
      this.animationId = requestAnimationFrame(animate);

      const delta = this.clock.getDelta();

      if (this.autoRotate) {
        this.controls.autoRotate = true;
        this.controls.autoRotateSpeed = 1.5;
      } else {
        this.controls.autoRotate = false;
      }

      // 冲压动画
      if (this.showAnimation) {
        this.animProgress += delta * 0.5;
        if (this.animProgress > 1) this.animProgress = 0;
        this._updateStampAnimation(this.animProgress);
      }

      this.controls.update();
      this.renderer.render(this.scene, this.camera);
    };
    animate();
  }

  _updateStampAnimation(progress) {
    // 凸模上下运动 (ease-in-out)
    const t = progress < 0.5 ? 2 * progress * progress : 1 - Math.pow(-2 * progress + 2, 2) / 2;
    const stroke = 60; // 最大行程
    const offset = -t * stroke;

    const punch = this.components['凸模'];
    if (punch) {
      punch.position.y = this._getBasePosition('凸模') + offset;
    }

    // 卸料板跟随
    const stripper = this.components['卸料板'];
    if (stripper) {
      const follow = Math.max(0, 1 - progress * 3);
      stripper.position.y = this._getBasePosition('卸料板') - follow * 20;
    }

    // 弹簧压缩
    for (const [name, mesh] of Object.entries(this.components)) {
      if (name.includes('弹簧')) {
        const baseY = this._getBasePosition(name);
        const comp = progress * 30;
        mesh.position.y = baseY - comp;
        mesh.scale.y = 1 - comp / 100;
      }
    }
  }

  _getBasePosition(name) {
    const pos = this.componentData[name]?.baseY || 0;
    return pos;
  }

  /**
   * 构建模具 3D 模型
   * @param {Array} components - DieComponent 数组
   */
  buildModel(components) {
    // 清理旧模型
    this._clearModel();
    this.components = {};
    this.componentData = {};
    this.labelSprites = {};
    this.labelObjects = [];
    this.explodeOffsets = {};
    this.selectedName = null;

    if (!components || components.length === 0) return;

    // 计算总高度
    let currentY = 0;
    const group = new THREE.Group();

    // 从下往上堆叠
    for (const comp of components) {
      const dims = comp.dimensions || {};
      const color = COMPONENT_COLORS[comp.name] || 0x888888;
      let mesh = null;
      let height = 0;

      if (dims.thickness) {
        // 板类组件
        const l = dims.length || 200;
        const w = dims.width || 160;
        const h = dims.thickness || 20;
        height = h;
        mesh = this._createBox(l, h, w, color, comp.name);
        mesh.position.y = currentY + h / 2;
      } else if (dims.diameter) {
        // 圆柱类组件
        const d = dims.diameter || 10;
        const len = dims.length || 60;
        height = len;
        mesh = this._createCylinder(d, len, color, comp.name);
        mesh.position.y = currentY + len / 2;
      } else if (dims.outer_diameter) {
        // 管类组件
        const od = dims.outer_diameter || 38;
        const id = dims.inner_diameter || 25;
        const len = dims.length || 80;
        height = len;
        mesh = this._createTube(od, id, len, color, comp.name);
        mesh.position.y = currentY + len / 2;
      } else if (dims.free_len) {
        // 弹簧
        const d = dims.outer_dia || 25;
        const len = dims.free_len || 100;
        height = len;
        mesh = this._createSpring(d, len, color, comp.name);
        mesh.position.y = currentY + len / 2;
      } else if (dims.size) {
        // 螺钉/紧固件
        height = 10;
        mesh = this._createBolt(color, comp.name);
        mesh.position.y = currentY + 5;
      }

      if (mesh) {
        mesh.castShadow = true;
        mesh.receiveShadow = true;
        mesh.userData.componentName = comp.name;
        this.components[comp.name] = mesh;
        this.componentData[comp.name] = { ...comp, baseY: currentY + height / 2 };
        this.explodeOffsets[comp.name] = { x: 0, y: 0, z: 0 };
        group.add(mesh);
        currentY += height + 2; // 2mm 间隙
      }
    }

    // 居中
    const totalHeight = currentY;
    group.position.y = -totalHeight / 2;

    // 调整所有组件位置
    for (const [name, mesh] of Object.entries(this.components)) {
      const baseY = this.componentData[name]?.baseY || 0;
      this.componentData[name].baseY = baseY - totalHeight / 2;
      mesh.position.y = baseY - totalHeight / 2;
    }

    this.scene.add(group);

    // 调整相机
    const box = new THREE.Box3().setFromObject(group);
    const size = box.getSize(new THREE.Vector3());
    const maxDim = Math.max(size.x, size.y, size.z);
    const dist = maxDim * 1.8;
    this.camera.position.set(dist * 0.6, dist * 0.5, dist);
    this.controls.target.set(0, 0, 0);
    this.controls.update();

    // 创建标签
    if (this.showLabels) {
      this._createLabels();
    }

    return { totalHeight, componentCount: Object.keys(this.components).length };
  }

  _createBox(w, h, d, color, name) {
    const geo = new THREE.BoxGeometry(w, h, d);
    const mat = new THREE.MeshPhysicalMaterial({
      color: color,
      metalness: 0.3,
      roughness: 0.6,
      clearcoat: 0.1,
    });
    const mesh = new THREE.Mesh(geo, mat);
    return mesh;
  }

  _createCylinder(diameter, height, color, name) {
    const geo = new THREE.CylinderGeometry(diameter / 2, diameter / 2, height, 32);
    const mat = new THREE.MeshPhysicalMaterial({
      color: color,
      metalness: 0.5,
      roughness: 0.4,
    });
    const mesh = new THREE.Mesh(geo, mat);
    return mesh;
  }

  _createTube(od, id, height, color, name) {
    const geo = new THREE.CylinderGeometry(od / 2, od / 2, height, 32);
    const holeGeo = new THREE.CylinderGeometry(id / 2, id / 2, height + 1, 32);
    const mat = new THREE.MeshPhysicalMaterial({
      color: color,
      metalness: 0.4,
      roughness: 0.5,
    });
    const mesh = new THREE.Mesh(geo, mat);
    // 使用 CSG 或简单叠加：用内孔颜色表示
    return mesh;
  }

  _createSpring(outerDia, freeLen, color, name) {
    // 用螺旋管近似弹簧
    const group = new THREE.Group();
    const turns = 8;
    const radius = outerDia / 2;
    const wireDia = 3;
    const points = [];
    for (let i = 0; i <= turns * 40; i++) {
      const t = i / 40;
      const angle = t * Math.PI * 2;
      const x = radius * Math.cos(angle);
      const z = radius * Math.sin(angle);
      const y = (t / turns) * freeLen;
      points.push(new THREE.Vector3(x, y, z));
    }
    const curve = new THREE.CatmullRomCurve3(points);
    const tubeGeo = new THREE.TubeGeometry(curve, 160, wireDia / 2, 8, false);
    const mat = new THREE.MeshPhysicalMaterial({
      color: color,
      metalness: 0.7,
      roughness: 0.3,
    });
    const mesh = new THREE.Mesh(tubeGeo, mat);
    mesh.position.y = -freeLen / 2;
    group.add(mesh);
    return group;
  }

  _createBolt(color, name) {
    const group = new THREE.Group();
    // 头部
    const headGeo = new THREE.CylinderGeometry(8, 8, 4, 6);
    const mat = new THREE.MeshPhysicalMaterial({ color, metalness: 0.6, roughness: 0.3 });
    const head = new THREE.Mesh(headGeo, mat);
    head.position.y = 2;
    group.add(head);
    // 杆部
    const shaftGeo = new THREE.CylinderGeometry(4, 4, 16, 12);
    const shaft = new THREE.Mesh(shaftGeo, mat);
    shaft.position.y = -6;
    group.add(shaft);
    return group;
  }

  _createLabels() {
    this._clearLabels();
    const canvas = document.createElement('canvas');
    canvas.width = 256;
    canvas.height = 64;

    for (const [name, mesh] of Object.entries(this.components)) {
      const ctx = canvas.getContext('2d');
      ctx.clearRect(0, 0, 256, 64);

      // 背景
      ctx.fillStyle = 'rgba(0, 0, 0, 0.7)';
      ctx.roundRect(4, 4, 248, 56, 8);
      ctx.fill();

      // 边框
      ctx.strokeStyle = 'rgba(74, 158, 255, 0.5)';
      ctx.lineWidth = 1;
      ctx.roundRect(4, 4, 248, 56, 8);
      ctx.stroke();

      // 文字
      ctx.fillStyle = '#ffffff';
      ctx.font = 'bold 20px Microsoft YaHei, sans-serif';
      ctx.textAlign = 'center';
      ctx.textBaseline = 'middle';
      ctx.fillText(name, 128, 32);

      const texture = new THREE.CanvasTexture(canvas);
      const spriteMat = new THREE.SpriteMaterial({
        map: texture,
        transparent: true,
        depthTest: false,
      });
      const sprite = new THREE.Sprite(spriteMat);
      sprite.scale.set(80, 20, 1);

      // 获取组件位置
      const box = new THREE.Box3().setFromObject(mesh);
      const center = new THREE.Vector3();
      box.getCenter(center);
      sprite.position.copy(center);
      sprite.position.y += box.max.y - center.y + 15;

      this.labelSprites[name] = sprite;
      this.labelObjects.push(sprite);
      this.scene.add(sprite);
    }
  }

  _clearLabels() {
    for (const sprite of this.labelObjects) {
      this.scene.remove(sprite);
    }
    this.labelObjects = [];
    this.labelSprites = {};
  }

  _clearModel() {
    // 清理所有网格和组
    const toRemove = [];
    this.scene.traverse((child) => {
      if (child.isMesh || child.isGroup) {
        if (child !== this.scene) {
          toRemove.push(child);
        }
      }
    });
    for (const child of toRemove) {
      this.scene.remove(child);
      if (child.geometry) child.geometry.dispose();
      if (child.material) {
        if (Array.isArray(child.material)) {
          child.material.forEach(m => m.dispose());
        } else {
          child.material.dispose();
        }
      }
    }
  }

  setDisplayMode(mode) {
    this.displayMode = mode;
    for (const mesh of Object.values(this.components)) {
      mesh.traverse((child) => {
        if (child.isMesh) {
          if (mode === 'wireframe') {
            child.material.wireframe = true;
            child.material.transparent = false;
            child.material.opacity = 1;
          } else if (mode === 'transparent') {
            child.material.wireframe = false;
            child.material.transparent = true;
            child.material.opacity = 0.6;
          } else {
            child.material.wireframe = false;
            child.material.transparent = false;
            child.material.opacity = 1;
          }
        }
      });
    }
  }

  setExploded(exploded) {
    if (exploded) {
      // 爆炸视图：每个组件沿 Y 轴分散
      let offset = 0;
      for (const [name, mesh] of Object.entries(this.components)) {
        const baseY = this.componentData[name]?.baseY || 0;
        mesh.position.y = baseY + offset;
        offset += 20;
      }
    } else {
      // 恢复
      for (const [name, mesh] of Object.entries(this.components)) {
        const baseY = this.componentData[name]?.baseY || 0;
        mesh.position.y = baseY;
      }
    }
  }

  toggleLabels(show) {
    this.showLabels = show;
    if (show) {
      this._createLabels();
    } else {
      this._clearLabels();
    }
  }

  toggleAnimation(show) {
    this.showAnimation = show;
    if (!show) {
      // 重置位置
      for (const [name, mesh] of Object.entries(this.components)) {
        const baseY = this.componentData[name]?.baseY || 0;
        mesh.position.y = baseY;
        mesh.scale.y = 1;
      }
    }
  }

  toggleAutoRotate(enabled) {
    this.autoRotate = enabled;
  }

  resetCamera() {
    this.camera.position.set(250, 200, 350);
    this.controls.target.set(0, 0, 0);
    this.controls.update();
  }

  getTriangleCount() {
    let count = 0;
    this.scene.traverse((child) => {
      if (child.isMesh && child.geometry) {
        const geo = child.geometry;
        if (geo.index) {
          count += geo.index.count / 3;
        } else if (geo.attributes.position) {
          count += geo.attributes.position.count / 3;
        }
      }
    });
    return Math.round(count);
  }

  destroy() {
    if (this.animationId) {
      cancelAnimationFrame(this.animationId);
    }
    if (this._resizeHandler) {
      window.removeEventListener('resize', this._resizeHandler);
    }
    this._clearModel();
    if (this.renderer) {
      this.renderer.dispose();
      if (this.renderer.domElement.parentNode) {
        this.renderer.domElement.parentNode.removeChild(this.renderer.domElement);
      }
    }
  }
}

/* ============================================================
   Alpine.js 页面组件工厂
   ============================================================ */
function mold3dVisPage() {
  // 标记对象跳过 Alpine/Vue 响应式代理，避免 THREE 对象被 Proxy 包裹后渲染报错
  const raw = (obj) => {
    if (obj && typeof obj === 'object') {
      try { Object.defineProperty(obj, '__v_skip', { value: true, configurable: true }); } catch (e) { /* ignore */ }
    }
    return obj;
  };
  return {
    // 状态
    threeScene: null,
    activeScene: 'standard',
    params: {
      thickness: 0.5,
      material: 'C5191',
      volume: 'medium',
      punchDiameter: 10,
    },
    materials: MATERIALS,
    displayMode: 'solid',
    showLabels: false,
    showAnimation: false,
    autoRotate: false,
    selectedComponent: null,
    componentCount: 0,
    triangleCount: 0,
    building: false,
    scenes: [
      { key: 'standard',    label: '标准冲裁模',  icon: 'box',          desc: '经典冲裁模具结构' },
      { key: 'progressive', label: '级进模',       icon: 'layers',       desc: '多工位级进模设计' },
      { key: 'bending',     label: '弯曲模',       icon: 'git-branch',   desc: 'V形/U形弯曲模具' },
      { key: 'drawing',     label: '拉深模',       icon: 'cylinder',     desc: '拉深成型模具' },
    ],

    async init() {
      // 初始化 Three.js 场景
      this.threeScene = raw(new ThreeScene('three-container'));

      // 等待 Three.js 就绪
      await this._waitForThree();

      // 注册选择回调
      this.threeScene.onSelect((name) => {
        if (name && this.threeScene.componentData[name]) {
          this.selectedComponent = this.threeScene.componentData[name];
        } else {
          this.selectedComponent = null;
        }
      });

      // 加载初始模型
      this.rebuildModel();
    },

    async _waitForThree() {
      for (let i = 0; i < 100; i++) {
        if (this.threeScene && this.threeScene._ready) return;
        await new Promise(r => setTimeout(r, 100));
      }
    },

    async rebuildModel() {
      if (!this.threeScene || !this.threeScene._ready) return;
      this.building = true;

      try {
        // 从后端 API 获取模具设计数据
        let components = null;
        try {
          const resp = await API.request('POST', '/api/cad/die-set', {
            body: {
              thickness: this.params.thickness,
              material: this.params.material,
              volume: this.params.volume,
              punch_diameter: this.params.punchDiameter,
            }
          });
          if (resp && resp.components) {
            components = resp.components;
          }
        } catch (e) {
          console.warn('[3D] 后端 API 不可用，使用本地生成:', e.message);
        }

        // 本地生成备选
        if (!components) {
          components = this._generateComponents();
        }

        const result = this.threeScene.buildModel(components);
        if (result) {
          this.componentCount = result.componentCount;
        }
        this.triangleCount = this.threeScene.getTriangleCount();
      } catch (e) {
        console.error('[3D] 构建模型失败:', e);
      } finally {
        this.building = false;
      }
    },

    _generateComponents() {
      const t = this.params.thickness;
      const v = this.params.volume;
      const pd = this.params.punchDiameter;
      const isHigh = v === 'high';
      const dieMat = isHigh ? 'SKD11' : 'Cr12MoV';
      const punchMat = isHigh ? 'SKH51' : 'Cr12MoV';

      const plateThick = Math.max(20, 25 + t * 3);
      const dieThick = Math.max(25, 30 + t * 4);
      const punchPlateThick = Math.max(18, plateThick * 0.8);
      const stripperThick = Math.max(15, t * 8);
      const baseThick = Math.max(30, dieThick * 0.8);

      return [
        { name: '上模座',     component_type: '模座',     dimensions: { length: 250, width: 200, thickness: baseThick },       material: 'HT250',  quantity: 1, hardness: '' },
        { name: '上垫板',     component_type: '垫板',     dimensions: { length: 200, width: 160, thickness: 10 },               material: '45钢',   quantity: 1, hardness: 'HRC40-45' },
        { name: '凸模固定板', component_type: '固定板',   dimensions: { length: 200, width: 160, thickness: punchPlateThick },   material: '45钢',   quantity: 1, hardness: 'HRC38-42' },
        { name: '卸料板',     component_type: '卸料板',   dimensions: { length: 200, width: 160, thickness: stripperThick },     material: '45钢',   quantity: 1, hardness: 'HRC40-45' },
        { name: '凸模',       component_type: '凸模',     dimensions: { diameter: pd, length: 60 },                              material: punchMat, quantity: 1, hardness: 'HRC58-62', notes: `适用于${MATERIALS[this.params.material]?.name || this.params.material}, 厚度${t}mm` },
        { name: '凹模',       component_type: '凹模',     dimensions: { length: 200, width: 160, thickness: dieThick },          material: dieMat,   quantity: 1, hardness: 'HRC58-62' },
        { name: '凹模垫板',   component_type: '垫板',     dimensions: { length: 200, width: 160, thickness: 10 },               material: '45钢',   quantity: 1, hardness: 'HRC40-45' },
        { name: '下模座',     component_type: '模座',     dimensions: { length: 250, width: 200, thickness: baseThick + 10 },   material: 'HT250',  quantity: 1, hardness: '' },
        { name: '导柱',       component_type: '导向件',   dimensions: { diameter: 25, length: 150 },                             material: 'GCr15',  quantity: 2, hardness: 'HRC58-62' },
        { name: '导套',       component_type: '导向件',   dimensions: { outer_diameter: 38, inner_diameter: 25, length: 80 },   material: 'GCr15',  quantity: 2, hardness: 'HRC58-62' },
        { name: '矩形弹簧',   component_type: '弹性元件', dimensions: { wire_dia: 3.0, outer_dia: 25, free_len: 100 },          material: '60Si2Mn', quantity: 4 },
        { name: '圆柱销',     component_type: '定位件',   dimensions: { diameter: 8, length: 40 },                               material: '45钢',   quantity: 4, hardness: 'HRC50-55' },
        { name: '内六角螺钉', component_type: '紧固件',   dimensions: { size: 'M8', length: 40 },                                material: '12.9级', quantity: 8 },
      ];
    },

    switchScene(sc) {
      this.activeScene = sc.key;
      this.rebuildModel();
    },

    setDisplayMode() {
      if (!this.threeScene || !this.threeScene._ready) return;
      if (this.displayMode === 'exploded') {
        this.threeScene.setExploded(true);
      } else {
        this.threeScene.setExploded(false);
        this.threeScene.setDisplayMode(this.displayMode);
      }
    },

    toggleLabels() {
      if (!this.threeScene || !this.threeScene._ready) return;
      this.threeScene.toggleLabels(this.showLabels);
    },

    toggleAnimation() {
      if (!this.threeScene || !this.threeScene._ready) return;
      this.showAnimation = !this.showAnimation;
      this.threeScene.toggleAnimation(this.showAnimation);
    },

    toggleAutoRotate() {
      if (!this.threeScene || !this.threeScene._ready) return;
      this.autoRotate = !this.autoRotate;
      this.threeScene.toggleAutoRotate(this.autoRotate);
    },

    resetCamera() {
      if (!this.threeScene || !this.threeScene._ready) return;
      this.threeScene.resetCamera();
    },

    exportScreenshot() {
      if (!this.threeScene || !this.threeScene._ready) return;
      const canvas = this.threeScene.renderer.domElement;
      const link = document.createElement('a');
      link.download = `模具3D视图_${new Date().toISOString().slice(0, 19).replace(/[:-]/g, '')}.png`;
      link.href = canvas.toDataURL('image/png');
      link.click();
      if (window.Toast) Toast.success('截图已导出');
    },

    dimLabel(key) {
      const map = {
        'length': '长度',
        'width': '宽度',
        'thickness': '厚度',
        'diameter': '直径',
        'outer_diameter': '外径',
        'inner_diameter': '内径',
        'free_len': '自由长度',
        'wire_dia': '线径',
        'outer_dia': '外径',
        'size': '规格',
      };
      return map[key] || key;
    },

    destroy() {
      if (this.threeScene) {
        this.threeScene.destroy();
        this.threeScene = null;
      }
    },
  };
}

// 注册到全局
window.mold3dVisPage = mold3dVisPage;