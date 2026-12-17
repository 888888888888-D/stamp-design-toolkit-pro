#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""3D 仿真中心（die_3d_center）模块回归测试。

覆盖：
    - 页面片段可访问、导航注册、图标映射齐全
    - 5 个 3D 视图文件存在且与页面脚本中的路由一致
    - Three.js 使用本地 vendor 资源，不依赖外部 CDN（桌面端离线可用）
    - 标签切换时通过 postMessage 暂停非激活视图渲染
"""
from __future__ import annotations

import re
from pathlib import Path

import pytest

_PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
_PAGES_DIR = _PROJECT_ROOT / "web" / "pages"
_DIE_VIEWER_DIR = _PROJECT_ROOT / "web" / "static" / "die-viewer"
_VENDOR_THREE_DIR = _PROJECT_ROOT / "web" / "static" / "vendor" / "three"
_PAGE_JS = _PROJECT_ROOT / "web" / "static" / "js" / "pages" / "die_3d_center.js"

_ANIMATED_VIEWERS = [
    "real_structure.html",
    "bom_assembly.html",
    "grinding.html",
    "ultimate_sim.html",
]


class TestDie3DCenterPage:
    def test_page_fragment_accessible(self, fresh_db):
        from webapp import create_app
        client = create_app().test_client()
        resp = client.get("/pages/die_3d_center")
        assert resp.status_code == 200
        body = resp.get_data(as_text=True)
        assert "die3dCenterPage()" in body
        assert "x-cloak" in body

    def test_page_fragment_with_html_suffix(self, fresh_db):
        from webapp import create_app
        client = create_app().test_client()
        resp = client.get("/pages/die_3d_center.html")
        assert resp.status_code == 200

    def test_nav_registers_die_3d_center(self):
        from app.nav_config import PRO_NAV_CONFIG
        groups = {g["group"]: [it["key"] for it in g["items"]] for g in PRO_NAV_CONFIG}
        assert "die_3d_center" in groups.get("0.3散粒插片项目", [])

    def test_page_icons_mapping(self):
        components = (_PROJECT_ROOT / "web" / "static" / "js" / "components.js").read_text(encoding="utf-8")
        assert "die_3d_center:" in components
        assert "'0.3散粒插片项目':" in components

    def test_bundle_contains_nav_icon(self):
        bundle = (_PROJECT_ROOT / "web" / "static" / "js" / "app.bundle.js").read_text(encoding="utf-8")
        assert "die_3d_center" in bundle


class TestDie3DCenterViews:
    def test_five_views_registered_and_exist(self):
        js = _PAGE_JS.read_text(encoding="utf-8")
        urls = re.findall(r"url:\s*'(/static/[^']+)'", js)
        assert len(urls) == 5, f"应注册 5 个 3D 视图，实际 {len(urls)}"
        for url in urls:
            file_path = _PROJECT_ROOT / "web" / url.lstrip("/")
            assert file_path.is_file(), f"页面引用的视图不存在: {url}"

    @pytest.mark.parametrize("name", _ANIMATED_VIEWERS)
    def test_viewer_uses_local_three_and_has_pause_hook(self, name):
        html = (_DIE_VIEWER_DIR / name).read_text(encoding="utf-8")
        assert "cdn.jsdelivr.net" not in html
        assert "cdnjs.cloudflare.com" not in html
        assert "/static/vendor/three/r147/three.min.js" in html
        assert "/static/vendor/three/r147/OrbitControls.js" in html
        assert "die3d-active" in html
        assert "__die3dPaused" in html
        # 暂停标志必须在渲染循环中被检查
        assert re.search(r"function loop\(\)\{requestAnimationFrame\(loop\);if\(window\.__die3dPaused\)return;", html)

    def test_page_js_posts_active_message(self):
        js = _PAGE_JS.read_text(encoding="utf-8")
        assert "postMessage" in js
        assert "die3d-active" in js


class TestLocalThreeVendor:
    @pytest.mark.parametrize("version", ["r128", "r147"])
    def test_vendor_files_exist_and_nonempty(self, version):
        base = _VENDOR_THREE_DIR / version
        three = base / "three.min.js"
        controls = base / "OrbitControls.js"
        assert three.is_file() and three.stat().st_size > 100_000
        assert controls.is_file() and controls.stat().st_size > 10_000
        assert "THREE" in three.read_text(encoding="utf-8", errors="ignore")
        assert "OrbitControls" in controls.read_text(encoding="utf-8", errors="ignore")

    @pytest.mark.parametrize("rel_path", [
        "web/static/js/pages/stamping_3d_center.js",
        "web/static/js/pages/mold_3d_visualization.js",
    ])
    def test_other_3d_pages_use_local_vendor(self, rel_path):
        content = (_PROJECT_ROOT / rel_path).read_text(encoding="utf-8")
        assert "cdn.jsdelivr.net" not in content
        assert "cdnjs.cloudflare.com" not in content
        assert "/static/vendor/three/r128/three.min.js" in content
        assert "/static/vendor/three/r128/OrbitControls.js" in content


class TestThreeBypassAlpineProxy:
    """Alpine 会用 Proxy 包裹 x-data 对象；THREE 对象被代理后 WebGLRenderer
    读取 modelViewMatrix 等只读属性会抛 TypeError，导致画布空白。
    锁定：THREE 相关对象必须带 __v_skip 标记，跳过响应式代理。"""

    def test_stamping_3d_center_marks_three_objects_raw(self):
        content = (_PROJECT_ROOT / "web/static/js/pages/stamping_3d_center.js").read_text(encoding="utf-8")
        assert "__v_skip" in content
        for marker in [
            "raw(new THREE.Scene())",
            "raw(new THREE.PerspectiveCamera(",
            "raw(new THREE.WebGLRenderer(",
            "raw(new THREE.OrbitControls(",
            "raw(new THREE.Raycaster())",
            "raw(new THREE.Vector2())",
            "_meshMap: raw({})",
            "_originalY: raw({})",
        ]:
            assert marker in content, f"缺少 raw 标记: {marker}"

    def test_mold_3d_visualization_marks_scene_raw(self):
        content = (_PROJECT_ROOT / "web/static/js/pages/mold_3d_visualization.js").read_text(encoding="utf-8")
        assert "__v_skip" in content
        assert "raw(new ThreeScene('three-container'))" in content
