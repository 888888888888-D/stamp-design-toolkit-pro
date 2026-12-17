"""导航配置 —— 唯一权威数据源（P2-C01 从 main_window.py 抽出，契合 C03）。

同时驱动：侧边栏（ProSidebar）、扁平导航项（NAV_ITEMS）、
页面中文名（PAGE_NAMES）、页面所属分组（GROUP_OF_PAGE）。
修改导航结构时只需维护 PRO_NAV_CONFIG 与 _STANDALONE_NAV_ITEMS。

注：导航仅由 key 驱动侧边栏矢量图标（ProSidebar + IconGenerator），
不再保留 Unicode 字形 icon 字段（红线 8：禁用 Unicode 图标）。
"""

PRO_NAV_CONFIG: list[dict] = [
    {
        "group": "设计核心",
        "expanded": True,
        "items": [
            {"key": "dashboard", "label": "仪表盘"},
            {"key": "engineering", "label": "工程计算"},
            {"key": "progressive_die", "label": "级进模排样"},
            {"key": "cad_tools", "label": "CAD 工具"},
            {"key": "drawing_management", "label": "图纸管理"},
        ],
    },
    {
        "group": "高级设计",
        "expanded": False,
        "items": [
            {"key": "stamping_expert", "label": "模具设计专家"},
            {"key": "terminal_design", "label": "端子设计"},
            {"key": "terminal_toolbox", "label": "端子工具箱"},
            {"key": "terminal_library", "label": "端子库浏览"},
            {"key": "terminal_drawings", "label": "端子图纸库"},
            {"key": "furniture_terminal_handbook", "label": "小家具端子手册"},
            {"key": "die_life", "label": "模具寿命预测"},
            {"key": "stamping_3d_center", "label": "3D 冲压中心"},
            {"key": "mold_3d", "label": "3D 模具验证"},
            {"key": "mold_3d_visualization", "label": "3D 冲压可视化"},
        ],
    },
    {
        "group": "0.3散粒插片项目",
        "expanded": True,
        "items": [
            {"key": "die_3d_center", "label": "3D 仿真中心"},
        ],
    },
    {
        "group": "业务管理",
        "expanded": True,
        "items": [
            {"key": "quotation", "label": "报价管理"},
            {"key": "project", "label": "项目管理"},
            {"key": "material", "label": "材料管理"},
            {"key": "statistics", "label": "统计分析"},
        ],
    },
    {
        "group": "AI 助手",
        "expanded": True,
        "items": [
            {"key": "ai_chat", "label": "AI 聊天"},
            {"key": "ai_settings", "label": "AI 设置"},
        ],
    },
    {
        "group": "系统管理",
        "expanded": False,
        "items": [
            {"key": "history", "label": "历史记录"},
            {"key": "export_center", "label": "导出中心"},
            {"key": "notification_center", "label": "通知中心"},
            {"key": "system_admin", "label": "系统管理"},
            {"key": "health_check", "label": "健康检查"},
            {"key": "help_center", "label": "帮助中心"},
            {"key": "backup", "label": "备份管理"},
        ],
    },
]

# 不在侧边栏分组中、但可作为独立页面访问的导航项（如「设置」）
_STANDALONE_NAV_ITEMS: list[dict] = [
    {"key": "settings", "label": "设置", "group": "system"},
]

# 扁平化导航项（侧边栏分组项 + 独立项），从 PRO_NAV_CONFIG 派生
NAV_ITEMS: list[dict] = [
    {"key": it["key"], "label": it["label"], "group": grp["group"]}
    for grp in PRO_NAV_CONFIG for it in grp["items"]
] + _STANDALONE_NAV_ITEMS

# 页面 key → 中文名（派生）
PAGE_NAMES: dict[str, str] = {it["key"]: it["label"] for it in NAV_ITEMS}

# 页面 key → 所属分组名（与侧边栏配置自动同步，避免失配）
GROUP_OF_PAGE: dict[str, str] = {it["key"]: it["group"] for it in NAV_ITEMS}
