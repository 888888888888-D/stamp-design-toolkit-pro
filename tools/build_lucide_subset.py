# -*- coding: utf-8 -*-
"""构建精简版 lucide.min.js 子集

扫描 web/ 下所有 HTML/JS 中实际使用的 data-lucide 图标名，
从 unpkg 拉取对应 SVG，生成仅含所需图标的最小 lucide 兼容包。

支持三种扫描方式（任务四增强）：
  1. 静态硬编码：``data-lucide="xxx"``（HTML）
  2. Alpine 动态绑定：``:data-lucide="cond ? 'a' : 'b'"`` / ``:data-lucide="item.icon || 'fallback'"``
  3. JS 字符串字面量：``icon: 'xxx'`` / ``'icon-name'``（PAGE_ICONS / TOOLBOX_ICONS / SMART_SCENES 等）
  4. 内置兜底图标：circle / folder / calculator 等常见 fallback

使用方式：
    python tools/build_lucide_subset.py              # 扫描 + 下载 + 生成
    python tools/build_lucide_subset.py --dry-run    # 仅扫描，不下载，输出图标清单
    python tools/build_lucide_subset.py --no-fetch    # 扫描 + 用已下载缓存生成

输出：
    web/static/js/lib/lucide.min.js           (精简版，覆盖原文件)
    web/static/js/lib/lucide.min.js.full.bak  (原全量包备份，首次运行时生成)
    web/static/icons-manifest.json            (图标清单：名称 + 来源位置)
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

try:
    import httpx
except ImportError:
    print("ERROR: httpx 未安装，请先 pip install httpx", file=sys.stderr)
    sys.exit(1)

# 项目根目录
ROOT = Path(__file__).resolve().parent.parent
WEB_DIR = ROOT / "web"
LUCIDE_PATH = WEB_DIR / "static" / "js" / "lib" / "lucide.min.js"
BACKUP_PATH = WEB_DIR / "static" / "js" / "lib" / "lucide.min.js.full.bak"
MANIFEST_PATH = WEB_DIR / "icons-manifest.json"
CACHE_DIR = ROOT / ".cache" / "lucide-svg"

LUCIDE_VERSION = "1.25.0"
SVG_URL_TMPL = f"https://unpkg.com/lucide-static@{LUCIDE_VERSION}/icons/{{}}.svg"

# 提取 data-lucide="name" 中的 name（静态硬编码）
ICON_RE = re.compile(r'data-lucide="([a-z][a-z0-9-]*)"')

# 提取 Alpine 动态绑定 :data-lucide="expr" 整个表达式（用于后续在其内扫描字面量）
ALPINE_BINDING_RE = re.compile(r':data-lucide\s*=\s*"([^"]*)"')

# 提取 JS 中 `icon: 'xxx'` / `icon: "xxx"` 形式（SMART_LUBRICATION/SMART_SCENES 等对象数组）
ICON_FIELD_RE = re.compile(r"""\bicon\s*:\s*['"]([a-z][a-z0-9-]*)['"]""")

# 提取字符串字面量中符合 lucide 命名规则的值
# 仅在特定上下文（Alpine 绑定表达式、*ICONS* 常量定义块）内使用，避免 CSS 类名误报
LITERAL_ICON_RE = re.compile(r"""['"]([a-z][a-z0-9]*(?:-[a-z0-9]+)+)['"]""")

# 识别 `const NAME_ICONS = {` 形式的常量定义起点（命名包含 ICONS 或 _ICON）
# 后续从此处扫描到匹配的 `}` 内的所有字符串字面量
CONST_ICONS_BLOCK_START_RE = re.compile(
    r'(?:const|var|let)\s+(\w*(?:ICONS?|_ICON)\w*)\s*=\s*\{',
    re.IGNORECASE,
)

# 默认兜底图标：所有 `:data-lucide="xxx || 'fallback'"` 表达式中可能用到的默认值
# 这些是项目代码中作为 fallback 出现的图标，必须包含
DEFAULT_FALLBACK_ICONS = {
    "circle",        # :data-lucide="item.icon || 'circle'"
    "folder",        # :data-lucide="group.icon || 'folder'"
    "calculator",    # toolIcon(key) 返回 fallback
    "file-question", # _loadPage 失败时的兜底图标（components.js _loadPage catch 块）
}

# 文件扫描范围白名单（不扫描 lib/ 下的第三方库源码本身）
SCAN_GLOBS = ("*.html", "*.htm", "*.js", "*.js.template")
SCAN_EXCLUDE_DIRS = {".cache", "node_modules", "lib"}  # 相对 web/ 的子目录排除


def _should_skip(path: Path) -> bool:
    """是否跳过此文件（第三方库源码本身不扫描）"""
    try:
        rel = path.relative_to(WEB_DIR)
    except ValueError:
        return True
    parts = rel.parts
    # 跳过 web/static/js/lib/ 目录下的所有文件
    if len(parts) >= 4 and parts[0] == "static" and parts[1] == "js" and parts[2] == "lib":
        return True
    return False


def _add_source(sources: dict[str, set[str]], name: str, source_loc: str) -> None:
    """添加图标来源记录（去重）"""
    sources[name].add(source_loc)


def _scan_alpine_binding_literal(expr: str, sources: dict[str, set[str]],
                                source_loc: str) -> None:
    """扫描 Alpine :data-lucide="expr" 表达式中的所有字符串字面量

    覆盖场景：
      - ``item.icon || 'circle'``：提取 'circle' 作为 fallback
      - ``cond ? 'a' : 'b'``：提取 'a' 和 'b'
      - ``sc.icon``：仅能动态访问，无法静态提取
      - ``t.icon``：同上
    """
    for m in LITERAL_ICON_RE.finditer(expr):
        name = m.group(1)
        if 3 <= len(name) <= 40:
            _add_source(sources, name, source_loc)


def _scan_icons_block(content: str, start_pos: int,
                     sources: dict[str, set[str]],
                     rel_path: str, line_offset: int) -> int:
    """从 const NAME_ICONS = { 位置开始，扫描到匹配的 } 为止

    提取块内所有字符串字面量作为图标名候选。
    返回匹配结束位置（用于继续后续扫描）。
    """
    # 简单的括号匹配（不处理字符串内的 {}，但对当前项目足够）
    depth = 1
    pos = start_pos
    end_pos = len(content)
    block_content_lines: list[str] = []

    while pos < end_pos and depth > 0:
        ch = content[pos]
        if ch == '{':
            depth += 1
        elif ch == '}':
            depth -= 1
            if depth == 0:
                break
        block_content_lines.append(ch)
        pos += 1

    # 计算起始行号（粗略，用于 manifest 显示）
    block_text = "".join(block_content_lines)
    # 从开始位置到匹配结束，记录每行
    block_start_line = content.count("\n", 0, start_pos) + 1 + line_offset
    for line_no_offset, line in enumerate(block_text.splitlines(), start=0):
        source_loc = f"{rel_path}:{block_start_line + line_no_offset}"
        # 提取所有形如 'icon-name' 的字符串字面量
        for m in LITERAL_ICON_RE.finditer(line):
            name = m.group(1)
            if 3 <= len(name) <= 40:
                _add_source(sources, name, source_loc)
        # 同时识别 icon: 'xxx' 形式（与 ICON_FIELD_RE 一致）
        for m in ICON_FIELD_RE.finditer(line):
            _add_source(sources, m.group(1), source_loc)

    return pos + 1  # 跳过结束的 }


def scan_used_icons() -> dict[str, list[str]]:
    """扫描 web/ 下所有 HTML/JS 文件，提取实际使用的图标名。

    返回 dict[icon_name, list[relative_path:line]] 用于 manifest 记录来源位置。
    去重同一文件的多次引用。

    扫描策略（上下文敏感，避免 CSS 类名误报）：
      1. HTML ``data-lucide="xxx"`` 静态硬编码
      2. HTML ``:data-lucide="expr"`` Alpine 动态绑定表达式内的字面量
      3. JS ``icon: 'xxx'`` 字段（SMART_LUBRICATION/SMART_SCENES 等对象数组）
      4. JS ``const *ICONS* = { ... }`` 常量定义块内所有字符串字面量（PAGE_ICONS/GROUP_ICONS/TOOLBOX_ICONS）
      5. 内置默认兜底图标（circle/folder/calculator/file-question）
    """
    sources: dict[str, set[str]] = defaultdict(set)

    for ext in SCAN_GLOBS:
        for path in WEB_DIR.rglob(ext):
            if _should_skip(path):
                continue
            try:
                content = path.read_text(encoding="utf-8", errors="ignore")
            except Exception:
                continue
            try:
                rel_path = str(path.relative_to(ROOT)).replace("\\", "/")
            except ValueError:
                rel_path = str(path)

            is_html = path.suffix.lower() in (".html", ".htm", ".template")

            if is_html:
                # HTML 文件：按行扫描 data-lucide 和 :data-lucide
                for line_no, line in enumerate(content.splitlines(), start=1):
                    source_loc = f"{rel_path}:{line_no}"

                    # 方式 1：静态硬编码 data-lucide="xxx"
                    for m in ICON_RE.finditer(line):
                        _add_source(sources, m.group(1), source_loc)

                    # 方式 2：Alpine :data-lucide="expr" 内的字面量
                    for m in ALPINE_BINDING_RE.finditer(line):
                        _scan_alpine_binding_literal(m.group(1), sources, source_loc)
            else:
                # JS 文件：先扫描常量块（块内字面量），再扫描 icon: 字段
                # 方式 4：const *ICONS* = { ... }
                pos = 0
                while pos < len(content):
                    m = CONST_ICONS_BLOCK_START_RE.search(content, pos)
                    if not m:
                        break
                    # m.end() 指向 `{` 后的位置
                    block_start = m.end()
                    _scan_icons_block(content, block_start, sources, rel_path, 0)
                    # 继续从块结束位置往后扫描（_scan_icons_block 返回 } 后位置）
                    # 简单处理：直接跳过当前匹配，从 m.end() 继续搜索
                    # 这会有重复扫描风险，但准确度足够
                    pos = m.end()

                # 方式 3：icon: 'xxx' 字段（按行扫描，避免误报）
                for line_no, line in enumerate(content.splitlines(), start=1):
                    source_loc = f"{rel_path}:{line_no}"
                    for m in ICON_FIELD_RE.finditer(line):
                        _add_source(sources, m.group(1), source_loc)

    # 合并默认兜底图标
    for name in DEFAULT_FALLBACK_ICONS:
        sources[name].add("(builtin-fallback)")

    return {name: sorted(locs) for name, locs in sources.items()}


def fetch_svg(client: httpx.Client, name: str, retries: int = 3) -> tuple[str, str | None]:
    """下载单个图标的 SVG，返回 (name, inner_svg_or_None)。失败自动重试。"""
    # 缓存优先：避免重复下载
    cache_file = CACHE_DIR / f"{name}.svg"
    if cache_file.exists():
        try:
            cached = cache_file.read_text(encoding="utf-8", errors="ignore")
            return name, extract_inner_svg(cached, name)
        except Exception:
            pass  # 缓存损坏，重新下载

    url = SVG_URL_TMPL.format(name)
    last_err: str = ""
    for attempt in range(retries):
        try:
            r = client.get(url, timeout=15.0)
            if r.status_code == 200:
                # 写入缓存
                try:
                    CACHE_DIR.mkdir(parents=True, exist_ok=True)
                    cache_file.write_text(r.text, encoding="utf-8")
                except Exception:
                    pass  # 缓存写入失败不影响主流程
                return name, extract_inner_svg(r.text, name)
            last_err = f"HTTP {r.status_code}"
        except Exception as e:
            last_err = str(e)
    print(f"  [WARN] {name}: {last_err} (after {retries} retries)", file=sys.stderr)
    return name, None


def extract_inner_svg(svg_text: str, name: str) -> str:
    """从 SVG 中提取内部所有子元素（path/circle/rect 等），返回 inner XML 字符串。"""
    m = re.search(r"<svg[^>]*>(.*?)</svg>", svg_text, re.DOTALL)
    if not m:
        return ""
    inner = m.group(1).strip()
    inner = re.sub(r"<!--.*?-->", "", inner, flags=re.DOTALL).strip()
    return inner


# 精简版 lucide.min.js 模板
LUCIDE_MIN_TEMPLATE = """/**
 * @license lucide-subset v1.25.0 - ISC
 * 自定义子集：仅包含项目实际使用的 {count} 个图标
 * 由 tools/build_lucide_subset.py 生成
 * 兼容官方 lucide.createIcons() 和 lucide.icons 接口
 * 重新生成：python tools/build_lucide_subset.py
 */
(function(global) {{
  var ICONS = {icons_json};

  function createIcons(options) {{
    options = options || {{}};
    var attrs = options.attrs || {{}};
    var elements = [];
    if (options.name) {{
      var el = document.querySelector('[data-lucide="' + options.name + '"]');
      if (el) elements.push(el);
    }} else {{
      var list = document.querySelectorAll('[data-lucide]');
      for (var i = 0; i < list.length; i++) elements.push(list[i]);
    }}
    for (var j = 0; j < elements.length; j++) {{
      var node = elements[j];
      var name = node.getAttribute('data-lucide');
      var inner = ICONS[name];
      if (!inner) continue;
      var svgAttrs = 'xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"';
      var attrKeys = Object.keys(attrs);
      for (var k = 0; k < attrKeys.length; k++) {{
        svgAttrs += ' ' + attrKeys[k] + '="' + attrs[attrKeys[k]] + '"';
      }}
      var preserved = '';
      for (var p = 0; p < node.attributes.length; p++) {{
        var a = node.attributes[p];
        if (a.name === 'data-lucide') continue;
        if (a.name === 'class') {{
          var lucideClass = 'lucide lucide-' + name;
          preserved += ' class="' + lucideClass + (a.value ? ' ' + a.value : '') + '"';
        }} else {{
          preserved += ' ' + a.name + '="' + a.value.replace(/"/g, '&quot;') + '"';
        }}
      }}
      if (preserved.indexOf(' class=') === -1) {{
        preserved = ' class="lucide lucide-' + name + '"' + preserved;
      }}
      var svgHTML = '<svg ' + svgAttrs + preserved + '>' + inner + '</svg>';
      var placeholder = document.createElement('div');
      placeholder.innerHTML = svgHTML;
      var svgEl = placeholder.firstChild;
      if (svgEl) node.parentNode.replaceChild(svgEl, node);
    }}
    return {{}};
  }}

  global.lucide = {{ createIcons: createIcons, icons: ICONS }};
}})(typeof window !== 'undefined' ? window : this);
"""


def write_manifest(used: dict[str, list[str]], fetched: dict[str, str],
                  missing: list[str], output_path: Path) -> None:
    """写入图标清单 manifest.json"""
    manifest = {
        "version": LUCIDE_VERSION,
        "generated_at": _now_iso(),
        "total_scanned": len(used),
        "total_fetched": len(fetched),
        "total_missing": len(missing),
        "icons": [
            {
                "name": name,
                "fetched": name in fetched,
                "sources": used.get(name, []),
            }
            for name in sorted(used.keys())
        ],
        "missing": sorted(missing),
    }
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def _now_iso() -> str:
    from datetime import datetime, timezone, timedelta
    return datetime.now(timezone(timedelta(hours=8))).isoformat(timespec="seconds")


def build(dry_run: bool = False, no_fetch: bool = False) -> int:
    print(f"[1/4] 扫描 {WEB_DIR} 下实际使用的 lucide 图标...")
    used = scan_used_icons()
    print(f"      共发现 {len(used)} 个候选图标")
    if dry_run:
        print()
        print("===== Dry-run 模式：仅输出清单，不下载 =====")
        for name in sorted(used.keys()):
            locs = used[name]
            print(f"  {name:40s}  ({len(locs)} 处引用)")
        print()
        print(f"清单可写入：{MANIFEST_PATH.relative_to(ROOT)}")
        return 0

    if not used:
        print("ERROR: 未扫描到任何图标使用", file=sys.stderr)
        return 1

    icons_map: dict[str, str] = {}
    missing: list[str] = []

    if no_fetch:
        # 仅用缓存，不联网
        print(f"[2/4] 跳过下载（--no-fetch），仅使用 {CACHE_DIR} 中的缓存")
        for name in sorted(used.keys()):
            cache_file = CACHE_DIR / f"{name}.svg"
            if cache_file.exists():
                try:
                    svg = cache_file.read_text(encoding="utf-8", errors="ignore")
                    inner = extract_inner_svg(svg, name)
                    if inner:
                        icons_map[name] = inner
                    else:
                        missing.append(name)
                except Exception:
                    missing.append(name)
            else:
                missing.append(name)
    else:
        print(f"[2/4] 并发下载 {len(used)} 个 SVG (从 unpkg)...")
        with httpx.Client(headers={"User-Agent": "lucide-subset-builder/1.0"}) as client:
            with ThreadPoolExecutor(max_workers=10) as pool:
                futures = {pool.submit(fetch_svg, client, name): name for name in sorted(used)}
                for fut in as_completed(futures):
                    name, inner = fut.result()
                    if inner is None or not inner:
                        missing.append(name)
                    else:
                        icons_map[name] = inner

    if missing:
        print(f"  [WARN] {len(missing)} 个图标下载失败：{', '.join(missing[:10])}{'...' if len(missing) > 10 else ''}",
              file=sys.stderr)

    print(f"      成功获取 {len(icons_map)} 个图标")

    print(f"[3/4] 写入图标清单 manifest...")
    write_manifest(used, icons_map, missing, MANIFEST_PATH)
    print(f"      {MANIFEST_PATH.relative_to(ROOT)}")

    if not icons_map:
        print("ERROR: 没有任何图标被成功获取，不覆盖 lucide.min.js", file=sys.stderr)
        return 1

    print(f"[3.5/4] 备份原全量包到 {BACKUP_PATH.name}...")
    if not BACKUP_PATH.exists() and LUCIDE_PATH.exists():
        shutil.copy2(LUCIDE_PATH, BACKUP_PATH)
        print(f"      已备份")
    else:
        print(f"      备份已存在或源文件不存在，跳过")

    print(f"[4/4] 生成精简版 lucide.min.js...")
    icons_json = json.dumps(icons_map, ensure_ascii=False, separators=(",", ":"))
    content = LUCIDE_MIN_TEMPLATE.format(count=len(icons_map), icons_json=icons_json)
    LUCIDE_PATH.write_text(content, encoding="utf-8")

    old_size = BACKUP_PATH.stat().st_size if BACKUP_PATH.exists() else 0
    new_size = LUCIDE_PATH.stat().st_size
    ratio = (1 - new_size / old_size) * 100 if old_size else 0
    print()
    print("===== 完成 =====")
    if old_size:
        print(f"原体积:   {old_size/1024:.1f} KB")
        print(f"新体积:   {new_size/1024:.1f} KB")
        print(f"节省:     {ratio:.1f}%")
    print(f"图标数:   {len(icons_map)} / {len(used)}（{len(missing)} 个失败）")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="构建精简版 lucide.min.js 子集",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument(
        "--dry-run", action="store_true",
        help="仅扫描，输出图标清单，不下载 SVG 也不覆盖 lucide.min.js",
    )
    parser.add_argument(
        "--no-fetch", action="store_true",
        help="使用本地缓存，不联网下载（首次运行后可用）",
    )
    args = parser.parse_args(argv)
    return build(dry_run=args.dry_run, no_fetch=args.no_fetch)


if __name__ == "__main__":
    sys.exit(main())
