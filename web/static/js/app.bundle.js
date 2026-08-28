const API = {
baseUrl: '',
timeout: 30000,
_tokenKey: 'stamp_toolkit_auth_token',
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
getToken() {
try {
return localStorage.getItem(this._tokenKey) || (this._memoryToken || '');
} catch (e) {
return this._memoryToken || '';
}
},
clearToken() {
try {
localStorage.removeItem(this._tokenKey);
} catch (e) {
}
this._memoryToken = '';
},
_authHeaders() {
const token = this.getToken();
return token ? { 'Authorization': `Bearer ${token}` } : {};
},
async request(method, path, options = {}) {
const url = this._buildUrl(path, options.params);
const controller = new AbortController();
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
if (err.message && err.message !== '未登录或登录已过期') {
Toast.error(err.message);
}
throw err;
} finally {
clearTimeout(timer);
}
},
async get(path, params, options = {}) {
return this.request('GET', path, { ...options, params });
},
async post(path, body, options = {}) {
return this.request('POST', path, { ...options, body });
},
async put(path, body, options = {}) {
return this.request('PUT', path, { ...options, body });
},
async del(path, options = {}) {
return this.request('DELETE', path, options);
},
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
xhr.timeout = 300000;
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
async stream(path, body, onChunk, onDone, onError, options = {}) {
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
_buildUrl(path, params) {
const url = this.baseUrl + path;
if (!params) return url;
const query = Object.entries(params)
.filter(([k, v]) => v !== undefined && v !== null && v !== '')
.map(([k, v]) => `${encodeURIComponent(k)}=${encodeURIComponent(v)}`)
.join('&');
return query ? `${url}?${query}` : url;
},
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
const Toast = {
_store: null,
_init() {
if (this._store) return;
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
console[type === 'danger' ? 'error' : 'log'](`[${type}] ${title}: ${message || ''}`);
},
success(title, message) { this._push('success', title, message); },
error(title, message) { this._push('danger', title, message); },
warning(title, message) { this._push('warning', title, message); },
info(title, message) { this._push('info', title, message); }
};
Toast._init();
const PAGE_ICONS = {
dashboard: 'layout-dashboard',
engineering: 'calculator',
progressive_die: 'layers',
cad_tools: 'pen-tool',
drawing_management: 'file-image',
stamping_expert: 'award',
terminal_design: 'git-branch',
terminal_toolbox: 'wrench',
terminal_library: 'library-big',
furniture_terminal_handbook: 'book-open',
die_life: 'activity',
stamping_3d_center: 'box',
mold_3d: 'box',
mold_3d_visualization: 'cube',
quotation: 'receipt',
project: 'folder-kanban',
material: 'package',
statistics: 'bar-chart-3',
business_integration: 'network',
ai_chat: 'sparkles',
ai_settings: 'settings-2',
history: 'history',
export_center: 'file-down',
notification_center: 'bell',
system_admin: 'shield',
health_check: 'heart-pulse',
help_center: 'help-circle',
backup: 'database-backup',
settings: 'settings'
};
const GROUP_ICONS = {
'设计核心': 'pen-tool',
'高级设计': 'award',
'业务管理': 'briefcase',
'AI 助手': 'sparkles',
'系统管理': 'settings'
};
const GROUP_DEFAULT_PAGE = {
'设计核心': 'dashboard',
'高级设计': 'stamping_expert',
'业务管理': 'quotation',
'AI 助手': 'ai_chat',
'系统管理': 'history'
};
function appShell() {
return {
sidebarCollapsed: false,
mobileSidebarOpen: false,
navGroups: [],
currentPage: 'dashboard',
currentPageTitle: '仪表盘',
currentGroup: '设计核心',
currentGroupIndex: 0,
unreadCount: 0,
appVersion: '2.0.0',
userDataDir: '',
flaskPort: '',
currentTime: '',
_timeTimer: null,
_loadedScripts: new Set(),
_loadedPageCSS: new Set(),
_lastPageInGroup: {},
_pageLoadId: 0,
async init() {
try {
const nav = await API.get('/api/nav');
this.navGroups = (nav?.groups || []).map(g => ({
...g,
icon: GROUP_ICONS[g.group] || 'folder',
expanded: g.expanded !== false,
items: (g.items || []).map(it => ({
...it,
icon: PAGE_ICONS[it.key] || 'circle'
}))
}));
this.navGroups.forEach(g => {
if (!this._lastPageInGroup[g.group]) {
this._lastPageInGroup[g.group] = GROUP_DEFAULT_PAGE[g.group] || (g.items[0] && g.items[0].key) || 'dashboard';
}
});
} catch (e) {
console.error('加载导航失败:', e);
}
this._loadDesktopInfo();
this._updateTime();
this._timeTimer = setInterval(() => this._updateTime(), 1000);
this._initRouter();
this.$nextTick(() => lucide.createIcons());
this._loadUnreadCount();
this._initResponsive();
},
_initResponsive() {
const BREAKPOINTS = [
{ name: 'xl', query: '(min-width: 1920px)' },
{ name: 'lg', query: '(min-width: 1200px) and (max-width: 1919px)' },
{ name: 'md', query: '(min-width: 768px) and (max-width: 1199px)' },
{ name: 'sm', query: '(min-width: 481px) and (max-width: 767px)' },
{ name: 'xs', query: '(max-width: 480px)' },
];
this._userCollapsed = false;
const updateScreen = () => {
for (const bp of BREAKPOINTS) {
if (window.matchMedia(bp.query).matches) {
document.body.setAttribute('data-screen', bp.name);
this._currentScreen = bp.name;
break;
}
}
};
const sidebarMQ = window.matchMedia('(max-width: 768px)');
const handleSidebar = (e) => {
if (e.matches) {
if (!this.sidebarCollapsed) {
this.sidebarCollapsed = true;
}
} else {
if (!this._userCollapsed && this.sidebarCollapsed) {
this.sidebarCollapsed = false;
}
}
};
const drawerMQ = window.matchMedia('(max-width: 768px)');
const handleDrawer = (e) => {
if (e.matches) {
document.querySelectorAll('.drawer.open').forEach(d => d.classList.remove('open'));
document.querySelectorAll('.drawer-overlay').forEach(o => o.remove());
document.querySelectorAll('[x-data]').forEach(el => {
if (el._x_dataStack && el._x_dataStack[0] && 'drawerOpen' in el._x_dataStack[0]) {
el._x_dataStack[0].drawerOpen = false;
}
});
}
};
let resizeTimer = null;
const onResize = () => {
if (resizeTimer) clearTimeout(resizeTimer);
resizeTimer = setTimeout(() => {
updateScreen();
}, 100);
};
updateScreen();
handleSidebar(sidebarMQ);
handleDrawer(drawerMQ);
BREAKPOINTS.forEach(bp => {
const mql = window.matchMedia(bp.query);
if (mql.addEventListener) mql.addEventListener('change', updateScreen);
else if (mql.addListener) mql.addListener(updateScreen);
});
if (sidebarMQ.addEventListener) sidebarMQ.addEventListener('change', handleSidebar);
else if (sidebarMQ.addListener) sidebarMQ.addListener(handleSidebar);
if (drawerMQ.addEventListener) drawerMQ.addEventListener('change', handleDrawer);
else if (drawerMQ.addListener) drawerMQ.addListener(handleDrawer);
window.addEventListener('resize', onResize);
this._resizeCleanup = () => {
if (resizeTimer) clearTimeout(resizeTimer);
window.removeEventListener('resize', onResize);
};
},
switchGroup(gIdx) {
if (gIdx < 0 || gIdx >= this.navGroups.length) return;
const group = this.navGroups[gIdx];
if (!group) return;
this.currentGroupIndex = gIdx;
this.currentGroup = group.group;
const targetKey = this._lastPageInGroup[group.group] ||
GROUP_DEFAULT_PAGE[group.group] ||
(group.items[0] && group.items[0].key) ||
'dashboard';
this.$nextTick(() => lucide.createIcons());
if (this.currentPage !== targetKey) {
this.navigate(targetKey);
}
},
destroy() {
if (this._timeTimer) {
clearInterval(this._timeTimer);
this._timeTimer = null;
}
if (this._resizeCleanup) {
this._resizeCleanup();
this._resizeCleanup = null;
}
},
_initRouter() {
window.addEventListener('hashchange', () => this._handleHashChange());
this._handleHashChange();
},
_handleHashChange() {
const hash = location.hash.slice(2) || 'dashboard';
const isInitial = !this._routerInitialized;
this._routerInitialized = true;
if (isInitial || hash !== this.currentPage) {
this.navigate(hash, true);
}
},
navigate(key, fromHash = false) {
if (!key) return;
this.currentPage = key;
if (this.mobileSidebarOpen) this.mobileSidebarOpen = false;
const pageInfo = this._findPage(key);
if (pageInfo) {
this.currentPageTitle = pageInfo.label;
this.currentGroup = pageInfo.group;
const gIdx = this.navGroups.findIndex(g => g.group === pageInfo.group);
if (gIdx >= 0) this.currentGroupIndex = gIdx;
if (pageInfo.group !== 'system') {
this._lastPageInGroup[pageInfo.group] = key;
}
}
if (!fromHash) {
location.hash = `#/${key}`;
}
this._loadPage(key);
const cpEl = document.querySelector('[x-data*="commandPalette"]');
if (cpEl && cpEl._x_dataStack) cpEl._x_dataStack[0].close();
this.$nextTick(() => lucide.createIcons());
},
openAIAssistant() {
const pageKey = this.currentPage;
const pageTitle = this.currentPageTitle;
let params = {};
let calcType = '';
try {
const view = document.getElementById('view');
const firstChild = view && view.firstElementChild;
if (firstChild && firstChild._x_dataStack && firstChild._x_dataStack[0]) {
const data = firstChild._x_dataStack[0];
params = data.params ? { ...data.params } : {};
calcType = data.currentType || data.calcType || data.activeTab || '';
}
} catch (e) {
console.warn('[AI助手] 收集页面参数失败:', e);
}
Object.keys(params).forEach(k => {
const v = params[k];
if (v === null || v === undefined || v === '' || typeof v === 'function') delete params[k];
else if (typeof v === 'object') params[k] = JSON.stringify(v);
else params[k] = String(v);
});
if (window.SmartAIButton) {
window.SmartAIButton.open(pageKey, params, calcType, '');
} else {
this.navigate('ai_chat');
}
},
_PAGE_CSS_MAP: {
'terminal_drawings': '/static/css/terminal_drawings.css',
'progressive_die': '/static/css/progressive_die.css',
},
async _loadPage(key) {
const view = document.getElementById('view');
this._pageLoadId++;
const loadId = this._pageLoadId;
this._destroyAlpineTrees(view);
await new Promise(r => setTimeout(r, 0));
if (loadId !== this._pageLoadId) return;
view.innerHTML = '<div class="loading-container"><div class="spinner spinner-lg"></div><span>加载中...</span></div>';
try {
if (window.App && typeof App.loadPageDeps === 'function') {
await App.loadPageDeps(key);
}
const scriptId = `page-script-${key}`;
if (!this._loadedScripts.has(scriptId)) {
await new Promise((resolve) => {
const script = document.createElement('script');
script.id = scriptId;
script.src = `/static/js/pages/${key}.js?v=${Date.now()}`;
script.onload = () => {
this._loadedScripts.add(scriptId);
resolve();
};
script.onerror = () => {
console.warn(`页面 ${key}.js 加载失败，可能未实现`);
resolve();
};
document.head.appendChild(script);
});
}
const cssUrl = this._PAGE_CSS_MAP[key];
if (cssUrl && !this._loadedPageCSS.has(key)) {
const link = document.createElement('link');
link.rel = 'stylesheet';
link.href = cssUrl + `?v=${Date.now()}`;
document.head.appendChild(link);
this._loadedPageCSS.add(key);
}
if (loadId !== this._pageLoadId) return;
const resp = await fetch(`/pages/${key}.html?v=${Date.now()}`, { cache: 'no-cache' });
if (!resp.ok) throw new Error(`页面 ${key} 加载失败 (${resp.status})`);
const html = await resp.text();
if (loadId !== this._pageLoadId) return;
this._destroyAlpineTrees(view);
view.innerHTML = html;
setTimeout(() => lucide.createIcons(), 100);
} catch (err) {
if (loadId !== this._pageLoadId) return;
view.innerHTML = `
<div class="empty-state">
<i data-lucide="file-question" class="empty-state-icon"></i>
<div class="empty-state-title">页面加载失败</div>
<div class="empty-state-desc">${err.message}</div>
</div>`;
lucide.createIcons();
}
},
_destroyAlpineTrees(root) {
if (!root || !window.Alpine) return;
try {
root.querySelectorAll('[x-data]').forEach(el => {
try {
const data = Alpine.$data ? Alpine.$data(el) : null;
if (data && typeof data.destroy === 'function') {
data.destroy();
}
} catch (e) {  }
try { Alpine.destroyTree(el); } catch (e) {  }
});
root.querySelectorAll('template[x-for], template[x-if]').forEach(el => {
if (Array.isArray(el._x_cleanup)) {
el._x_cleanup.forEach(fn => { try { fn(); } catch (e) {} });
el._x_cleanup = [];
}
});
} catch (e) {
console.warn('Alpine 树清理失败:', e);
}
},
_findPage(key) {
for (const g of this.navGroups) {
for (const it of g.items) {
if (it.key === key) return { ...it, group: g.group };
}
}
if (key === 'settings') return { key: 'settings', label: '设置', group: 'system' };
return null;
},
toggleSidebar() {
this.sidebarCollapsed = !this.sidebarCollapsed;
this._userCollapsed = this.sidebarCollapsed;
this.$nextTick(() => lucide.createIcons());
},
toggleMobileSidebar() {
this.mobileSidebarOpen = !this.mobileSidebarOpen;
},
closeMobileSidebar() {
this.mobileSidebarOpen = false;
},
toggleGroup(idx) {
this.navGroups[idx].expanded = !this.navGroups[idx].expanded;
},
openCommandPalette() {
const el = document.querySelector('[x-data*="commandPalette"]');
if (el && el._x_dataStack) {
el._x_dataStack[0].open = true;
this.$nextTick(() => el._x_dataStack[0].$refs.input?.focus());
}
},
handleShortcut(e) {
if (e.ctrlKey && e.key.toLowerCase() === 'b') {
e.preventDefault();
this.toggleSidebar();
}
if (e.ctrlKey && e.key.toLowerCase() === 'p') {
e.preventDefault();
this.openCommandPalette();
}
if (e.ctrlKey && e.shiftKey && e.key.toLowerCase() === 'a') {
e.preventDefault();
this.openAIAssistant();
}
if (e.ctrlKey && e.key === ',') {
e.preventDefault();
this.navigate('settings');
}
if (e.key === 'F5') {
e.preventDefault();
this._loadPage(this.currentPage);
}
if (e.key === 'F11') {
e.preventDefault();
if (window.pywebview && window.pywebview.api) {
window.pywebview.api.toggle_fullscreen();
}
}
},
async _loadDesktopInfo() {
try {
if (window.pywebview && window.pywebview.api) {
this.appVersion = await window.pywebview.api.get_app_version() || '2.0.0';
this.userDataDir = await window.pywebview.api.get_user_data_dir() || '';
}
} catch (e) {
console.warn('桌面 API 不可用（可能非 PyWebView 环境）');
}
try {
this.flaskPort = window.location.port || '5000';
} catch (e) {}
if (!this.userDataDir) {
try {
const params = await API.get('/api/system/params');
if (params && params.user_data_dir) {
this.userDataDir = params.user_data_dir;
}
} catch (e) {}
}
},
async _loadUnreadCount() {
try {
const result = await API.get('/api/system/notifications/unread-count');
if (result && typeof result.count === 'number') {
this.unreadCount = result.count;
} else if (typeof result === 'number') {
this.unreadCount = result;
}
} catch (e) {
}
},
_updateTime() {
const now = new Date();
const pad = n => n.toString().padStart(2, '0');
this.currentTime = `${pad(now.getHours())}:${pad(now.getMinutes())}:${pad(now.getSeconds())}`;
}
};
}
function toastStore() {
return {
toasts: [],
_seq: 0,
_timers: {},
add(type, title, message) {
const id = ++this._seq;
const icons = {
success: 'check-circle',
warning: 'alert-triangle',
danger: 'x-circle',
info: 'info'
};
const toast = { id, type, title, message: message || '', icon: icons[type] || 'info' };
this.toasts.push(toast);
this._timers[id] = setTimeout(() => this.remove(id), 3500);
setTimeout(() => lucide.createIcons(), 50);
},
success(title, message) { this.add('success', title, message); },
error(title, message) { this.add('danger', title, message); },
warning(title, message) { this.add('warning', title, message); },
info(title, message) { this.add('info', title, message); },
remove(id) {
const idx = this.toasts.findIndex(t => t.id === id);
if (idx >= 0) this.toasts.splice(idx, 1);
if (this._timers[id]) {
clearTimeout(this._timers[id]);
delete this._timers[id];
}
},
pause(t) {
if (this._timers[t.id]) {
clearTimeout(this._timers[t.id]);
}
},
resume(t) {
this._timers[t.id] = setTimeout(() => this.remove(t.id), 2000);
}
};
}
function commandPalette() {
return {
open: false,
query: '',
selectedIndex: 0,
get filtered() {
if (!window.Alpine) return [];
const shellEl = document.querySelector('[x-data*="appShell"]');
if (!shellEl || !shellEl._x_dataStack) return [];
const shell = shellEl._x_dataStack[0];
const allItems = [];
shell.navGroups.forEach(g => {
g.items.forEach(it => allItems.push({ ...it, group: g.group }));
});
if (!this.query) return allItems.slice(0, 12);
const q = this.query.toLowerCase();
return allItems.filter(it =>
it.label.toLowerCase().includes(q) ||
it.key.toLowerCase().includes(q) ||
it.group.toLowerCase().includes(q)
).slice(0, 20);
},
close() { this.open = false; this.query = ''; this.selectedIndex = 0; },
moveDown() {
if (this.selectedIndex < this.filtered.length - 1) this.selectedIndex++;
},
moveUp() {
if (this.selectedIndex > 0) this.selectedIndex--;
},
execute(item) {
const shellEl = document.querySelector('[x-data*="appShell"]');
if (shellEl && shellEl._x_dataStack) {
shellEl._x_dataStack[0].navigate(item.key);
}
this.close();
},
executeSelected() {
if (this.filtered[this.selectedIndex]) {
this.execute(this.filtered[this.selectedIndex]);
}
}
};
}
function cardData(title, subtitle = '', collapsible = true) {
return {
title, subtitle, collapsible,
collapsed: false,
toggle() { if (this.collapsible) this.collapsed = !this.collapsed; }
};
}
function modalData(title = '') {
return {
title, open: false,
show() { this.open = true; },
close() { this.open = false; }
};
}
function tabsData(items, activeIndex = 0) {
return {
items,
activeIndex,
get active() { return this.items[this.activeIndex]; },
switch(idx) { this.activeIndex = idx; }
};
}
function filterBarData(fields) {
return {
fields,
values: {},
advancedOpen: false,
init() {
this.fields.forEach(f => { this.values[f.name] = f.default || ''; });
},
toggleAdvanced() { this.advancedOpen = !this.advancedOpen; },
reset() {
this.fields.forEach(f => { this.values[f.name] = f.default || ''; });
},
getQuery() {
const q = {};
Object.entries(this.values).forEach(([k, v]) => { if (v) q[k] = v; });
return q;
}
};
}
function validatedInputData(value, min, max, name, required = true) {
return {
value, min, max, name, required,
error: '',
validate() {
if (this.required && (this.value === '' || this.value === null || this.value === undefined)) {
this.error = `${this.name}不能为空`;
return false;
}
const num = parseFloat(this.value);
if (isNaN(num)) {
this.error = `${this.name}必须是数字`;
return false;
}
if (this.min !== undefined && num < this.min) {
this.error = `${this.name}不能小于 ${this.min}`;
return false;
}
if (this.max !== undefined && num > this.max) {
this.error = `${this.name}不能大于 ${this.max}`;
return false;
}
this.error = '';
return true;
}
};
}
function pathSelectorData(value = '', mode = 'save', filter = '*.*') {
return {
value, mode, filter,
async pick() {
if (!window.pywebview || !window.pywebview.api) {
Toast.warning('桌面 API 不可用', '请在 PyWebView 环境中运行');
return;
}
try {
let result;
if (this.mode === 'open') {
result = await window.pywebview.api.pick_open_path('选择文件', this.filter);
} else if (this.mode === 'folder') {
result = await window.pywebview.api.pick_folder('选择目录');
} else {
result = await window.pywebview.api.pick_save_path('保存到', this.filter);
}
if (result) this.value = result;
} catch (e) {
Toast.error('路径选择失败', e.message);
}
}
};
}
function dataTableData(columns, options = {}) {
return {
columns,
rows: [],
loading: false,
sortKey: '',
sortDir: 'asc',
page: 1,
pageSize: options.pageSize || 20,
total: 0,
get totalPages() { return Math.max(1, Math.ceil(this.total / this.pageSize)); }
,
get pagedRows() {
if (!this.rows) return [];
let sorted = [...this.rows];
if (this.sortKey) {
sorted.sort((a, b) => {
const av = a[this.sortKey], bv = b[this.sortKey];
if (typeof av === 'number' && typeof bv === 'number') {
return this.sortDir === 'asc' ? av - bv : bv - av;
}
const as = String(av || ''), bs = String(bv || '');
return this.sortDir === 'asc' ? as.localeCompare(bs) : bs.localeCompare(as);
});
}
return sorted;
},
sort(key) {
if (this.sortKey === key) {
this.sortDir = this.sortDir === 'asc' ? 'desc' : 'asc';
} else {
this.sortKey = key;
this.sortDir = 'asc';
}
},
nextPage() { if (this.page < this.totalPages) this.page++; },
prevPage() { if (this.page > 1) this.page--; },
gotoPage(p) { if (p >= 1 && p <= this.totalPages) this.page = p; },
setRows(rows, total) {
this.rows = rows || [];
this.total = total || this.rows.length;
this.page = 1;
}
};
}
function drawerData(side = 'right') {
return {
side, open: false,
show() { this.open = true; },
close() { this.open = false; }
};
}
function collapsibleGroupData(expanded = false) {
return {
expanded,
toggle() { this.expanded = !this.expanded; }
};
}
document.addEventListener('alpine:init', () => {
});
const App = {
pageFactories: {},
_loadedLibs: new Set(),
PAGE_LIB_DEPS: {
dashboard: ['chart'],
statistics: ['chart'],
history: ['chart'],
die_life: ['chart'],
business_integration: ['chart'],
ai_chat: ['marked', 'purify'],
stamping_expert: ['purify'],
terminal_design: ['purify'],
},
LIB_URLS: {
chart: '/static/js/lib/chart.min.js',
marked: '/static/js/lib/marked.min.js',
purify: '/static/js/lib/purify.min.js',
},
loadScript(url) {
return new Promise((resolve, reject) => {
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
});
},
loadPageDeps(pageKey) {
const deps = this.PAGE_LIB_DEPS[pageKey] || [];
if (deps.length === 0) return Promise.resolve();
return Promise.all(deps.map(d => this.requireLib(d)));
},
registerPage(key, factory) {
this.pageFactories[key] = factory;
},
getPageFactory(key) {
return this.pageFactories[key] || null;
},
formatNumber(num, decimals = 2) {
if (num === null || num === undefined || isNaN(num)) return '-';
const n = parseFloat(num);
return n.toLocaleString('zh-CN', { maximumFractionDigits: decimals });
},
animateNumber(el, from, to, duration = 500, decimals = 0, prefix = '', suffix = '') {
if (!el) return;
const startVal = parseFloat(from) || 0;
const endVal = parseFloat(to) || 0;
if (startVal === endVal) {
el.textContent = prefix + endVal.toLocaleString('zh-CN', { maximumFractionDigits: decimals, minimumFractionDigits: decimals }) + suffix;
return;
}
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
formatDate(date, withTime = false) {
if (!date) return '-';
const d = new Date(date);
if (isNaN(d.getTime())) return '-';
const pad = n => n.toString().padStart(2, '0');
let result = `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
if (withTime) result += ` ${pad(d.getHours())}:${pad(d.getMinutes())}:${pad(d.getSeconds())}`;
return result;
},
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
debounce(fn, delay = 300) {
let timer = null;
return function (...args) {
if (timer) clearTimeout(timer);
timer = setTimeout(() => fn.apply(this, args), delay);
};
},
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
uuid() {
return 'xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx'.replace(/[xy]/g, c => {
const r = Math.random() * 16 | 0;
return (c === 'x' ? r : (r & 0x3 | 0x8)).toString(16);
});
},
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
html = String(text).replace(/\n/g, '<br>');
}
return this.sanitizeHtml(html);
},
sanitizeHtml(html) {
if (typeof window.DOMPurify !== 'undefined') {
try {
return window.DOMPurify.sanitize(html, {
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
ADD_ATTR: ['target', 'rel'],
FORBID_TAGS: ['script', 'style', 'iframe', 'object', 'embed', 'form', 'input', 'button'],
FORBID_ATTR: ['onerror', 'onload', 'onclick', 'onmouseover', 'onfocus', 'onblur']
});
} catch (e) {
console.error('[App.sanitizeHtml] DOMPurify sanitize failed:', e);
return '';
}
}
if (html === null || html === undefined) return '';
const div = document.createElement('div');
div.textContent = String(html);
return div.innerHTML.replace(/\n/g, '<br>');
},
escapeHtml(text) {
if (text === null || text === undefined) return '';
const div = document.createElement('div');
div.textContent = String(text);
return div.innerHTML;
},
createChart(ctx, config) {
if (typeof Chart === 'undefined') {
console.error('Chart.js 未加载');
return null;
}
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
if (ds.type === 'bar' || config.type === 'bar') {
ds.borderRadius = ds.borderRadius ?? 6;
ds.borderSkipped = ds.borderSkipped || false;
}
});
}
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
const total = (ds.data || []).reduce((s, v) => s + (parseFloat(v) || 0), 0);
const fmtTotal = Number.isInteger(total) ? total.toLocaleString('zh-CN') : total.toFixed(2);
ctx.save();
ctx.textAlign = 'center';
ctx.textBaseline = 'middle';
ctx.font = 'bold 28px "Microsoft YaHei", sans-serif';
ctx.fillStyle = '#e6f0ff';
ctx.shadowColor = 'rgba(22, 119, 255, 0.5)';
ctx.shadowBlur = 12;
ctx.fillText(fmtTotal, cx, cy - 10);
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
window.addEventListener('pywebviewready', () => {
console.log('[PyWebView] 桌面 API 就绪');
});
window.addEventListener('error', (e) => {
const msg = (e.error && e.error.message) || e.message || '';
if (msg.includes('$data') || msg.includes('__x')) return;
if (msg.includes('ERR_ABORTED') || msg.includes('aborted')) return;
if (msg.includes('getContext')) return;
console.error('[全局错误]', e.error || e.message);
});
window.addEventListener('unhandledrejection', (e) => {
console.error('[未处理的 Promise]', e.reason);
});
document.addEventListener('alpine:initialized', () => {
console.log('[Alpine] 初始化完成');
window.Toast = Toast;
lucide.createIcons();
});
document.addEventListener('alpine:init', () => {
if (!window.Alpine) return;
Alpine.directive('count', (el, { expression }, { effect, evaluateLater }) => {
const getValue = evaluateLater(expression);
effect(() => {
getValue(value => {
const decimals = parseInt(el.getAttribute('x-count-decimals') || '0', 10);
const prefix = el.getAttribute('x-count-prefix') || '';
const suffix = el.getAttribute('x-count-suffix') || '';
const duration = parseInt(el.getAttribute('x-count-duration') || '500', 10);
const numVal = typeof value === 'number' ? value :
parseFloat(String(value || '').replace(/[^\d.-]/g, '')) || 0;
const oldVal = el._countCurrent;
const fromVal = (oldVal === undefined || oldVal === null) ? 0 : oldVal;
App.animateNumber(el, fromVal, numVal, duration, decimals, prefix, suffix);
el._countCurrent = numVal;
});
});
});
});
window.App = App;
window.API = API;
window.Toast = Toast;
window.PAGE_ICONS = PAGE_ICONS;
const PARAM_LABELS = {
thickness: '料厚', width: '宽度', length: '长度', perimeter: '周长',
edge_perimeter: '刃口周长', part_area: '单件面积', area: '面积',
material: '材料', material_name: '材料名称', materialKeyword: '材料关键词',
die_material: '模具材料', sheet_material: '被冲材料',
shear_strength: '抗剪强度', tensile_strength: '抗拉强度', yield_strength: '屈服强度',
material_shear: '材料抗剪', hardness: '硬度',
force: '冲压力', punch_force: '冲裁力', bending_force: '弯曲力', bend_force: '弯曲力',
drawing_force: '拉伸力', draw_force: '拉伸力', coining_force: '压印力',
flange_force: '翻边力', rib_force: '压筋力',
unload_force: '卸料力', eject_force: '推件力', total_force: '总力',
force_tonnage: '吨位', tonnage: '吨位',
bend_angle: '弯曲角度', bend_radius: '弯曲半径', bend_length: '弯曲线长',
die_opening: '下模开口', bend_type: '弯曲类型',
draw_diameter: '拉伸直径', draw_depth: '拉伸深度',
punch_area: '凸模截面积', punch_length: '凸模长度',
die_size: '凹模尺寸', die_type: '模具类型',
die_thickness: '固定板厚', pad_plate_thickness: '垫板厚',
stripper_thickness: '卸料板厚', stripper_type: '卸料类型',
stripper_height: '卸料板高', die_height: '凹模高', punch_height: '凸模高',
guide_length: '导向长度',
stroke: '行程', spring_type: '弹簧类型',
post_diameter: '导柱直径', fit_type: '配合类型', guide_clearance: '导柱间隙',
closing_height: '闭合高度',
speed: '冲压速度', lubrication: '润滑', die_life: '模具寿命',
life: '寿命', cycles: '冲次',
strip_width: '料宽', pitch: '步距', margin: '搭边', stations: '工位数',
layout_type: '排样方式', layout: '排样图', utilization: '材料利用率',
coining_area: '压印面积', coining_depth: '压印深度', coining_ratio: '压印比',
hole_diameter: '预制孔径', flange_height: '翻边高度',
rib_width: '筋宽', rib_length: '筋长', rib_height: '筋高',
rib_section_area: '截面积', height_ratio: '高度比', form_factor: '形状系数',
safety_factor: '安全系数',
voltage: '电压', current: '电流', terminal_type: '端子类型',
process_route: '工艺路线', bend_count: '弯曲次数',
springback: '回弹量', springback_angle: '回弹角',
unfolded_length: '展开长度', unfold_length: '展开长度',
weight: '重量', material_cost: '材料费', total_cost: '总成本',
stress: '应力', strain: '应变',
power: '功率', torque: '扭矩',
center: '压力中心', center_x: '中心X', center_y: '中心Y',
expression: '表达式', t: '参数',
main_result: '主结果', main_label: '项目', main_unit: '单位',
formula: '计算公式', safety_status: '安全状态',
product_type: '产品类型', complexity: '复杂度', quantity: '数量',
vendor: '厂商', api_version: 'API版本', endpoint: '接口端点',
integration_type: '集成类型',
path: '文件路径', file_path: '文件路径', output_path: '输出路径',
command: 'CAD命令', ok: '状态', punch: '凸模', die: '凹模',
clearance: '间隙', layout_stage: '设计阶段', tools: '工具列表',
};
const SMART_THICKNESS = [0.3, 0.5, 0.8, 1.0, 1.5, 2.0, 3.0];
const SMART_ANGLES = [30, 45, 60, 90, 120, 135];
const SMART_STATIONS = [4, 6, 8, 10, 12, 16];
const SMART_STROKES = [5, 10, 20, 50, 100];
const SMART_HARDNESS = [55, 58, 60, 62, 64];
const SMART_PITCH = [8, 12, 16, 20, 30, 40];
const SMART_STRIP_WIDTH = [16, 20, 24, 32, 40, 60];
const SMART_LUBRICATION = [
{ value: 'none',     label: '无润滑',   icon: 'circle-off', desc: '干摩擦 · 磨损大' },
{ value: 'light',    label: '轻度润滑', icon: 'droplet',    desc: '微量油膜' },
{ value: 'standard', label: '标准润滑', icon: 'droplets',   desc: '常规冲压油' },
{ value: 'good',     label: '良好润滑', icon: 'waves',      desc: '循环润滑系统' }
];
const SMART_LAYOUT_TYPES = [
{ value: 'single',   label: '单排',   icon: 'align-vertical-justify-center', desc: '一行一列 · 利用率中等' },
{ value: 'double',   label: '双排',   icon: 'columns-2',                     desc: '两列并行 · 利用率高' },
{ value: 'opposite', label: '对排',   icon: 'flip-horizontal-2',             desc: '头尾相对 · 节省料宽' },
{ value: 'cross',    label: '交叉排', icon: 'grid-3x3',                      desc: '交错排布 · 最高利用' }
];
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
const SMART_SCENES = {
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
progressive_die: [
{ key: 'auto_terminal', label: '汽车端子',   icon: 'cable',        desc: '0.8mm C5191 / 步距 20mm / 8 工位',  params: { thickness: 0.8, strip_width: 32, pitch: 20, layout_type: 'single', margin: 1.5, stations: 8,  material: 'C5191', shear_strength: 380 } },
{ key: 'connector',     label: '连接器',     icon: 'plug',         desc: '0.5mm C2680 / 步距 12mm / 12 工位', params: { thickness: 0.5, strip_width: 24, pitch: 12, layout_type: 'double', margin: 1.0, stations: 12, material: 'C2680', shear_strength: 350 } },
{ key: 'appliance',     label: '家电支架',   icon: 'frame',        desc: '1.0mm SPCC / 步距 40mm / 6 工位',   params: { thickness: 1.0, strip_width: 60, pitch: 40, layout_type: 'single', margin: 2.0, stations: 6,  material: 'SPCC',  shear_strength: 320 } },
{ key: 'high_speed',    label: '高速冲压',   icon: 'zap',          desc: '0.3mm SUS304 / 步距 8mm / 16 工位', params: { thickness: 0.3, strip_width: 20, pitch: 8,  layout_type: 'double', margin: 1.0, stations: 16, material: 'SUS304', shear_strength: 520 } }
],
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
die_life: [
{ key: 'skd11_std',  label: 'SKD11 标准工况', icon: 'shield',         desc: 'SKD11 / SPCC 1.0mm / 30 spm / 标准润滑',  params: { die_material: 'SKD11', sheet_material: 'SPCC',   thickness: 1.0, speed: 30,  die_type: 'blanking', hardness: 60, lubrication: 'standard' } },
{ key: 'dc53_high',  label: 'DC53 高寿命',    icon: 'shield-check',   desc: 'DC53 / SUS304 0.8mm / 60 spm / 良好润滑', params: { die_material: 'DC53',  sheet_material: 'SUS304', thickness: 0.8, speed: 60,  die_type: 'blanking', hardness: 63, lubrication: 'good' } },
{ key: 'yg15_mass',  label: 'YG15 大批量',    icon: 'gem',            desc: 'YG15 / SUS304 0.5mm / 120 spm / 良好润滑', params: { die_material: 'YG15',  sheet_material: 'SUS304', thickness: 0.5, speed: 120, die_type: 'blanking', hardness: 80, lubrication: 'good' } },
{ key: 'harsh',      label: '恶劣工况',       icon: 'alert-triangle', desc: 'SKD11 / 厚板 2.0mm / 20 spm / 无润滑',   params: { die_material: 'SKD11', sheet_material: 'Q235',   thickness: 2.0, speed: 20,  die_type: 'blanking', hardness: 58, lubrication: 'none' } }
]
};
const SmartPresets = {
_materialsCache: null,
_materialsGrouped: null,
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
_groupMaterials(list) {
const groups = {};
const order = [];
list.forEach(m => {
const cat = m.category || m.type || '其他';
if (!groups[cat]) { groups[cat] = []; order.push(cat); }
groups[cat].push(m);
});
groups.__order = order;
return groups;
},
findMaterial(name) {
if (!this._materialsCache || !name) return null;
return this._materialsCache.find(m => (m.name || m.code) === name) || null;
},
applyScene(scene, params) {
const next = { ...params };
if (scene && scene.params) {
Object.entries(scene.params).forEach(([k, v]) => { next[k] = String(v); });
}
return next;
},
getScenes(page, calcType) {
const pageScenes = SMART_SCENES[page];
if (!pageScenes) return [];
if (Array.isArray(pageScenes)) return pageScenes;
return pageScenes[calcType] || [];
},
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
record(pageKey, params, calcType = '', meta = {}) {
if (!pageKey || !params) return;
const data = this._load();
const bk = this._bucketKey(pageKey, calcType);
const list = data[bk] || [];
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
recent(pageKey, calcType = '', limit = 5) {
const data = this._load();
const bk = this._bucketKey(pageKey, calcType);
return (data[bk] || []).slice(0, limit);
},
clear(pageKey, calcType = '') {
const data = this._load();
const bk = this._bucketKey(pageKey, calcType);
delete data[bk];
this._save(data);
},
formatTime(ts) {
if (!ts) return '';
const diff = Date.now() - ts;
if (diff < 60000) return '刚刚';
if (diff < 3600000) return Math.floor(diff / 60000) + ' 分钟前';
if (diff < 86400000) return Math.floor(diff / 3600000) + ' 小时前';
const d = new Date(ts);
return `${d.getMonth() + 1}/${d.getDate()} ${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}`;
},
summarize(params) {
if (!params) return '';
const entries = Object.entries(params).filter(([, v]) => v !== '' && v !== null && v !== undefined);
return entries.slice(0, 3).map(([k, v]) => `${this._labelOf(k)}=${v}`).join(' · ');
},
_labelOf(key) {
const k = String(key);
return (typeof PARAM_LABELS !== 'undefined' && PARAM_LABELS[k]) || k;
}
};
const SmartSuggest = {
_cache: {},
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
const SceneBarHelper = {
apply(pageKey, scene, currentParams, calcType = '') {
const merged = SmartPresets.applyScene(scene, currentParams);
SmartHistory.record(pageKey, merged, calcType, { source: 'scene', sceneKey: scene.key });
return merged;
}
};
const SmartAIButton = {
async open(pageKey, params = {}, calcType = '', question = '') {
const context = {
pageKey,
pageTitle: (window.PAGE_NAMES && window.PAGE_NAMES[pageKey]) || pageKey,
calcType,
params,
ts: Date.now()
};
sessionStorage.setItem('ai_chat_context', JSON.stringify(context));
if (window.App && typeof App.navigate === 'function') {
App.navigate('ai_chat');
} else {
location.hash = '#/ai_chat';
}
if (question) {
sessionStorage.setItem('ai_chat_pending_question', question);
}
},
applySuggestion(pageKey, suggestedParams) {
window.dispatchEvent(new CustomEvent('smart-ai-apply', {
detail: { pageKey, params: suggestedParams }
}));
}
};
SMART_SCENES.terminal_design = [
{ key: 'faston',        label: 'FASTON 快接端子', icon: 'plug',              desc: '0.8mm C5191 / 4.8mm 插片', params: { terminal_type: 'faston', material: 'C5191', thickness: 0.8, width: 12, bend_count: 2, voltage: 600, current: 15 } },
{ key: 'cold_press',    label: '冷压端子',       icon: 'link',              desc: '0.6mm C2680 / 压接式',     params: { terminal_type: 'cold_press', material: 'C2680', thickness: 0.6, width: 8,  bend_count: 1, voltage: 300, current: 10 } },
{ key: 'spring_contact',label: '弹片接触端子',   icon: 'zap',               desc: '0.5mm SUS301 / 弹片式',    params: { terminal_type: 'spring_contact', material: 'SUS301', thickness: 0.5, width: 6,  bend_count: 3, voltage: 50,  current: 3 } },
{ key: 'pcb_pin',       label: 'PCB 焊接端子',   icon: 'circuit-board',     desc: '0.4mm C2680 / 插板焊接',   params: { terminal_type: 'pcb_pin', material: 'C2680', thickness: 0.4, width: 5,  bend_count: 1, voltage: 100, current: 5 } },
{ key: 'auto_terminal', label: '汽车电源端子',   icon: 'cable',             desc: '0.8mm C5191 / 大电流',     params: { terminal_type: 'auto_terminal', material: 'C5191', thickness: 0.8, width: 15, bend_count: 2, voltage: 12,  current: 30 } },
{ key: 'faston_locked',   label: '带锁插簧端子',   icon: 'lock',            desc: '0.6mm C5191 / 防脱落 / 电机专用',    params: { terminal_type: 'faston_locked',   material: 'C5191',   thickness: 0.6, width: 6.3,  bend_count: 3, voltage: 250, current: 16 } },
{ key: 'high_temp',       label: '耐高温端子',     icon: 'flame',           desc: '0.5mm SUS301 / 200℃ / 发热盘',       params: { terminal_type: 'faston_high_temp', material: 'SUS301', thickness: 0.5, width: 6.3,  bend_count: 2, voltage: 250, current: 10 } },
{ key: 'pin_header',      label: 'PCB 排针端子',   icon: 'grid-3x3',        desc: '0.3mm C5191 / 2.54mm 间距 / 多Pin',  params: { terminal_type: 'pin_header',      material: 'C5191',   thickness: 0.3, width: 2.54, bend_count: 0, voltage: 50,  current: 3 } },
{ key: 'waterproof',      label: '防水连接器',     icon: 'droplet',         desc: '0.5mm C5191 / IP67 / 净水器',        params: { terminal_type: 'waterproof_connector', material: 'C5191', thickness: 0.5, width: 8, bend_count: 1, voltage: 24, current: 5 } },
{ key: 'thermostat',      label: '温控器端子',     icon: 'thermometer',     desc: '0.3mm C17200 / 180℃ / 双金属',       params: { terminal_type: 'thermostat_terminal', material: 'C17200', thickness: 0.3, width: 6.3, bend_count: 4, voltage: 250, current: 16 } },
{ key: 'safety_ground',   label: '安规接地端子',   icon: 'shield-check',    desc: '0.8mm H62 / ≤0.1Ω / GB4706.1',       params: { terminal_type: 'safety_ground_terminal', material: 'H62', thickness: 0.8, width: 10, bend_count: 1, voltage: 250, current: 25 } },
{ key: 'motor_vibration', label: '电机抗震端子',   icon: 'vibrate',         desc: '0.6mm C5191 / 带锁 / 10G抗振',       params: { terminal_type: 'motor_vibration_terminal', material: 'C5191', thickness: 0.6, width: 4.8, bend_count: 2, voltage: 250, current: 10 } }
];
const SMART_TERMINAL_TYPES = [
{ value: 'faston',         label: 'FASTON 快接',  icon: 'plug',          desc: '4.8/6.3mm 插片 · 家电/汽车' },
{ value: 'cold_press',     label: '冷压端子',    icon: 'link',          desc: '压接式 · 线束连接' },
{ value: 'spring_contact', label: '弹片接触',    icon: 'zap',           desc: '弹性接触 · 连接器' },
{ value: 'pcb_pin',        label: 'PCB 焊接',    icon: 'circuit-board', desc: '插件焊接 · 电路板' },
{ value: 'auto_terminal',  label: '汽车电源',    icon: 'cable',         desc: '大电流 · 整车线束' },
{ value: 'faston_locked',         label: '带锁插簧',   icon: 'lock',            desc: '防脱落 · 电机/震动家电' },
{ value: 'faston_high_temp',      label: '耐高温端子', icon: 'flame',           desc: '200℃ · 发热盘/温控器' },
{ value: 'pin_header',            label: 'PCB 排针',   icon: 'grid-3x3',        desc: '2.54mm 间距 · 多Pin' },
{ value: 'waterproof_connector',  label: '防水连接器', icon: 'droplet',         desc: 'IP67 · 加湿器/净水器' },
{ value: 'thermostat_terminal',   label: '温控器端子', icon: 'thermometer',     desc: '180℃ · 双金属/温控' },
{ value: 'safety_ground_terminal',label: '安规接地',   icon: 'shield-check',    desc: '≤0.1Ω · GB4706.1 合规' },
{ value: 'motor_vibration_terminal', label: '电机抗震', icon: 'vibrate',       desc: '带锁 · 10G 抗振' }
];
const SMART_PROCESS_ROUTES = [
{ value: 'automatic', label: '连绕量产', icon: 'fast-forward',  desc: '全自动端子机 · 横带连带 · 300~800冲次/分' },
{ value: 'manual',    label: '散粒手工', icon: 'hand',          desc: '半自动压接 · 小批量/售后 · 30~60次/分' },
{ value: 'solder',    label: '焊板式',   icon: 'circuit-board', desc: 'PCB焊接 · 板端对线束 · SMT线体节拍' },
{ value: 'inline',    label: '对插组装', icon: 'plug-zap',      desc: '线束公母对插 · 内部线束中转 · 30~60次/分' }
];
SMART_SCENES.quotation = [
{ key: 'auto_terminal',  label: '汽车端子报价', icon: 'cable',       desc: 'C5191 / 0.8mm / 50万件/月', params: { product_type: 'auto_terminal',  material: 'C5191', thickness: 0.8, weight: 0.003, quantity: 500000, complexity: 'medium' } },
{ key: 'connector',      label: '连接器报价',   icon: 'plug',        desc: 'C2680 / 0.5mm / 100万件/月', params: { product_type: 'connector',      material: 'C2680', thickness: 0.5, weight: 0.001, quantity: 1000000, complexity: 'high' } },
{ key: 'appliance',      label: '家电支架报价', icon: 'frame',       desc: 'SPCC / 1.0mm / 10万件/月',   params: { product_type: 'appliance',      material: 'SPCC',  thickness: 1.0, weight: 0.050, quantity: 100000, complexity: 'low' } },
{ key: 'precision_part', label: '精密件报价',   icon: 'crosshair',   desc: 'SUS304 / 0.3mm / 30万件/月', params: { product_type: 'precision_part', material: 'SUS304', thickness: 0.3, weight: 0.002, quantity: 300000, complexity: 'high' } }
];
const SMART_QUOTE_COMPLEXITY = [
{ value: 'low',    label: '简单件', icon: 'circle',       desc: '单工序 · 1-3 工位 · 公差 ±0.05' },
{ value: 'medium', label: '中等件', icon: 'circle-dot',   desc: '复合模 · 4-8 工位 · 公差 ±0.03' },
{ value: 'high',   label: '复杂件', icon: 'target',       desc: '级进模 · 8+ 工位 · 公差 ±0.01' }
];
SMART_SCENES.project = [
{ key: 'auto_terminal',  label: '汽车端子项目', icon: 'cable',           desc: '50万件/月 · 6个月 · 级进模', params: { product_type: 'auto_terminal',  estimated_duration: 180, complexity: 'medium', team_size: 4 } },
{ key: 'connector',      label: '连接器项目',   icon: 'plug',            desc: '100万件/月 · 4个月 · 级进模', params: { product_type: 'connector',      estimated_duration: 120, complexity: 'high',   team_size: 5 } },
{ key: 'appliance',      label: '家电支架项目', icon: 'frame',           desc: '10万件/月 · 3个月 · 复合模',  params: { product_type: 'appliance',      estimated_duration: 90,  complexity: 'low',    team_size: 3 } },
{ key: 'precision_part', label: '精密件项目',   icon: 'crosshair',       desc: '30万件/月 · 5个月 · 级进模',  params: { product_type: 'precision_part', estimated_duration: 150, complexity: 'high',   team_size: 5 } }
];
const SMART_PROJECT_STATUS = [
{ value: 'planning',   label: '规划中', icon: 'clipboard',    desc: '需求确认 · 方案设计' },
{ value: 'in_progress',label: '进行中', icon: 'loader',       desc: '设计/制造/调试中' },
{ value: 'testing',    label: '测试中', icon: 'flask-conical',desc: '试模/样件验证' },
{ value: 'completed',  label: '已完成', icon: 'check-circle', desc: '交付/验收完成' },
{ value: 'on_hold',    label: '暂停',   icon: 'pause-circle', desc: '暂停等待资源' }
];
SMART_SCENES.business_integration = [
{ key: 'kingdee',  label: '金蝶 ERP',  icon: 'database',   desc: '金蝶 K3 Cloud · 物料/订单同步', params: { integration_type: 'erp', vendor: 'kingdee',  api_version: 'K3_Cloud' } },
{ key: 'sap',      label: 'SAP ERP',   icon: 'server',     desc: 'SAP S/4HANA · 工单/库存同步',   params: { integration_type: 'erp', vendor: 'sap',       api_version: 'S4HANA' } },
{ key: 'mes_local',label: '本地 MES',  icon: 'factory',    desc: '车间制造执行 · 工序/质检',     params: { integration_type: 'mes', vendor: 'local',     api_version: '1.0' } },
{ key: 'wms',      label: 'WMS 仓储',  icon: 'warehouse',  desc: '仓储管理 · 入库/出库/盘点',     params: { integration_type: 'wms', vendor: 'local',     api_version: '1.0' } }
];
const SMART_INTEGRATION_TYPES = [
{ value: 'erp', label: 'ERP 系统', icon: 'database',  desc: '企业资源计划 · 订单/物料/工单' },
{ value: 'mes', label: 'MES 系统', icon: 'factory',   desc: '制造执行 · 工序/质检/设备' },
{ value: 'wms', label: 'WMS 系统', icon: 'warehouse', desc: '仓储管理 · 出入库/盘点' },
{ value: 'crm', label: 'CRM 系统', icon: 'users',     desc: '客户关系 · 客户/商机/合同' }
];
SMART_SCENES.export_center = [
{ key: 'calc_history',  label: '计算历史导出', icon: 'file-text',   desc: '近 30 天计算记录 · Excel', params: { export_type: 'calc_history',  format: 'xlsx', date_range: 30 } },
{ key: 'quotation_all', label: '报价单导出',   icon: 'receipt',    desc: '全部报价单 · PDF 批量',    params: { export_type: 'quotation',     format: 'pdf',  status: 'all' } },
{ key: 'project_report',label: '项目报告导出', icon: 'folder',     desc: '项目进度 · Word 周报',     params: { export_type: 'project',       format: 'docx', report_type: 'weekly' } },
{ key: 'material_list', label: '材料清单导出', icon: 'package',    desc: '材料库全量 · Excel',       params: { export_type: 'material',      format: 'xlsx', scope: 'all' } }
];
SMART_SCENES.backup = [
{ key: 'full',     label: '全量备份', icon: 'database',     desc: '数据库 + 配置 + 图纸 + 日志', params: { backup_type: 'full',     include_logs: true,  include_drawings: true } },
{ key: 'db_only',  label: '仅数据库', icon: 'hard-drive',   desc: '仅 calculation_history.db',   params: { backup_type: 'db_only',  include_logs: false, include_drawings: false } },
{ key: 'config',   label: '配置备份', icon: 'settings-2',   desc: 'config.json + ai_prompts',    params: { backup_type: 'config',   include_logs: false, include_drawings: false } }
];
const SMART_NOTIFICATION_LEVELS = [
{ value: 'urgent', label: '紧急', icon: 'alert-octagon', desc: '系统错误 · 立即处理', color: 'danger' },
{ value: 'warning',label: '警告', icon: 'alert-triangle',desc: '异常预警 · 当日处理', color: 'warning' },
{ value: 'info',   label: '通知', icon: 'info',          desc: '业务消息 · 知晓即可', color: 'info' },
{ value: 'success',label: '成功', icon: 'check-circle',  desc: '操作完成 · 自动归档', color: 'success' }
];
const SMART_ROLE_TEMPLATES = [
{ value: 'admin',        label: '管理员',   icon: 'shield-check', desc: '全部权限 · 系统配置/用户管理' },
{ value: 'designer',     label: '设计工程师', icon: 'pen-tool',    desc: '设计核心 · 计算/绘图/AI' },
{ value: 'project_mgr',  label: '项目经理', icon: 'folder-kanban',desc: '业务管理 · 报价/项目/统计' },
{ value: 'viewer',       label: '只读用户', icon: 'eye',          desc: '查看权限 · 不可修改' }
];
const SMART_3D_VIEWS = [
{ value: 'iso',     label: '等轴测',   icon: 'box',           desc: '默认三维视角' },
{ value: 'top',     label: '俯视',     icon: 'square',        desc: '从上方俯瞰' },
{ value: 'front',   label: '前视',     icon: 'rectangle-horizontal', desc: '正面视图' },
{ value: 'section', label: '剖面',     icon: 'layers',        desc: '剖面透视' },
{ value: 'explode', label: '爆炸图',   icon: 'grid-3x3',      desc: '零件分解' }
];
const SMART_HEALTH_FIXES = [
{ issue: 'database_locked', label: '数据库锁定', fix: '清理 WAL/SHM 文件', icon: 'database' },
{ issue: 'disk_full',       label: '磁盘空间不足', fix: '清理日志与备份', icon: 'hard-drive' },
{ issue: 'ai_unconfigured', label: 'AI 未配置',   fix: '一键配置默认 LLM', icon: 'sparkles' },
{ issue: 'log_bloat',       label: '日志过大',   fix: '归档并压缩旧日志', icon: 'file-text' }
];
SMART_SCENES.material = [
{ key: 'auto_terminal',  label: '汽车端子',   icon: 'cable',       desc: 'C5191 磷青铜 · 高强度导电',     params: { application: 'auto_terminal',  category: '铜合金',    thickness: 0.8 } },
{ key: 'connector',      label: '连接器',     icon: 'plug',        desc: 'C2680 黄铜 · 易成形高产',       params: { application: 'connector',      category: '铜合金',    thickness: 0.5 } },
{ key: 'appliance',      label: '家电支架',   icon: 'frame',       desc: 'SPCC 冷轧钢 · 成本优先',        params: { application: 'appliance',      category: '碳钢',     thickness: 1.0 } },
{ key: 'precision_part', label: '精密件',     icon: 'crosshair',   desc: 'SUS304 不锈钢 · 高稳定性',      params: { application: 'precision_part', category: '不锈钢', thickness: 0.3 } }
];
const SMART_MATERIAL_APPLICATIONS = [
{ value: 'auto_terminal',  label: '汽车端子',   icon: 'cable',     desc: '高强度+良好导电 · 50-100万件/月' },
{ value: 'connector',      label: '连接器',     icon: 'plug',      desc: '易成形+高插拔寿命 · 100万件/月以上' },
{ value: 'appliance',      label: '家电支架',   icon: 'frame',     desc: '通用结构+成本最低 · 10万件/月' },
{ value: 'precision_part', label: '精密件',     icon: 'crosshair', desc: '高稳定性+耐腐蚀 · 30万件/月' }
];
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
SMART_SCENES.drawing_management = [
{ key: 'auto_terminal',  label: '汽车端子图纸', icon: 'cable',     desc: '0.8mm C5191 · 级进模排样',     params: { category: 'terminal',  material: 'C5191', thickness: 0.8 } },
{ key: 'connector',      label: '连接器图纸',   icon: 'plug',      desc: '0.5mm C2680 · 高产多工位',     params: { category: 'terminal',  material: 'C2680', thickness: 0.5 } },
{ key: 'appliance',      label: '家电支架图纸', icon: 'frame',     desc: '1.0mm SPCC · 复合模',          params: { category: 'punch',     material: 'SPCC',  thickness: 1.0 } },
{ key: 'bending_part',   label: '弯曲件图纸',   icon: 'git-commit-horizontal', desc: 'V/U/W 弯曲 · 多步成形', params: { category: 'bending' } },
{ key: 'forming_part',   label: '成形件图纸',   icon: 'box',       desc: '拉伸/翻边/压筋',               params: { category: 'forming' } },
{ key: 'assembly',       label: '装配图',       icon: 'puzzle',    desc: '模具装配 · BOM 清单',          params: { category: 'assembly' } }
];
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
SMART_SCENES.cad_tools = [
{ key: 'blanking_design', label: '冲裁模设计',   icon: 'scissors',  desc: '凸凹模/冲头/漏料孔',     params: { stage: 'blanking',  tools: ['punch_designer', 'die_clearance', 'strip_layout'] } },
{ key: 'bending_design',  label: '弯曲模设计',   icon: 'git-commit-horizontal', desc: '弯曲半径/回弹补偿', params: { stage: 'bending',   tools: ['bend_compensate', 'k_factor_calc'] } },
{ key: 'progressive',     label: '级进模排样',   icon: 'layers',    desc: '条料排样/工位分配',       params: { stage: 'layout',    tools: ['strip_layout', 'station_planner', 'utilization_calc'] } },
{ key: 'assembly_check',  label: '装配检查',     icon: 'puzzle',    desc: '干涉检查/BOM 校对',       params: { stage: 'assembly',  tools: ['interference_check', 'bom_export'] } }
];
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
SMART_SCENES.mold_3d = [
{ key: 'progressive_demo', label: '级进模演示',   icon: 'layers',    desc: '8 工位级进模 · 含送料/冲裁/弯曲', params: { mold_type: 'progressive', stations: 8,  view: 'iso' } },
{ key: 'compound_demo',    label: '复合模演示',   icon: 'box',       desc: '冲裁+弯曲一体 · 单工序',          params: { mold_type: 'compound',  stations: 1,  view: 'iso' } },
{ key: 'drawing_demo',     label: '拉伸模演示',   icon: 'arrow-down-to-line', desc: '圆筒拉伸 · 三步成形',     params: { mold_type: 'drawing',   stations: 3,  view: 'section' } },
{ key: 'assembly_explode', label: '装配爆炸图',   icon: 'grid-3x3',  desc: '全零件分解 · BOM 联动',           params: { mold_type: 'assembly', view: 'explode' } }
];
const SMART_EXPORT_PRESETS = [
{ value: 'calc_history_excel',  label: '计算历史 Excel', icon: 'file-text',   desc: '近 30 天 · 含参数/结果/时间',     params: { type: 'calc_history',  format: 'xlsx', days: 30 } },
{ value: 'quotation_pdf_batch', label: '报价单 PDF 批量', icon: 'receipt',    desc: '全部待审批报价 · 批量生成 PDF',  params: { type: 'quotation',     format: 'pdf',  status: 'pending' } },
{ value: 'project_report_docx', label: '项目周报 Word',   icon: 'folder',     desc: '本周项目进度 · 含图表',           params: { type: 'project',       format: 'docx', period: 'weekly' } },
{ value: 'material_list_xlsx',  label: '材料清单 Excel',  icon: 'package',    desc: '全量材料库 · 含力学性能',         params: { type: 'material',      format: 'xlsx', scope: 'all' } },
{ value: 'drawing_archive_zip', label: '图纸归档 ZIP',    icon: 'file-archive', desc: '全部图纸 + 版本历史',            params: { type: 'drawing',       format: 'zip',  scope: 'all' } }
];
const SMART_NOTIFICATION_ACTIONS = [
{ value: 'acknowledge', label: '已知悉',   icon: 'check',         desc: '标记已读,无需进一步操作' },
{ value: 'defer',       label: '稍后处理', icon: 'clock',         desc: '延后 2 小时再次提醒' },
{ value: 'assign',      label: '指派他人', icon: 'user-plus',     desc: '转交给团队成员处理' },
{ value: 'resolve',     label: '立即解决', icon: 'check-circle',  desc: '跳转到详情页处理' }
];
const SMART_PERMISSION_WIZARD = [
{ step: 1, label: '选择角色模板',   icon: 'shield-check',  desc: '从预设角色中选择基础权限' },
{ step: 2, label: '调整模块权限',   icon: 'sliders',       desc: '按需开启/关闭模块访问' },
{ step: 3, label: '设置数据范围',   icon: 'database',      desc: '限定可见项目/客户范围' },
{ step: 4, label: '确认并应用',     icon: 'check-circle',  desc: '预览权限摘要并保存' }
];
const SMART_BACKUP_STRATEGIES = [
{ value: 'daily_full',    label: '每日全量',   icon: 'database',     desc: '每天凌晨自动全量备份 · 占用空间大' },
{ value: 'weekly_inc',    label: '每周增量',   icon: 'layers',       desc: '每周全量+每日增量 · 推荐',         recommended: true },
{ value: 'manual',        label: '手动备份',   icon: 'hand',         desc: '仅手动触发 · 适合数据量小' },
{ value: 'cloud_sync',    label: '云同步',     icon: 'cloud',        desc: '实时同步到云存储 · 需配置' }
];
const SMART_HELP_CATEGORIES = [
{ value: 'getting_started', label: '快速上手',   icon: 'rocket',       desc: '安装/登录/首次使用' },
{ value: 'calculation',     label: '计算功能',   icon: 'calculator',   desc: '冲压力/弯曲/展开等' },
{ value: 'mold_design',     label: '模具设计',   icon: 'box',          desc: '级进模/复合模/模具钢' },
{ value: 'quotation',       label: '报价管理',   icon: 'receipt',      desc: '客户/报价单/成本' },
{ value: 'ai_assistant',    label: 'AI 助手',    icon: 'sparkles',     desc: 'AI 聊天/审图/选材' },
{ value: 'troubleshooting', label: '故障排查',   icon: 'wrench',       desc: '常见错误/性能问题' }
];
const SMART_SETUP_WIZARD = [
{ step: 1, label: '基本配置',     icon: 'settings-2',  desc: '工作目录/语言/主题' },
{ step: 2, label: '数据库配置',   icon: 'database',    desc: '数据库位置/备份策略' },
{ step: 3, label: 'AI 配置',      icon: 'sparkles',    desc: 'LLM 提供商/API Key' },
{ step: 4, label: '集成配置',     icon: 'plug',        desc: 'ERP/MES/CAD 集成' },
{ step: 5, label: '完成',         icon: 'check-circle', desc: '保存并开始使用' }
];
const SMART_LLM_RECOMMENDATIONS = [
{ value: 'deepseek', label: 'DeepSeek',  icon: 'sparkles', desc: '性价比之王 · 中文表现优秀 · 推荐首选', recommended: true,  cost: '低', speed: '快' },
{ value: 'qwen',     label: '通义千问',   icon: 'sparkles', desc: '阿里开源 · 多模态支持 · 工业领域优化',  recommended: false, cost: '中', speed: '中' },
{ value: 'gpt4o',    label: 'GPT-4o',    icon: 'sparkles', desc: 'OpenAI · 综合能力最强 · 价格较高',      recommended: false, cost: '高', speed: '中' },
{ value: 'glm',      label: '智谱 GLM',   icon: 'sparkles', desc: '国产开源 · 可本地部署 · 数据安全',      recommended: false, cost: '低', speed: '快' }
];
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