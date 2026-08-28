/* ============================================================
   API 调用封装 —— 统一 fetch + SSE 流式 + 文件上传
   所有方法返回 Promise<data>，失败时 Toast 提示并抛出

   Sprint 1 安全加固：
     - 集成 token 化 session：所有请求自动携带 Authorization: Bearer <token>
     - 401 响应自动清除 token 并触发 auth:unauthorized 事件
     - 修复 AbortController 定时器泄漏（finally 中 clearTimeout）
   ============================================================ */

const API = {
  // 基础 URL
  baseUrl: '',

  // 请求超时（ms）
  timeout: 30000,

  // token 在 localStorage 中的存储键名
  _tokenKey: 'stamp_toolkit_auth_token',

  /** 设置认证 token（登录成功后调用） */
  setToken(token) {
    if (token) {
      try {
        localStorage.setItem(this._tokenKey, token);
      } catch (e) {
        console.warn('[API] localStorage 不可用，token 仅存活于内存');
        this._memoryToken = token;
      }
    } else {
      this.clearToken();
    }
  },

  /** 获取当前 token */
  getToken() {
    try {
      return localStorage.getItem(this._tokenKey) || (this._memoryToken || '');
    } catch (e) {
      return this._memoryToken || '';
    }
  },

  /** 清除 token（登出或 401 时调用） */
  clearToken() {
    try {
      localStorage.removeItem(this._tokenKey);
    } catch (e) {
      // ignore
    }
    this._memoryToken = '';
  },

  /** 构建认证 headers（供 request/upload/stream 共用） */
  _authHeaders() {
    const token = this.getToken();
    return token ? { 'Authorization': `Bearer ${token}` } : {};
  },

  /**
   * 统一请求方法
   * @param {string} method - GET/POST/PUT/DELETE
   * @param {string} path - API 路径（如 /api/calc/types）
   * @param {object} options - { params, body, headers, timeout }
   * @returns {Promise<any>} - data 字段
   */
  async request(method, path, options = {}) {
    const url = this._buildUrl(path, options.params);
    const controller = new AbortController();
    // 修复定时器泄漏：保存 timer，在 finally 中清理
    const timer = setTimeout(() => controller.abort(), options.timeout || this.timeout);

    const fetchOptions = {
      method,
      headers: {
        'Content-Type': 'application/json',
        ...this._authHeaders(),
        ...(options.headers || {})
      },
      signal: controller.signal
    };
    if (options.body !== undefined && method !== 'GET' && method !== 'DELETE') {
      fetchOptions.body = JSON.stringify(options.body);
    }

    try {
      const resp = await fetch(url, fetchOptions);

      // 401 处理：清除 token 并触发全局事件，供 appShell 跳转登录页
      if (resp.status === 401) {
        this.clearToken();
        Toast.error('登录已过期', '请重新登录');
        window.dispatchEvent(new CustomEvent('auth:unauthorized'));
        throw new Error('未登录或登录已过期');
      }

      const result = await this._parseResponse(resp);
      if (!result.success) {
        const errMsg = result.error || '请求失败';
        Toast.error(errMsg);
        throw new Error(errMsg);
      }
      return result.data;
    } catch (err) {
      if (err.name === 'AbortError') {
        Toast.error('请求超时');
        throw new Error('请求超时');
      }
      // 避免对 401 错误重复 Toast
      if (err.message && err.message !== '未登录或登录已过期') {
        Toast.error(err.message);
      }
      throw err;
    } finally {
      clearTimeout(timer);
    }
  },

  /** GET 请求 */
  async get(path, params, options = {}) {
    return this.request('GET', path, { ...options, params });
  },

  /** POST 请求 */
  async post(path, body, options = {}) {
    return this.request('POST', path, { ...options, body });
  },

  /** PUT 请求 */
  async put(path, body, options = {}) {
    return this.request('PUT', path, { ...options, body });
  },

  /** DELETE 请求 */
  async del(path, options = {}) {
    return this.request('DELETE', path, options);
  },

  /**
   * 文件上传（multipart/form-data）
   * @param {string} path - 上传路径
   * @param {File|File[]} files - 文件或文件数组
   * @param {object} extra - 额外表单字段
   * @param {function} onProgress - 进度回调
   */
  async upload(path, files, extra = {}, onProgress) {
    const formData = new FormData();
    if (Array.isArray(files)) {
      files.forEach(f => formData.append('files', f, f.name));
    } else {
      formData.append('file', files, files.name);
    }
    Object.entries(extra).forEach(([k, v]) => formData.append(k, v));

    return new Promise((resolve, reject) => {
      const xhr = new XMLHttpRequest();
      xhr.open('POST', this._buildUrl(path));
      xhr.timeout = 300000; // 上传 5 分钟超时

      // 携带认证 token
      const token = this.getToken();
      if (token) {
        xhr.setRequestHeader('Authorization', `Bearer ${token}`);
      }

      if (onProgress) {
        xhr.upload.onprogress = (e) => {
          if (e.lengthComputable) {
            onProgress(Math.round((e.loaded / e.total) * 100));
          }
        };
      }

      xhr.onload = () => {
        // 401 处理
        if (xhr.status === 401) {
          this.clearToken();
          Toast.error('登录已过期', '请重新登录');
          window.dispatchEvent(new CustomEvent('auth:unauthorized'));
          reject(new Error('未登录或登录已过期'));
          return;
        }
        try {
          const result = JSON.parse(xhr.responseText);
          if (result.success) {
            resolve(result.data);
          } else {
            Toast.error(result.error || '上传失败');
            reject(new Error(result.error));
          }
        } catch (e) {
          Toast.error('上传响应解析失败');
          reject(e);
        }
      };

      xhr.onerror = () => {
        Toast.error('上传失败：网络错误');
        reject(new Error('网络错误'));
      };

      xhr.ontimeout = () => {
        Toast.error('上传超时');
        reject(new Error('上传超时'));
      };

      xhr.send(formData);
    });
  },

  /**
   * 文件下载
   * @param {string} path - 下载路径
   * @param {string} filename - 保存的文件名
   */
  async download(path, params) {
    const url = this._buildUrl(path, params);
    try {
      const resp = await fetch(url, {
        headers: this._authHeaders()
      });
      if (resp.status === 401) {
        this.clearToken();
        Toast.error('登录已过期', '请重新登录');
        window.dispatchEvent(new CustomEvent('auth:unauthorized'));
        throw new Error('未登录或登录已过期');
      }
      if (!resp.ok) throw new Error('下载失败');
      const blob = await resp.blob();
      const downloadUrl = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = downloadUrl;
      a.download = params.filename || 'download';
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      URL.revokeObjectURL(downloadUrl);
    } catch (err) {
      Toast.error('下载失败: ' + err.message);
      throw err;
    }
  },

  /**
   * SSE 流式请求
   * @param {string} path - 请求路径
   * @param {object} body - 请求体
   * @param {function} onChunk - chunk 回调 (chunk: string) => void
   * @param {function} onDone - 完成回调
   * @param {function} onError - 错误回调
   */
  async stream(path, body, onChunk, onDone, onError, options = {}) {
    // 空闲超时：若 N 秒内无任何数据到达，则中止连接（防止网络异常时永久挂起）
    // 默认 120 秒，可通过 options.idleTimeout 自定义；正常流式响应每次有数据都会重置定时器
    const idleTimeout = options.idleTimeout || 120000;
    const controller = new AbortController();
    let idleTimer = null;

    const resetIdleTimer = () => {
      if (idleTimer) clearTimeout(idleTimer);
      idleTimer = setTimeout(() => controller.abort(), idleTimeout);
    };

    try {
      resetIdleTimer();
      const resp = await fetch(this._buildUrl(path), {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Accept': 'text/event-stream',
          ...this._authHeaders()
        },
        body: JSON.stringify(body || {}),
        signal: controller.signal
      });

      if (resp.status === 401) {
        this.clearToken();
        Toast.error('登录已过期', '请重新登录');
        window.dispatchEvent(new CustomEvent('auth:unauthorized'));
        throw new Error('未登录或登录已过期');
      }

      if (!resp.ok) {
        throw new Error(`HTTP ${resp.status}`);
      }

      const reader = resp.body.getReader();
      const decoder = new TextDecoder('utf-8');
      let buffer = '';

      while (true) {
        resetIdleTimer();
        const { done, value } = await reader.read();
        if (done) break;

        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split('\n');
        buffer = lines.pop() || '';

        for (const line of lines) {
          if (!line.startsWith('data: ')) continue;
          const jsonStr = line.slice(6).trim();
          if (!jsonStr) continue;
          try {
            const payload = JSON.parse(jsonStr);
            if (payload.done) {
              if (onDone) onDone();
              return;
            }
            if (payload.error) {
              Toast.error(payload.error);
              if (onError) onError(payload.error);
              return;
            }
            if (payload.chunk !== undefined && onChunk) {
              onChunk(payload.chunk);
            }
          } catch (e) {
            // 忽略 JSON 解析错误
          }
        }
      }
      if (onDone) onDone();
    } catch (err) {
      if (err.name === 'AbortError') {
        Toast.error('流式请求超时（无数据到达）');
        if (onError) onError('流式请求超时');
        return;
      }
      Toast.error('流式请求失败: ' + err.message);
      if (onError) onError(err.message);
      throw err;
    } finally {
      if (idleTimer) clearTimeout(idleTimer);
    }
  },

  /** 构建 URL（含 query string） */
  _buildUrl(path, params) {
    const url = this.baseUrl + path;
    if (!params) return url;
    const query = Object.entries(params)
      .filter(([k, v]) => v !== undefined && v !== null && v !== '')
      .map(([k, v]) => `${encodeURIComponent(k)}=${encodeURIComponent(v)}`)
      .join('&');
    return query ? `${url}?${query}` : url;
  },

  /** 解析响应 */
  async _parseResponse(resp) {
    const contentType = resp.headers.get('content-type') || '';
    if (contentType.includes('application/json')) {
      return await resp.json();
    }
    const text = await resp.text();
    try { return JSON.parse(text); } catch (e) {
      return { success: false, error: text, data: null };
    }
  }
};

// ============================================================
// Toast 全局工具（供 API 内部调用）
// ============================================================
const Toast = {
  _store: null,
  _init() {
    if (this._store) return;
    // 延迟初始化，等待 Alpine 就绪
    document.addEventListener('alpine:initialized', () => {
      const el = document.querySelector('[x-data*="toastStore"]');
      if (el && el._x_dataStack) {
        this._store = el._x_dataStack[0];
      }
    });
  },
  _push(type, title, message) {
    if (window.Alpine && document.querySelector('[x-data*="toastStore"]')) {
      const el = document.querySelector('[x-data*="toastStore"]');
      if (el._x_dataStack) {
        el._x_dataStack[0].add(type, title, message);
        return;
      }
    }
    // Fallback: console
    console[type === 'danger' ? 'error' : 'log'](`[${type}] ${title}: ${message || ''}`);
  },
  success(title, message) { this._push('success', title, message); },
  error(title, message) { this._push('danger', title, message); },
  warning(title, message) { this._push('warning', title, message); },
  info(title, message) { this._push('info', title, message); }
};
Toast._init();