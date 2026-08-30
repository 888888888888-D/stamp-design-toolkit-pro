/* ============================================================
   app.js —— 全局初始化、桌面 API 检测、工具函数
   ============================================================ */

// ============================================================
// 全局工具函数
// ============================================================
const App = {
  /** 当前页面工厂函数缓存 */
  pageFactories: {},

  /** 任务四：已加载的第三方库集合（避免重复加载） */
  _loadedLibs: new Set(),

  /** 任务四：页面 → 第三方库依赖映射
   *  仅在 _loadPage(key) 时按需预加载，避免全局加载 200KB+ 的 chart.min.js
   *  - chart: dashboard / statistics / history / die_life
   *  - marked + purify: ai_chat / stamping_expert / terminal_design
   */
  PAGE_LIB_DEPS: {
    dashboard: ['chart'],
    statistics: ['chart'],
    history: ['chart'],
    die_life: ['chart'],
    ai_chat: ['marked', 'purify'],
    stamping_expert: ['purify'],
    terminal_design: ['purify'],
  },

  /** 第三方库 URL 映射（与 index.html 中原全局引用路径一致） */
  LIB_URLS: {
    chart: '/static/js/lib/chart.min.js',
    marked: '/static/js/lib/marked.min.js',
    purify: '/static/js/lib/purify.min.js',
  },

  /** 任务四：动态加载 script，返回 Promise<script>
   *  用法：await App.loadScript('/static/js/lib/chart.min.js')
   *  特点：自动附加 ?v= 指纹防缓存（从页面已有的同名 script 提取）
   */
  loadScript(url) {
    return new Promise((resolve, reject) => {
      // 检查是否已存在相同 src 的 script 标签
      const existing = document.querySelector(`script[src^="${url}"]`);
      if (existing) {
        if (existing._loaded) return resolve(existing);
        existing.addEventListener('load', () => {
          existing._loaded = true;
          resolve(existing);
        });
        existing.addEventListener('error', () => reject(new Error(`加载失败: ${url}`)));
        return;
      }
      const script = document.createElement('script');
      script.src = url;
      script.async = true;
      script.onload = () => {
        script._loaded = true;
        resolve(script);
      };
      script.onerror = () => reject(new Error(`加载失败: ${url}`));
      document.head.appendChild(script);
    });
  },

  /** 任务四：按库名加载第三方库（带缓存）
   *  已加载的库直接 resolve，不会重复请求
   *  用法：await App.requireLib('chart')
   */
  requireLib(libName) {
    if (this._loadedLibs.has(libName)) return Promise.resolve();
    const url = this.LIB_URLS[libName];
    if (!url) {
      console.warn(`[App.requireLib] 未知库：${libName}`);
      return Promise.resolve();
    }
    return this.loadScript(url)
      .then(() => { this._loadedLibs.add(libName); })
      .catch(e => {
        console.warn(`[App.requireLib] ${libName} 加载失败:`, e.message);
        // 失败时不阻塞页面加载，页面有 fallback（如 dashboard 的 `if (!window.Chart) return`）
      });
  },

  /** 任务四：按页面 key 加载依赖的第三方库
   *  在 _loadPage(key) 中调用，加载完成后再渲染页面
   *  用法：await App.loadPageDeps('dashboard')
   */
  loadPageDeps(pageKey) {
    const deps = this.PAGE_LIB_DEPS[pageKey] || [];
    if (deps.length === 0) return Promise.resolve();
    return Promise.all(deps.map(d => this.requireLib(d)));
  },

  /** 注册页面工厂函数 */
  registerPage(key, factory) {
    this.pageFactories[key] = factory;
  },

  /** 获取页面工厂函数 */
  getPageFactory(key) {
    return this.pageFactories[key] || null;
  },

  /** 格式化数字 */
  formatNumber(num, decimals = 2) {
    if (num === null || num === undefined || isNaN(num)) return '-';
    const n = parseFloat(num);
    return n.toLocaleString('zh-CN', { maximumFractionDigits: decimals });
  },

  /**
   * 面向用户的对象值格式化：对象 →「键: 值」可读文本（不显示原始 JSON）
   * 供各计算页 formatResult 兜底使用
   */
  formatDisplayValue(value) {
    if (value === null || value === undefined) return '-';
    if (typeof value === 'number') return this.formatNumber(value, 4);
    if (Array.isArray(value)) return value.map(v => this.formatDisplayValue(v)).join('，');
    if (typeof value === 'object') {
      return Object.entries(value)
        .filter(([, v]) => v !== null && v !== undefined && v !== '')
        .map(([k, v]) => `${k}: ${typeof v === 'number' ? this.formatNumber(v, 4) : String(v)}`)
        .join('；');
    }
    return String(value);
  },

  /**
   * 数字滚动动画（设计文档 6.3：从旧值滚动到新值，500ms）
   * 使用 requestAnimationFrame + easeOutCubic 缓动函数
   * @param {HTMLElement} el - 目标元素
   * @param {number} from - 起始值
   * @param {number} to - 目标值
   * @param {number} duration - 动画时长（ms），默认 500
   * @param {number} decimals - 小数位数，默认 0
   * @param {string} prefix - 前缀（如 ¥）
   * @param {string} suffix - 后缀（如 %）
   */
  animateNumber(el, from, to, duration = 500, decimals = 0, prefix = '', suffix = '') {
    if (!el) return;
    // 解析失败则直接显示目标值
    const startVal = parseFloat(from) || 0;
    const endVal = parseFloat(to) || 0;
    if (startVal === endVal) {
      el.textContent = prefix + endVal.toLocaleString('zh-CN', { maximumFractionDigits: decimals, minimumFractionDigits: decimals }) + suffix;
      return;
    }
    // 取消上一次未完成的动画
    if (el._countRaf) cancelAnimationFrame(el._countRaf);
    const startTime = performance.now();
    const easeOutCubic = t => 1 - Math.pow(1 - t, 3);
    const step = (now) => {
      const elapsed = now - startTime;
      const progress = Math.min(elapsed / duration, 1);
      const eased = easeOutCubic(progress);
      const current = startVal + (endVal - startVal) * eased;
      el.textContent = prefix + current.toLocaleString('zh-CN', { maximumFractionDigits: decimals, minimumFractionDigits: decimals }) + suffix;
      if (progress < 1) {
        el._countRaf = requestAnimationFrame(step);
      } else {
        el._countRaf = null;
      }
    };
    el._countRaf = requestAnimationFrame(step);
  },

  /** 格式化日期时间 */
  formatDate(date, withTime = false) {
    if (!date) return '-';
    const d = new Date(date);
    if (isNaN(d.getTime())) return '-';
    const pad = n => n.toString().padStart(2, '0');
    let result = `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
    if (withTime) result += ` ${pad(d.getHours())}:${pad(d.getMinutes())}:${pad(d.getSeconds())}`;
    return result;
  },

  /** 格式化相对时间 */
  formatRelativeTime(date) {
    if (!date) return '-';
    const d = new Date(date);
    if (isNaN(d.getTime())) return '-';
    const now = new Date();
    const diff = Math.floor((now - d) / 1000);
    if (diff < 60) return '刚刚';
    if (diff < 3600) return `${Math.floor(diff / 60)} 分钟前`;
    if (diff < 86400) return `${Math.floor(diff / 3600)} 小时前`;
    if (diff < 86400 * 7) return `${Math.floor(diff / 86400)} 天前`;
    return this.formatDate(date);
  },

  /** 格式化文件大小 */
  formatFileSize(bytes) {
    if (!bytes) return '0 B';
    const units = ['B', 'KB', 'MB', 'GB', 'TB'];
    let i = 0;
    while (bytes >= 1024 && i < units.length - 1) {
      bytes /= 1024;
      i++;
    }
    return `${bytes.toFixed(i === 0 ? 0 : 2)} ${units[i]}`;
  },

  /** 获取状态标签 class */
  getStatusTagClass(status) {
    const map = {
      'active': 'tag-success',
      'approved': 'tag-success',
      'completed': 'tag-success',
      'pending': 'tag-warning',
      'reviewing': 'tag-info',
      'rejected': 'tag-danger',
      'failed': 'tag-danger',
      'draft': 'tag-gray',
      'inactive': 'tag-gray',
      'archived': 'tag-gray'
    };
    return map[status] || 'tag-gray';
  },

  /** 获取状态标签文本 */
  getStatusText(status) {
    const map = {
      'active': '进行中',
      'approved': '已通过',
      'completed': '已完成',
      'pending': '待处理',
      'reviewing': '审核中',
      'rejected': '已驳回',
      'failed': '失败',
      'draft': '草稿',
      'inactive': '未激活',
      'archived': '已归档',
      'submitted': '已提交'
    };
    return map[status] || status;
  },

  /** 防抖 */
  debounce(fn, delay = 300) {
    let timer = null;
    return function (...args) {
      if (timer) clearTimeout(timer);
      timer = setTimeout(() => fn.apply(this, args), delay);
    };
  },

  /** 节流 */
  throttle(fn, delay = 300) {
    let lastTime = 0;
    return function (...args) {
      const now = Date.now();
      if (now - lastTime >= delay) {
        fn.apply(this, args);
        lastTime = now;
      }
    };
  },

  /** 深拷贝 */
  deepClone(obj) {
    if (obj === null || typeof obj !== 'object') return obj;
    if (obj instanceof Date) return new Date(obj);
    if (obj instanceof Array) return obj.map(item => this.deepClone(item));
    if (obj instanceof Object) {
      const cloned = {};
      Object.keys(obj).forEach(key => { cloned[key] = this.deepClone(obj[key]); });
      return cloned;
    }
  },

  /** 生成唯一 ID */
  uuid() {
    return 'xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx'.replace(/[xy]/g, c => {
      const r = Math.random() * 16 | 0;
      return (c === 'x' ? r : (r & 0x3 | 0x8)).toString(16);
    });
  },

  /** 渲染 Markdown（marked 解析 + DOMPurify 消毒，防止 XSS） */
  renderMarkdown(text) {
    if (!text) return '';
    let html;
    if (typeof marked !== 'undefined') {
      try {
        html = marked.parse(text);
      } catch (e) {
        html = text;
      }
    } else {
      // marked 未加载时退化为 <br> 换行，再交由 sanitizeHtml 处理
      html = String(text).replace(/\n/g, '<br>');
    }
    return this.sanitizeHtml(html);
  },

  /** HTML 消毒：使用 DOMPurify 过滤危险标签和属性（XSS 防御核心）。
      DOMPurify 未加载时退化为纯文本转义，绝不返回原始 HTML。 */
  sanitizeHtml(html) {
    if (typeof window.DOMPurify !== 'undefined') {
      try {
        return window.DOMPurify.sanitize(html, {
          // 仅允许常见的 Markdown 渲染所需标签
          ALLOWED_TAGS: [
            'p', 'br', 'strong', 'em', 'code', 'pre', 'ul', 'ol', 'li',
            'h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'blockquote', 'a', 'table',
            'thead', 'tbody', 'tr', 'td', 'th', 'hr', 'img', 'span', 'div',
            'del', 'ins', 'sub', 'sup', 'mark', 'dl', 'dt', 'dd'
          ],
          ALLOWED_ATTR: [
            'href', 'src', 'alt', 'title', 'class', 'target', 'rel',
            'colspan', 'rowspan', 'align', 'width', 'height'
          ],
          ALLOW_DATA_ATTR: false,
          // 强制 a 标签安全：添加 noopener/noreferrer
          ADD_ATTR: ['target', 'rel'],
          FORBID_TAGS: ['script', 'style', 'iframe', 'object', 'embed', 'form', 'input', 'button'],
          FORBID_ATTR: ['onerror', 'onload', 'onclick', 'onmouseover', 'onfocus', 'onblur']
        });
      } catch (e) {
        console.error('[App.sanitizeHtml] DOMPurify sanitize failed:', e);
        return '';
      }
    }
    // 兜底：DOMPurify 未加载时退化为纯文本转义（保留换行）
    if (html === null || html === undefined) return '';
    const div = document.createElement('div');
    div.textContent = String(html);
    return div.innerHTML.replace(/\n/g, '<br>');
  },

  /** 转义 HTML（保留用于非 Markdown 场景的纯文本输出） */
  escapeHtml(text) {
    if (text === null || text === undefined) return '';
    const div = document.createElement('div');
    div.textContent = String(text);
    return div.innerHTML;
  },

  /** 创建 Chart 实例（带主题色 —— 深蓝科技风 v4.0） */
  createChart(ctx, config) {
    if (typeof Chart === 'undefined') {
      console.error('Chart.js 未加载');
      return null;
    }
    // 深蓝科技风色板：主蓝 + 青色 + 语义色（与 tokens.css --chart-* 一致）
    const themeColors = [
      '#1677ff', '#13c2c2', '#52c41a', '#faad14',
      '#ff4d4f', '#722ed1', '#fa8c16', '#69b1ff'
    ];
    if (config.data && config.data.datasets) {
      config.data.datasets.forEach((ds, idx) => {
        if (!ds.backgroundColor && !ds.borderColor) {
          if (ds.type === 'line' || config.type === 'line') {
            ds.borderColor = themeColors[idx % themeColors.length];
            ds.backgroundColor = themeColors[idx % themeColors.length] + '20';
            ds.borderWidth = ds.borderWidth || 2;
            ds.tension = ds.tension || 0.3;
          } else {
            ds.backgroundColor = themeColors;
          }
        }
        // 设计文档 4.2：柱状图圆角顶部（bar 类型）
        if (ds.type === 'bar' || config.type === 'bar') {
          ds.borderRadius = ds.borderRadius ?? 6;
          ds.borderSkipped = ds.borderSkipped || false;
        }
      });
    }
    // 主题选项（深蓝科技风）
    config.options = config.options || {};
    config.options.responsive = config.options.responsive !== false;
    config.options.maintainAspectRatio = false;
    config.options.plugins = config.options.plugins || {};
    config.options.plugins.legend = config.options.plugins.legend || {
      labels: { color: '#8cb3e0', font: { family: 'Microsoft YaHei', size: 12 } }
    };
    if (config.type === 'line' || config.type === 'bar') {
      config.options.scales = config.options.scales || {};
      config.options.scales.x = config.options.scales.x || {
        ticks: { color: '#8cb3e0' },
        grid: { color: 'rgba(22, 119, 255, 0.10)' }
      };
      config.options.scales.y = config.options.scales.y || {
        ticks: { color: '#8cb3e0' },
        grid: { color: 'rgba(22, 119, 255, 0.10)' }
      };
      // 设计文档 4.2：网格线极淡蓝色虚线（强制应用，覆盖页面配置）
      ['x', 'y'].forEach(axis => {
        const ax = config.options.scales[axis];
        if (ax && ax.grid) {
          ax.grid.borderDash = [4, 4];
          ax.grid.color = ax.grid.color || 'rgba(22, 119, 255, 0.10)';
        }
      });
    }
    return new Chart(ctx, config);
  }
};

// ============================================================
// Chart.js 全局插件：环形图中心文字（设计文档 4.2）
// 对 doughnut/pie 类型图表，在中心绘制总和数字 + 标签
// 通过 dataset.centerText 配置控制：{ display: true, label: '总客户数' }
// ============================================================
if (typeof Chart !== 'undefined') {
  const centerTextPlugin = {
    id: 'centerText',
    afterDraw(chart) {
      const ds = chart.data.datasets[0];
      if (!ds || !ds.centerText || !ds.centerText.display) return;
      const type = chart.config.type;
      if (type !== 'doughnut' && type !== 'pie') return;
      const ctx = chart.ctx;
      const { width, height } = chart;
      const cx = width / 2;
      const cy = height / 2;
      // 计算总和
      const total = (ds.data || []).reduce((s, v) => s + (parseFloat(v) || 0), 0);
      const fmtTotal = Number.isInteger(total) ? total.toLocaleString('zh-CN') : total.toFixed(2);
      // 绘制大数字
      ctx.save();
      ctx.textAlign = 'center';
      ctx.textBaseline = 'middle';
      // 大数字
      ctx.font = 'bold 28px "Microsoft YaHei", sans-serif';
      ctx.fillStyle = '#e6f0ff';
      ctx.shadowColor = 'rgba(22, 119, 255, 0.5)';
      ctx.shadowBlur = 12;
      ctx.fillText(fmtTotal, cx, cy - 10);
      // 标签
      ctx.shadowBlur = 0;
      ctx.font = '12px "Microsoft YaHei", sans-serif';
      ctx.fillStyle = '#5c7a9e';
      const label = ds.centerText.label || '';
      if (label) ctx.fillText(label, cx, cy + 16);
      ctx.restore();
    }
  };
  Chart.register(centerTextPlugin);
}

// ============================================================
// 桌面 API 检测
// ============================================================
window.addEventListener('pywebviewready', () => {
  console.log('[PyWebView] 桌面 API 就绪');
});

// ============================================================
// 全局错误处理
// ============================================================
window.addEventListener('error', (e) => {
  const msg = (e.error && e.error.message) || e.message || '';
  // 过滤无害的内部调试报错：Alpine.js 内部 __x 访问、SPA 路由中断
  if (msg.includes('$data') || msg.includes('__x')) return;
  if (msg.includes('ERR_ABORTED') || msg.includes('aborted')) return;
  // 过滤页面切换时 Chart.js 残留回调的 getContext 错误
  if (msg.includes('getContext')) return;
  // 过滤跨域脚本的脱敏错误（"Script error." 无堆栈）：
  // 浏览器扩展（如 Vite 检测工具注入的 /@vite/client）产生的跨域错误，
  // 因无堆栈无法定位也无从修复，与本应用无关，降噪为 debug 不再报 error
  if (msg.trim() === 'Script error.' && !e.error) {
    console.debug('[全局错误] 已忽略跨域脚本脱敏错误（Script error.，通常来自浏览器扩展）');
    return;
  }
  console.error('[全局错误]', e.error || e.message);
});

window.addEventListener('unhandledrejection', (e) => {
  console.error('[未处理的 Promise]', e.reason);
});

// ============================================================
// 页面工厂注册中心（页面 JS 文件会调用 App.registerPage）
// ============================================================
// 示例：
// App.registerPage('dashboard', () => ({ ... }));
// 页面 HTML 中通过 x-data="dashboardPage()" 调用，dashboardPage 函数定义在页面 JS 中

// ============================================================
// Alpine 启动后的初始化
// ============================================================
document.addEventListener('alpine:initialized', () => {
  console.log('[Alpine] 初始化完成');
  // 确保 Toast 全局可用
  window.Toast = Toast;
  // 渲染图标
  lucide.createIcons();
});

// ============================================================
// 注册 x-count 自定义指令 —— 数字滚动动画（设计文档 6.3）
// 用法：<span x-count="kpi.value" x-count-decimals="0" x-count-prefix="¥" x-count-suffix="%"></span>
// 当表达式值变化时，从旧值平滑滚动到新值（500ms，easeOutCubic）
// ============================================================
document.addEventListener('alpine:init', () => {
  if (!window.Alpine) return;
  Alpine.directive('count', (el, { expression }, { effect, evaluateLater }) => {
    const getValue = evaluateLater(expression);

    effect(() => {
      getValue(value => {
        // 动态读取参数属性（支持 :x-count-decimals 等动态绑定）
        const decimals = parseInt(el.getAttribute('x-count-decimals') || '0', 10);
        const prefix = el.getAttribute('x-count-prefix') || '';
        const suffix = el.getAttribute('x-count-suffix') || '';
        const duration = parseInt(el.getAttribute('x-count-duration') || '500', 10);
        // 解析数值（支持字符串带逗号、货币符号）
        const numVal = typeof value === 'number' ? value :
          parseFloat(String(value || '').replace(/[^\d.-]/g, '')) || 0;
        // 首次加载时从 0 滚动到目标值；后续变化从旧值滚动到新值
        const oldVal = el._countCurrent;
        const fromVal = (oldVal === undefined || oldVal === null) ? 0 : oldVal;
        App.animateNumber(el, fromVal, numVal, duration, decimals, prefix, suffix);
        el._countCurrent = numVal;
      });
    });
  });
});

// ============================================================
// 暴露到全局
// ============================================================
window.App = App;
window.API = API;
window.Toast = Toast;
window.PAGE_ICONS = PAGE_ICONS;
