# -*- coding: utf-8 -*-
"""前端资源统一构建脚本（任务四）

职责：
  1. 合并 6 个 CSS 为 ``production.bundle.css``（带简单压缩）
  2. 合并 4 个公共 JS 为 ``app.bundle.js``（带简单压缩）
  3. 为所有静态资源计算 SHA1 指纹，生成 ``build-manifest.json``
  4. dev 模式不生成 bundle，保留源文件可调试性
  5. prod 模式生成 bundle + manifest，不删除源文件

约束：
  - 不引入 Node 生态（esbuild/cssnano/terser），保持纯 Python
  - 不改变任何页面功能和样式
  - 生产构建自动化，无需手动修改源文件
  - 兼容 PyWebView 环境

使用方式：
    python tools/build_frontend.py             # 默认 dev 模式，仅生成 manifest（版本号指纹）
    python tools/build_frontend.py --prod      # 生产模式：生成 bundle + manifest
    python tools/build_frontend.py --clean     # 清理构建产物
    python tools/build_frontend.py --status     # 查看构建状态

产物路径：
    web/static/css/production.bundle.css       (prod 模式生成)
    web/static/js/app.bundle.js                (prod 模式生成)
    web/static/build-manifest.json             (始终生成，含资源版本号)
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import sys
from datetime import datetime, timezone, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WEB_DIR = ROOT / "web"
STATIC_DIR = WEB_DIR / "static"
CSS_DIR = STATIC_DIR / "css"
JS_DIR = STATIC_DIR / "js"
MANIFEST_PATH = STATIC_DIR / "build-manifest.json"

# CSS 合并顺序（必须与 index.html 中引用顺序一致）
CSS_SOURCES = [
    "tokens.css",
    "base.css",
    "layout.css",
    "components.css",
    "pages.css",
    "pages-extras.css",
]
CSS_BUNDLE = "production.bundle.css"

# 公共 JS 合并顺序（必须与 index.html 中引用顺序一致）
# 注意：Alpine / Chart / Marked / Purify / lucide 不合并（第三方库保持独立）
# 页面级 JS 不合并（已实现按需加载）
JS_SOURCES = [
    "api.js",
    "components.js",
    "app.js",
    "smart_presets.js",
]
JS_BUNDLE = "app.bundle.js"

# 需要计算指纹的静态资源（含 lib/ 下的第三方库）
FINGERPRINT_GLOBS = [
    "css/*.css",
    "js/*.js",
    "js/lib/*.js",
]

# 指纹算法：SHA1 前 8 位（足够防缓存，URL 友好）
FINGERPRINT_LENGTH = 8


# ============================================================
# CSS 简单压缩
# ============================================================

# 移除 CSS 注释 /* ... */（不跨多行太复杂时直接 DOTALL）
_CSS_COMMENT_RE = re.compile(r"/\*.*?\*/", re.DOTALL)
# 移除多余空白（连续空格/制表符 → 单空格，仅在非字符串上下文）
_CSS_MULTISPACE_RE = re.compile(r"[ \t]+")
# 移除行首/行尾空白
_CSS_LEADING_WS_RE = re.compile(r"^\s+", re.MULTILINE)
_CSS_TRAILING_WS_RE = re.compile(r"\s+$", re.MULTILINE)
# 移除 `; }` 中的 `;`（最后一个分号可省略）
_CSS_LAST_SEMICOLON_RE = re.compile(r";\s*}")
# 移除 `:` 后的空白（如 `color : red` → `color:red`）
_CSS_COLON_SPACE_RE = re.compile(r":\s+")
# 移除 `,` 后的空白（如 `a, b` → `a,b`）
_CSS_COMMA_SPACE_RE = re.compile(r",\s+")
# 移除 `{` 前的空白
_CSS_BRACE_OPEN_SPACE_RE = re.compile(r"\s+\{\s*")
# 移除 `}` 前的空白
_CSS_BRACE_CLOSE_SPACE_RE = re.compile(r"\s*\}")


def minify_css(css: str) -> str:
    """简单 CSS 压缩

    不引入 cssnano，仅做基础压缩：
      - 移除注释
      - 移除多余空白
      - 移除最后一个分号
      - 移除 `:`/`,` 后的空白
    保留可读性，便于调试。
    """
    if not css:
        return ""
    # 1. 移除注释
    css = _CSS_COMMENT_RE.sub("", css)
    # 2. 移除 `: ` 中的空白（保留字符串内的冒号，但 CSS 几乎没有字符串）
    css = _CSS_COLON_SPACE_RE.sub(":", css)
    # 3. 移除 `, ` 中的空白
    css = _CSS_COMMA_SPACE_RE.sub(",", css)
    # 4. 移除 `{ ` 中的空白
    css = _CSS_BRACE_OPEN_SPACE_RE.sub("{", css)
    # 5. 移除 ` }` 中的空白
    css = _CSS_BRACE_CLOSE_SPACE_RE.sub("}", css)
    # 6. 移除最后一个分号 `;}` → `}`
    css = _CSS_LAST_SEMICOLON_RE.sub("}", css)
    # 7. 连续空白 → 单空格
    css = _CSS_MULTISPACE_RE.sub(" ", css)
    # 8. 移除行首/行尾空白
    css = _CSS_LEADING_WS_RE.sub("", css)
    css = _CSS_TRAILING_WS_RE.sub("", css)
    return css.strip()


# ============================================================
# JS 简单压缩
# ============================================================

# 移除单行注释 // ...（但保留 URL 中的 //，简单方案：仅匹配行首或空白后的 //）
_JS_SINGLE_COMMENT_RE = re.compile(r"(^|\s)//[^\n]*")
# 移除多行注释 /* ... */
_JS_MULTI_COMMENT_RE = re.compile(r"/\*.*?\*/", re.DOTALL)
# 连续空行 → 单空行
_JS_BLANK_LINES_RE = re.compile(r"\n\s*\n+")
# 行首/行尾空白
_JS_LEADING_WS_RE = re.compile(r"^[ \t]+", re.MULTILINE)
_JS_TRAILING_WS_RE = re.compile(r"[ \t]+$", re.MULTILINE)


def minify_js(js: str) -> str:
    """简单 JS 压缩

    不引入 terser/esbuild，仅做基础压缩：
      - 移除单行注释（保守，仅行首或空白后 //）
      - 移除多行注释
      - 移除行首/行尾空白
      - 合并连续空行
    保留变量名和语法，便于调试。
    ⚠️ 不做语法分析，对字符串内的 // 不做处理（保留 URL 字符串）
    """
    if not js:
        return ""
    # 1. 移除多行注释
    js = _JS_MULTI_COMMENT_RE.sub("", js)
    # 2. 移除单行注释（保守方式：仅行首或空白后 //）
    #    注意：这可能误处理字符串中的 "//"，但项目代码中字符串内的 // 罕见
    js = _JS_SINGLE_COMMENT_RE.sub("", js)
    # 3. 移除行首空白
    js = _JS_LEADING_WS_RE.sub("", js)
    # 4. 移除行尾空白
    js = _JS_TRAILING_WS_RE.sub("", js)
    # 5. 合并连续空行
    js = _JS_BLANK_LINES_RE.sub("\n", js)
    return js.strip()


# ============================================================
# 资源指纹（SHA1 前 8 位）
# ============================================================

def compute_fingerprint(file_path: Path) -> str:
    """计算文件内容的 SHA1 前 8 位作为指纹"""
    h = hashlib.sha1()
    with open(file_path, "rb") as f:
        while chunk := f.read(8192):
            h.update(chunk)
    return h.hexdigest()[:FINGERPRINT_LENGTH]


def collect_fingerprints() -> dict[str, str]:
    """收集所有静态资源的指纹"""
    fingerprints: dict[str, str] = {}
    for pattern in FINGERPRINT_GLOBS:
        for path in STATIC_DIR.glob(pattern):
            if path.is_file():
                # 相对 web/static/ 的路径（用 / 分隔）
                rel = path.relative_to(STATIC_DIR).as_posix()
                fingerprints[rel] = compute_fingerprint(path)
    return fingerprints


# ============================================================
# Bundle 生成
# ============================================================

def build_css_bundle(output_path: Path, minify: bool = True) -> dict:
    """合并 CSS 文件，返回构建统计"""
    chunks: list[str] = []
    total_source_size = 0
    for name in CSS_SOURCES:
        src = CSS_DIR / name
        if not src.exists():
            print(f"  [WARN] CSS 源文件缺失：{name}", file=sys.stderr)
            continue
        content = src.read_text(encoding="utf-8")
        total_source_size += len(content.encode("utf-8"))
        # 文件分隔注释（保留可读性，便于调试定位）
        if not minify:
            chunks.append(f"\n/* ===== {name} ===== */\n")
        chunks.append(content)

    merged = "\n".join(chunks)
    final = minify_css(merged) if minify else merged

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(final, encoding="utf-8")

    return {
        "output": output_path.relative_to(ROOT).as_posix(),
        "source_size_bytes": total_source_size,
        "bundle_size_bytes": len(final.encode("utf-8")),
        "minified": minify,
        "source_files": CSS_SOURCES,
    }


def build_js_bundle(output_path: Path, minify: bool = True) -> dict:
    """合并公共 JS 文件，返回构建统计"""
    chunks: list[str] = []
    total_source_size = 0
    for name in JS_SOURCES:
        src = JS_DIR / name
        if not src.exists():
            print(f"  [WARN] JS 源文件缺失：{name}", file=sys.stderr)
            continue
        content = src.read_text(encoding="utf-8")
        total_source_size += len(content.encode("utf-8"))
        if not minify:
            chunks.append(f"\n/* ===== {name} ===== */\n")
        chunks.append(content)

    merged = "\n".join(chunks)
    final = minify_js(merged) if minify else merged

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(final, encoding="utf-8")

    return {
        "output": output_path.relative_to(ROOT).as_posix(),
        "source_size_bytes": total_source_size,
        "bundle_size_bytes": len(final.encode("utf-8")),
        "minified": minify,
        "source_files": JS_SOURCES,
    }


# ============================================================
# Manifest 生成
# ============================================================

def build_manifest(prod: bool, css_stats: dict | None, js_stats: dict | None) -> dict:
    """生成 build-manifest.json"""
    fingerprints = collect_fingerprints()

    # prod 模式额外记录 bundle 指纹
    if prod:
        css_bundle_rel = CSS_DIR.relative_to(STATIC_DIR).as_posix() + "/" + CSS_BUNDLE
        js_bundle_rel = JS_DIR.relative_to(STATIC_DIR).as_posix() + "/" + JS_BUNDLE
        css_bundle_path = CSS_DIR / CSS_BUNDLE
        js_bundle_path = JS_DIR / JS_BUNDLE
        if css_bundle_path.exists():
            fingerprints[css_bundle_rel] = compute_fingerprint(css_bundle_path)
        if js_bundle_path.exists():
            fingerprints[js_bundle_rel] = compute_fingerprint(js_bundle_path)

    manifest = {
        "version": "1.0.0",
        "mode": "prod" if prod else "dev",
        "generated_at": _now_iso(),
        "use_bundle": prod,
        "fingerprints": fingerprints,
        "bundles": {
            "css": css_stats,
            "js": js_stats,
        },
    }
    MANIFEST_PATH.parent.mkdir(parents=True, exist_ok=True)
    MANIFEST_PATH.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return manifest


def _now_iso() -> str:
    return datetime.now(timezone(timedelta(hours=8))).isoformat(timespec="seconds")


# ============================================================
# 清理
# ============================================================

def clean_build() -> int:
    """清理构建产物"""
    removed = 0
    for path in [
        CSS_DIR / CSS_BUNDLE,
        JS_DIR / JS_BUNDLE,
        MANIFEST_PATH,
    ]:
        if path.exists():
            print(f"  删除 {path.relative_to(ROOT)}")
            path.unlink()
            removed += 1
    # 顺便清理 lucide SVG 缓存（可选）
    cache_dir = ROOT / ".cache" / "lucide-svg"
    if cache_dir.exists():
        shutil.rmtree(cache_dir, ignore_errors=True)
        print(f"  清理缓存 {cache_dir.relative_to(ROOT)}")
    print(f"已清理 {removed} 个构建产物")
    return 0


# ============================================================
# 状态查询
# ============================================================

def print_status() -> int:
    """打印当前构建状态"""
    print("===== 前端构建状态 =====")
    print()
    print("CSS 源文件：")
    for name in CSS_SOURCES:
        p = CSS_DIR / name
        if p.exists():
            print(f"  {name:25s}  {p.stat().st_size/1024:>6.1f} KB")
        else:
            print(f"  {name:25s}  [缺失]")

    print()
    print("JS 源文件：")
    for name in JS_SOURCES:
        p = JS_DIR / name
        if p.exists():
            print(f"  {name:25s}  {p.stat().st_size/1024:>6.1f} KB")
        else:
            print(f"  {name:25s}  [缺失]")

    print()
    print("第三方库：")
    lib_dir = JS_DIR / "lib"
    if lib_dir.exists():
        for p in sorted(lib_dir.iterdir()):
            if p.is_file() and not p.name.endswith(".bak"):
                print(f"  {p.name:25s}  {p.stat().st_size/1024:>6.1f} KB")

    print()
    print("构建产物：")
    for path, label in [
        (CSS_DIR / CSS_BUNDLE, "CSS Bundle"),
        (JS_DIR / JS_BUNDLE, "JS Bundle"),
        (MANIFEST_PATH, "Build Manifest"),
    ]:
        if path.exists():
            print(f"  {label:25s}  {path.stat().st_size/1024:>6.1f} KB  [OK]")
        else:
            print(f"  {label:25s}  [未生成]")

    if MANIFEST_PATH.exists():
        try:
            manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
            print()
            print(f"Manifest 模式：{manifest.get('mode', 'unknown')}")
            print(f"生成时间：    {manifest.get('generated_at', 'unknown')}")
            print(f"指纹数量：    {len(manifest.get('fingerprints', {}))}")
        except Exception as e:
            print(f"Manifest 解析失败：{e}")

    return 0


# ============================================================
# 主入口
# ============================================================

def build(prod: bool = False) -> int:
    """构建入口

    :param prod: True=生产模式（生成 bundle + 压缩），False=dev 模式（仅生成指纹 manifest）
    """
    print(f"[1/3] {'生产模式：生成 bundle' if prod else 'Dev 模式：仅生成指纹 manifest'}")
    css_stats = None
    js_stats = None
    if prod:
        print(f"  合并 CSS → {CSS_BUNDLE}")
        css_stats = build_css_bundle(CSS_DIR / CSS_BUNDLE, minify=True)
        print(f"    {css_stats['source_size_bytes']/1024:.1f} KB → "
              f"{css_stats['bundle_size_bytes']/1024:.1f} KB "
              f"(压缩率 {(1 - css_stats['bundle_size_bytes']/css_stats['source_size_bytes'])*100:.1f}%)")

        print(f"  合并 JS  → {JS_BUNDLE}")
        js_stats = build_js_bundle(JS_DIR / JS_BUNDLE, minify=True)
        print(f"    {js_stats['source_size_bytes']/1024:.1f} KB → "
              f"{js_stats['bundle_size_bytes']/1024:.1f} KB "
              f"(压缩率 {(1 - js_stats['bundle_size_bytes']/js_stats['source_size_bytes'])*100:.1f}%)")

    print(f"[2/3] 计算静态资源指纹 → build-manifest.json")
    manifest = build_manifest(prod, css_stats, js_stats)
    print(f"  {MANIFEST_PATH.relative_to(ROOT)}")
    print(f"  指纹数：{len(manifest['fingerprints'])}")

    print(f"[3/3] 完成")
    print()
    print("===== 构建摘要 =====")
    print(f"模式：     {'prod' if prod else 'dev'}")
    print(f"Bundle：   {'已生成' if prod else '未生成（dev 模式）'}")
    print(f"Manifest： {MANIFEST_PATH.relative_to(ROOT)}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="前端资源统一构建脚本",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--prod", action="store_true", help="生产模式：生成 bundle + 压缩 + manifest")
    mode.add_argument("--clean", action="store_true", help="清理构建产物")
    mode.add_argument("--status", action="store_true", help="查看构建状态")
    args = parser.parse_args(argv)

    if args.clean:
        return clean_build()
    if args.status:
        return print_status()
    return build(prod=args.prod)


if __name__ == "__main__":
    sys.exit(main())
