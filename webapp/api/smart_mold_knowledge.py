"""智能化 API 子蓝图 —— 修模缺陷知识库 /api/smart/*

从原 smart.py 拆分,端点清单:
    GET /mold-defects         修模缺陷知识库(按分类分组)
    GET /mold-defect-detail   单个缺陷完整诊断(原因+方案+修模步骤)
    GET /mold-repair-records  与修模相关的历史计算记录
"""

from __future__ import annotations

import json
import logging
import os

from flask import Blueprint, request

from webapp.api.smart_knowledge import get_db
from webapp.response import fail, ok, parse_int_arg

logger = logging.getLogger(__name__)
bp = Blueprint("smart_mold_knowledge", __name__)

# 内置缺陷分类中文 → 图标映射,前端决策树展示用
DEFECT_CATEGORY_META = {
    "冲裁缺陷": {"icon": "scissors", "color": "danger"},
    "弯曲缺陷": {"icon": "git-commit-vertical", "color": "warning"},
    "拉伸缺陷": {"icon": "arrow-down-to-dot", "color": "info"},
    "翻边缺陷": {"icon": "corner-up-right", "color": "info"},
    "精度缺陷": {"icon": "target", "color": "brand"},
    "表面缺陷": {"icon": "sparkles", "color": "warning"},
    "模具损坏": {"icon": "alert-octagon", "color": "danger"}
}

# 严重度评分(用于排序):critical > high > medium > low
SEVERITY_RANK = {"critical": 4, "high": 3, "medium": 2, "low": 1}

# 缺陷 → 推荐计算类型映射(用于"前往计算"快捷链接)
DEFECT_CALC_MAP = {
    "毛刺": "punch_force", "断面撕裂带过大": "punch_force", "跳屑": "punch_force", "啃刀": "punch_force",
    "回弹": "springback", "弯曲裂纹": "bending_force", "弯曲角度偏差": "bending_force", "弯曲件扭曲": "bending_force",
    "拉裂": "draw_force", "起皱": "draw_force", "拉伸件壁厚不均": "draw_force", "拉伸件底部脱落": "draw_force",
    "翻边开裂": "flange_force",
    "尺寸超差": "die_life", "位置度超差": "die_life", "平面度超差": "die_life",
    "表面划伤": "die_life", "压痕/压伤": "die_life",
    "凸模断裂": "punch_strength", "凹模开裂": "punch_strength", "刃口崩刃": "die_life",
    "导柱拉伤": "guide_clearance", "卸料板倾斜": "stripper_thickness"
}

# 模块级缓存(进程内只读一次 knowledge_base.json)
_KB_CACHE: dict | None = None


def _load_knowledge_base() -> dict:
    """惰性加载 config/knowledge_base.json,进程内缓存"""
    global _KB_CACHE
    if _KB_CACHE is not None:
        return _KB_CACHE
    try:
        # 定位 config/knowledge_base.json(相对项目根目录)
        root_candidates = [
            os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
            os.getcwd(),
        ]
        kb_path = None
        for root in root_candidates:
            candidate = os.path.join(root, "config", "knowledge_base.json")
            if os.path.isfile(candidate):
                kb_path = candidate
                break
        if not kb_path:
            _KB_CACHE = {"defects": [], "principles": []}
            return _KB_CACHE
        with open(kb_path, "r", encoding="utf-8") as f:
            _KB_CACHE = json.load(f)
        logger.info(f"[smart] 已加载 knowledge_base.json: {len(_KB_CACHE.get('defects', []))} 条缺陷")
    except Exception as e:
        logger.warning(f"[smart] 加载 knowledge_base.json 失败: {e}")
        _KB_CACHE = {"defects": [], "principles": []}
    return _KB_CACHE


@bp.route("/mold-defects", methods=["GET"])
def mold_defects():
    """返回修模缺陷知识库,按分类分组

    Query:
        category: 可选,按分类过滤(如"冲裁缺陷")
        keyword: 可选,按缺陷名模糊搜索

    Response:
        items: 缺陷列表(精简版,不含 causes/solutions)
        groups: 按分类聚合的统计 {category: count}
    """
    try:
        category = request.args.get("category", "")
        keyword = request.args.get("keyword", "")
        kb = _load_knowledge_base()
        defects = kb.get("defects", []) or []

        items = []
        groups: dict[str, int] = {}
        for d in defects:
            cat = d.get("category", "其他")
            groups[cat] = groups.get(cat, 0) + 1
            if category and cat != category:
                continue
            if keyword and keyword.lower() not in str(d.get("name", "")).lower():
                continue
            meta = DEFECT_CATEGORY_META.get(cat, {"icon": "circle", "color": "info"})
            items.append({
                "name": d.get("name", ""),
                "category": cat,
                "category_icon": meta["icon"],
                "category_color": meta["color"],
                "cause_count": len(d.get("causes", []) or []),
                "solution_count": len(d.get("solutions", []) or []),
                "calc_type": DEFECT_CALC_MAP.get(d.get("name", ""), ""),
            })

        # 按严重度排序(可惜 knowledge_base 无 severity 字段,按 category 优先级排)
        _CAT_ORDER = ["模具损坏", "冲裁缺陷", "弯曲缺陷", "拉伸缺陷", "翻边缺陷", "精度缺陷", "表面缺陷"]
        items.sort(key=lambda x: _CAT_ORDER.index(x["category"]) if x["category"] in _CAT_ORDER else 99)

        return ok({
            "items": items,
            "groups": groups,
            "total": len(items),
            "hint": f"共 {len(defects)} 条缺陷知识,按分类与严重度排序"
        })
    except Exception:
        logger.exception("[smart] mold-defects 失败")
        return fail("获取缺陷知识库失败", 500)


@bp.route("/mold-defect-detail", methods=["GET"])
def mold_defect_detail():
    """返回单个缺陷的完整诊断信息(原因 + 解决方案 + 关联计算类型)

    Query:
        name: 缺陷名(如"毛刺")
    """
    try:
        name = request.args.get("name", "")
        if not name:
            return fail("请提供缺陷名", 400)
        kb = _load_knowledge_base()
        defects = kb.get("defects", []) or []
        target = None
        for d in defects:
            if d.get("name") == name:
                target = d
                break
        if not target:
            return fail(f"未找到缺陷: {name}", 404)

        cat = target.get("category", "其他")
        meta = DEFECT_CATEGORY_META.get(cat, {"icon": "circle", "color": "info"})
        # 附加分类元信息 + 关联计算类型 + 修模建议步骤
        steps = _build_repair_steps(target)
        return ok({
            "name": target.get("name", ""),
            "category": cat,
            "category_icon": meta["icon"],
            "category_color": meta["color"],
            "causes": target.get("causes", []) or [],
            "solutions": target.get("solutions", []) or [],
            "calc_type": DEFECT_CALC_MAP.get(name, ""),
            "repair_steps": steps,
            "severity": _infer_severity(target),
            "hint": f"{name} · 共 {len(target.get('causes', []))} 条原因 / {len(target.get('solutions', []))} 条解决方案"
        })
    except Exception:
        logger.exception("[smart] mold-defect-detail 失败")
        return fail("获取缺陷详情失败", 500)


def _infer_severity(defect: dict) -> str:
    """根据缺陷类别推断严重度(knowledge_base.json 无 severity 字段)"""
    cat = defect.get("category", "")
    if cat == "模具损坏":
        return "critical"
    if cat in ("冲裁缺陷", "弯曲缺陷", "拉伸缺陷"):
        return "high"
    if cat in ("翻边缺陷", "精度缺陷"):
        return "medium"
    return "low"


def _build_repair_steps(defect: dict) -> list[dict]:
    """根据缺陷的 causes/solutions 生成结构化修模步骤"""
    causes = defect.get("causes", []) or []
    solutions = defect.get("solutions", []) or []
    name = defect.get("name", "")
    cat = defect.get("category", "")
    steps: list[dict] = []

    # 步骤 1: 现象确认
    steps.append({
        "step": 1,
        "title": "现象确认",
        "desc": f"检测冲压件是否出现「{name}」特征,记录出现频率与批次",
        "tools": ["目检", "千分表", "投影仪"]
    })

    # 步骤 2: 原因排查
    cause_text = "; ".join(causes[:3]) if causes else "需现场排查"
    steps.append({
        "step": 2,
        "title": "原因排查",
        "desc": f"按概率排序逐项排查:{cause_text}",
        "tools": ["塞尺", "千分表", "硬度计"]
    })

    # 步骤 3: 方案制定
    if solutions:
        steps.append({
            "step": 3,
            "title": "方案制定",
            "desc": f"优先执行:{solutions[0]}",
            "tools": ["engineering 页", "cad_tools 页"]
        })

    # 步骤 4: 修整实施
    if cat == "冲裁缺陷":
        steps.append({
            "step": 4,
            "title": "修整实施",
            "desc": "修磨刃口(每次 0.08mm)或调整间隙;参照 tolerances.json 间隙表",
            "tools": ["平面磨床", "塞尺"]
        })
    elif cat == "弯曲缺陷":
        steps.append({
            "step": 4,
            "title": "修整实施",
            "desc": "调整凸模角度增加回弹补偿,或修改弯曲半径",
            "tools": ["万能角度尺", "R 规"]
        })
    elif cat == "拉伸缺陷":
        steps.append({
            "step": 4,
            "title": "修整实施",
            "desc": "调整压边力或模具圆角半径;必要时分多次拉伸",
            "tools": ["压力表", "R 规"]
        })
    elif cat == "模具损坏":
        steps.append({
            "step": 4,
            "title": "修整实施",
            "desc": "更换损坏镶件或修磨;严重损坏需大修",
            "tools": ["更换件", "热处理"]
        })
    else:
        steps.append({
            "step": 4,
            "title": "修整实施",
            "desc": "按方案执行修整,注意防尘与润滑",
            "tools": ["标准件库"]
        })

    # 步骤 5: 试模验证
    steps.append({
        "step": 5,
        "title": "试模验证",
        "desc": "试冲 30-50 件,全尺寸 + 外观检验,CPK ≥ 1.33 视为合格",
        "tools": ["CPK 计算", "二次元", "插拔力测试仪"]
    })

    return steps


@bp.route("/mold-repair-records", methods=["GET"])
def mold_repair_records():
    """返回与修模相关的历史计算记录

    筛选规则:calc_type ∈ {die_life, punch_strength, guide_clearance,
                      stripper_thickness, springback, flange_force}

    Query:
        limit: 返回条数(默认 50)
        calc_type: 二次筛选计算类型
    """
    try:
        limit, err = parse_int_arg("limit", 50, min_val=1, max_val=200)
        if err:
            return fail(err, 400)
        sub_filter = request.args.get("calc_type", "")

        # 修模相关计算类型集合
        _REPAIR_CALC_TYPES = {
            "die_life", "punch_strength", "guide_clearance",
            "stripper_thickness", "springback", "flange_force",
            "spring_selection", "closing_height"
        }

        db = get_db()
        if not db:
            return ok({"items": [], "calc_types": list(_REPAIR_CALC_TYPES)})

        # 拉取较多记录后内存过滤
        rows = db.get_calculation_history(calc_type=None, limit=500) or []
        items = []
        for r in rows:
            ct = r.get("calc_type") or r.get("type") or ""
            if ct not in _REPAIR_CALC_TYPES:
                continue
            if sub_filter and ct != sub_filter:
                continue
            items.append({
                "id": r.get("id"),
                "calc_type": ct,
                "params": r.get("input_params") or {},
                "results": r.get("results") or {},
                "created_at": r.get("created_at"),
                "timestamp": r.get("timestamp")
            })
            if len(items) >= limit:
                break

        # 按时间倒序
        items.sort(key=lambda x: x.get("created_at") or x.get("timestamp") or "", reverse=True)
        return ok({
            "items": items,
            "total": len(items),
            "calc_types": sorted(_REPAIR_CALC_TYPES),
            "hint": "修模相关计算记录(模具寿命/凸模强度/导柱间隙/卸料板/回弹等)"
        })
    except Exception:
        logger.exception("[smart] mold-repair-records 失败")
        return fail("获取修模记录失败", 500)
