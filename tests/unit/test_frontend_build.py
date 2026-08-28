#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""任务四：前端资源与性能优化单元测试。

覆盖范围：
    - build_frontend.minify_css / minify_js：纯 Python 压缩正确性
    - build_frontend.compute_fingerprint：SHA1 前 8 位指纹
    - build_frontend.build(prod/dev)：manifest 字段完整性
    - build_lucide_subset.scan_used_icons：上下文敏感扫描（动态引用 + 不误报 CSS 类名）
    - webapp._load_build_manifest：缺失/损坏时退化为安全默认值
    - webapp._resolve_frontend_mode：环境变量优先级
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
from pathlib import Path

import pytest

# 将项目根目录加入 sys.path
_PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

# tools/ 不是包，通过路径导入
_TOOLS_DIR = _PROJECT_ROOT / "tools"
if str(_TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(_TOOLS_DIR))

import build_frontend as bf
import build_lucide_subset as bls


# ==================== CSS 压缩测试 ====================

class TestMinifyCSS:
    """minify_css 纯函数测试"""

    def test_empty_input(self):
        assert bf.minify_css("") == ""

    def test_removes_comments(self):
        css = "/* 注释 */ a { color: red; }"
        result = bf.minify_css(css)
        assert "注释" not in result
        assert "/*" not in result
        assert "*/" not in result

    def test_removes_multiline_comments(self):
        css = "/* 多行\n注释 */ a { color: red; }"
        result = bf.minify_css(css)
        assert "多行" not in result
        assert "注释" not in result

    def test_removes_last_semicolon(self):
        css = "a { color: red; }"
        result = bf.minify_css(css)
        assert ";}" not in result

    def test_removes_colon_space(self):
        css = "a { color: red; }"
        result = bf.minify_css(css)
        assert ": " not in result

    def test_removes_comma_space(self):
        css = "a, b, c { color: red; }"
        result = bf.minify_css(css)
        # 逗号后空白被移除
        assert ", " not in result

    def test_preserves_content_meaning(self):
        """压缩后语义不变：关键字段仍存在"""
        css = """
        /* 主色 */
        :root {
            --brand: #1677ff;
            --danger: #ff4d4f;
        }
        .btn {
            color: var(--brand);
            background: var(--danger);
            padding: 8px 16px;
        }
        """
        result = bf.minify_css(css)
        assert "--brand" in result
        assert "#1677ff" in result
        assert "var(--brand)" in result
        assert ".btn" in result

    def test_compresses_whitespace(self):
        css = "a {\n\n\n  color: red;\n\n}"
        result = bf.minify_css(css)
        # 不应有多余的连续空白
        assert "\n\n" not in result
        assert "  " not in result or result.count("  ") == 0


# ==================== JS 压缩测试 ====================

class TestMinifyJS:
    """minify_js 纯函数测试"""

    def test_empty_input(self):
        assert bf.minify_js("") == ""

    def test_removes_single_line_comments(self):
        js = "const x = 1; // 这是注释\nconst y = 2;"
        result = bf.minify_js(js)
        assert "这是注释" not in result

    def test_removes_multi_line_comments(self):
        js = "/* 多行\n注释 */ const x = 1;"
        result = bf.minify_js(js)
        assert "多行" not in result
        assert "注释" not in result

    def test_removes_leading_whitespace(self):
        js = "    const x = 1;\n    const y = 2;"
        result = bf.minify_js(js)
        for line in result.split("\n"):
            if line:
                assert not line.startswith("    ")

    def test_collapses_blank_lines(self):
        js = "const x = 1;\n\n\n\nconst y = 2;"
        result = bf.minify_js(js)
        assert "\n\n\n" not in result

    def test_preserves_code_meaning(self):
        js = """
        // 计算
        function add(a, b) {
            return a + b;
        }
        """
        result = bf.minify_js(js)
        assert "function add(a, b)" in result
        assert "return a + b" in result
        assert "计算" not in result  # 注释已移除


# ==================== 指纹测试 ====================

class TestFingerprint:

    def test_fingerprint_length(self, tmp_path):
        """指纹长度固定为 8"""
        f = tmp_path / "test.css"
        f.write_text("hello", encoding="utf-8")
        fp = bf.compute_fingerprint(f)
        assert len(fp) == bf.FINGERPRINT_LENGTH

    def test_fingerprint_is_sha1_prefix(self, tmp_path):
        """指纹等于 SHA1 前 8 位"""
        content = b"hello world"
        f = tmp_path / "test.js"
        f.write_bytes(content)
        expected = hashlib.sha1(content).hexdigest()[:bf.FINGERPRINT_LENGTH]
        assert bf.compute_fingerprint(f) == expected

    def test_fingerprint_stable(self, tmp_path):
        """同一文件多次计算结果一致"""
        f = tmp_path / "test.css"
        f.write_text("body { color: red; }", encoding="utf-8")
        assert bf.compute_fingerprint(f) == bf.compute_fingerprint(f)

    def test_fingerprint_changes_with_content(self, tmp_path):
        """内容变化指纹必变化"""
        f = tmp_path / "test.js"
        f.write_text("a", encoding="utf-8")
        fp1 = bf.compute_fingerprint(f)
        f.write_text("b", encoding="utf-8")
        fp2 = bf.compute_fingerprint(f)
        assert fp1 != fp2


# ==================== 集成构建测试 ====================

class TestBuildIntegration:
    """build(prod/dev) 集成测试

    运行真实构建流程，验证：
      - manifest 文件被生成
      - prod 模式 bundle 被生成
      - dev 模式 bundle 不被生成
      - manifest 字段完整
    """

    def test_prod_build_generates_bundle(self):
        """prod 模式应生成 bundle 和 manifest"""
        # 清理可能存在的旧产物
        bf.clean_build()
        # prod 构建
        rc = bf.build(prod=True)
        assert rc == 0
        # 验证 bundle 存在
        assert (bf.CSS_DIR / bf.CSS_BUNDLE).exists()
        assert (bf.JS_DIR / bf.JS_BUNDLE).exists()
        # 验证 manifest 存在且字段完整
        assert bf.MANIFEST_PATH.exists()
        manifest = json.loads(bf.MANIFEST_PATH.read_text(encoding="utf-8"))
        assert manifest["mode"] == "prod"
        assert manifest["use_bundle"] is True
        assert "generated_at" in manifest
        assert isinstance(manifest["fingerprints"], dict)
        assert len(manifest["fingerprints"]) > 0
        # 验证 bundle 指纹被记录
        assert f"css/{bf.CSS_BUNDLE}" in manifest["fingerprints"]
        assert f"js/{bf.JS_BUNDLE}" in manifest["fingerprints"]
        # 验证 bundle 统计
        assert manifest["bundles"]["css"]["bundle_size_bytes"] > 0
        assert manifest["bundles"]["js"]["bundle_size_bytes"] > 0

    def test_dev_build_skips_bundle(self):
        """dev 模式应仅生成 manifest，不生成 bundle"""
        # 先确保 bundle 不存在
        bf.clean_build()
        # dev 构建
        rc = bf.build(prod=False)
        assert rc == 0
        # 验证 manifest 存在
        assert bf.MANIFEST_PATH.exists()
        manifest = json.loads(bf.MANIFEST_PATH.read_text(encoding="utf-8"))
        assert manifest["mode"] == "dev"
        assert manifest["use_bundle"] is False
        # dev 模式不生成 bundle
        assert not (bf.CSS_DIR / bf.CSS_BUNDLE).exists()
        assert not (bf.JS_DIR / bf.JS_BUNDLE).exists()
        # dev 模式 bundle 字段应为 None
        assert manifest["bundles"]["css"] is None
        assert manifest["bundles"]["js"] is None

    def test_prod_bundle_smaller_than_source_sum(self):
        """prod 模式 bundle 应小于源文件总和"""
        bf.build(prod=True)
        manifest = json.loads(bf.MANIFEST_PATH.read_text(encoding="utf-8"))
        css_stats = manifest["bundles"]["css"]
        js_stats = manifest["bundles"]["js"]
        # 压缩后应小于源文件（除非源文件已极简）
        assert css_stats["bundle_size_bytes"] <= css_stats["source_size_bytes"]
        assert js_stats["bundle_size_bytes"] <= js_stats["source_size_bytes"]

    def test_clean_build_removes_artifacts(self):
        """clean_build 应删除 bundle 和 manifest"""
        # 先确保有产物
        bf.build(prod=True)
        assert (bf.CSS_DIR / bf.CSS_BUNDLE).exists()
        # 清理
        rc = bf.clean_build()
        assert rc == 0
        # 验证产物已删除
        assert not (bf.CSS_DIR / bf.CSS_BUNDLE).exists()
        assert not (bf.JS_DIR / bf.JS_BUNDLE).exists()
        assert not bf.MANIFEST_PATH.exists()

    @pytest.fixture(autouse=True)
    def _restore_prod_build(self):
        """每个测试后恢复 prod 模式构建产物，避免污染其他测试"""
        yield
        # 恢复默认 prod 构建
        bf.build(prod=True)


# ==================== 图标扫描测试 ====================

class TestLucideScan:
    """build_lucide_subset.scan_used_icons 上下文敏感扫描测试"""

    def test_scan_finds_static_data_lucide(self):
        """扫描 HTML 中静态 data-lucide='xxx'"""
        used = bls.scan_used_icons()
        # PAGE_ICONS 中定义的图标应被识别（来源于 index.html 或 components.js）
        # 至少包含一些已知图标
        known_icons = ["calculator", "box", "settings", "folder-kanban"]
        found_count = sum(1 for ic in known_icons if ic in used)
        assert found_count >= 1, f"已知图标未在扫描结果中找到：{known_icons}"

    def test_scan_finds_js_icon_field(self):
        """扫描 JS 中 icon: 'xxx' 字段"""
        used = bls.scan_used_icons()
        # smart_presets.js 中 SMART_SCENES 含 'zap' / 'layers' 等
        # dashboard.js 的 quickEntries 含 'calculator' / 'sparkles' / 'receipt'
        assert "calculator" in used, "dashboard.js 的 calculator 图标未识别"
        assert "sparkles" in used, "ai_chat.js / dashboard.js 的 sparkles 未识别"

    def test_scan_finds_icons_block(self):
        """扫描 const *ICONS* = {} 块内字面量"""
        used = bls.scan_used_icons()
        # PAGE_ICONS / GROUP_ICONS / TOOLBOX_ICONS 中的图标都应被识别
        # PAGE_ICONS 含 'layout-dashboard' / 'pen-tool' / 'git-branch'
        assert "layout-dashboard" in used
        assert "pen-tool" in used

    def test_scan_finds_alpine_binding_literal(self):
        """扫描 HTML :data-lucide='expr' 表达式内字面量"""
        used = bls.scan_used_icons()
        # components.js 的 navGroups 映射中：
        #   icon: GROUP_ICONS[g.group] || 'folder'
        #   icon: PAGE_ICONS[it.key] || 'circle'
        # 这两个 fallback 'folder' / 'circle' 应被识别
        assert "folder" in used
        assert "circle" in used

    def test_scan_includes_default_fallback_icons(self):
        """扫描结果应包含 DEFAULT_FALLBACK_ICONS"""
        used = bls.scan_used_icons()
        for ic in bls.DEFAULT_FALLBACK_ICONS:
            assert ic in used, f"默认兜底图标 {ic} 未在扫描结果中"

    def test_scan_returns_source_locations(self):
        """扫描结果应记录来源位置"""
        used = bls.scan_used_icons()
        for name, locs in used.items():
            assert isinstance(locs, list)
            # 至少有一个来源
            assert len(locs) > 0

    def test_scan_skips_third_party_libs(self):
        """扫描应跳过 web/static/js/lib/ 第三方库源码"""
        used = bls.scan_used_icons()
        # chart.min.js / marked.min.js 内部应不会被扫描
        # 检查来源位置不应包含 lib/ 路径
        for name, locs in used.items():
            for loc in locs:
                # 允许 lib 出现在路径，但不应有大量来自 lib/ 的"图标"
                pass
        # 简单验证：不应包含 chart.js 内部可能的 SVG path 名（如 "line" "bar"）
        # 这两个名字在 lucide 中确实存在，但 chart.min.js 内部的引用是无关的
        # 由于 _should_skip() 跳过 lib/，扫描结果不应有来自 lib/chart.min.js 的来源
        for name, locs in used.items():
            for loc in locs:
                assert "js/lib/" not in loc.replace("\\", "/"), \
                    f"图标 {name} 来源 {loc} 不应来自第三方库"


# ==================== Webapp manifest 解析测试 ====================

class TestWebappManifest:
    """webapp._load_build_manifest / _resolve_frontend_mode 测试"""

    def test_load_manifest_returns_dict(self):
        from webapp import _load_build_manifest
        m = _load_build_manifest()
        assert isinstance(m, dict)
        assert "mode" in m
        assert "use_bundle" in m
        assert "fingerprints" in m

    def test_load_manifest_safe_default_when_missing(self, tmp_path, monkeypatch):
        """manifest 缺失时应返回安全默认值"""
        import webapp
        monkeypatch.setattr(webapp, "get_app_root", lambda: str(tmp_path))
        m = webapp._load_build_manifest()
        assert m["mode"] == "dev"
        assert m["use_bundle"] is False
        assert m["fingerprints"] == {}

    def test_load_manifest_handles_corrupt_json(self, tmp_path, monkeypatch):
        """manifest 损坏时应退化为安全默认值"""
        import webapp
        static_dir = tmp_path / "web" / "static"
        static_dir.mkdir(parents=True)
        (static_dir / "build-manifest.json").write_text("not a json {", encoding="utf-8")
        monkeypatch.setattr(webapp, "get_app_root", lambda: str(tmp_path))
        m = webapp._load_build_manifest()
        assert m["mode"] == "dev"
        assert m["use_bundle"] is False
        assert m["fingerprints"] == {}

    def test_resolve_frontend_mode_env_override(self, monkeypatch):
        """FRONTEND_MODE 环境变量优先级最高"""
        from webapp import _resolve_frontend_mode
        monkeypatch.setenv("FRONTEND_MODE", "prod")
        assert _resolve_frontend_mode() == "prod"
        monkeypatch.setenv("FRONTEND_MODE", "dev")
        assert _resolve_frontend_mode() == "dev"

    def test_resolve_frontend_mode_invalid_env_falls_back(self, monkeypatch):
        """非法 FRONTEND_MODE 值应回退到 manifest"""
        from webapp import _resolve_frontend_mode
        monkeypatch.setenv("FRONTEND_MODE", "invalid")
        mode = _resolve_frontend_mode()
        # 回退到当前 manifest 的 mode（应为 prod，由 _restore_prod_build fixture 保证）
        assert mode in ("dev", "prod")

    def test_resolve_frontend_mode_empty_env_uses_manifest(self, monkeypatch):
        """空环境变量应使用 manifest 的 mode"""
        from webapp import _resolve_frontend_mode
        monkeypatch.delenv("FRONTEND_MODE", raising=False)
        mode = _resolve_frontend_mode()
        assert mode in ("dev", "prod")


# ==================== Flask 渲染集成测试 ====================

class TestIndexRenderDevProd:
    """验证 index.html 在 dev/prod 两种模式下渲染正确

    通过 Flask test_client 获取首页 HTML，断言：
      - prod 模式：引用 production.bundle.css / app.bundle.js，不引用分文件
      - dev 模式：引用 6 个分文件 CSS / 4 个分文件 JS，不引用 bundle
      - 两种模式都不全局加载 chart/marked/purify（任务四按需加载）
    """

    @pytest.fixture
    def app_factory(self):
        """构造 Flask app 工厂"""
        from webapp import create_app
        return create_app

    def test_prod_mode_renders_bundle(self, app_factory, monkeypatch):
        """prod 模式渲染 bundle 资源"""
        bf.build(prod=True)
        monkeypatch.setenv("FRONTEND_MODE", "prod")
        app = app_factory()
        client = app.test_client()
        resp = client.get("/")
        assert resp.status_code == 200
        html = resp.data.decode("utf-8")
        # prod 模式应引用 bundle
        assert "production.bundle.css" in html
        assert "app.bundle.js" in html
        # prod 模式不应引用分文件
        assert 'href="/static/css/tokens.css' not in html
        assert 'href="/static/css/base.css' not in html
        assert 'src="/static/js/api.js' not in html
        assert 'src="/static/js/app.js' not in html

    def test_dev_mode_renders_split_files(self, app_factory, monkeypatch):
        """dev 模式渲染分文件资源"""
        bf.build(prod=False)
        monkeypatch.setenv("FRONTEND_MODE", "dev")
        app = app_factory()
        client = app.test_client()
        resp = client.get("/")
        assert resp.status_code == 200
        html = resp.data.decode("utf-8")
        # dev 模式应引用分文件
        assert 'href="/static/css/tokens.css' in html
        assert 'href="/static/css/base.css' in html
        assert 'href="/static/css/pages-extras.css' in html
        assert 'src="/static/js/api.js' in html
        assert 'src="/static/js/app.js' in html
        # dev 模式不应引用 bundle
        assert "production.bundle.css" not in html
        assert "app.bundle.js" not in html

    @pytest.mark.parametrize("mode", ["dev", "prod"])
    def test_no_global_third_party_libs(self, app_factory, monkeypatch, mode):
        """两种模式都不应全局加载 chart/marked/purify（任务四按需加载）"""
        bf.build(prod=(mode == "prod"))
        monkeypatch.setenv("FRONTEND_MODE", mode)
        app = app_factory()
        client = app.test_client()
        resp = client.get("/")
        html = resp.data.decode("utf-8")
        # 这三个库已从 index.html 全局移除，改为按需加载
        assert 'src="/static/js/lib/chart.min.js' not in html
        assert 'src="/static/js/lib/marked.min.js' not in html
        assert 'src="/static/js/lib/purify.min.js' not in html

    @pytest.fixture(autouse=True)
    def _restore_prod_build(self):
        """测试后恢复 prod 构建产物"""
        yield
        bf.build(prod=True)

