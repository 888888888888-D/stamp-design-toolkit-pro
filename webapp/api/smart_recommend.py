"""智能化 API 子蓝图 —— 参数与选型推荐 /api/smart/*

从原 smart.py 拆分,端点清单:
    GET  /recommend-params     参数智能推荐(历史+手册)
    GET  /similar-history      相似历史记录推荐
    GET  /recommend-material   按工况推荐材料
    GET  /similar-quotations   相似历史报价
    GET  /recommend-die-steel  按工况推荐模具钢
    POST /compare-materials    材料参数对比
    GET  /material-insight     材料详情智能解读
"""

from __future__ import annotations

import logging

from flask import Blueprint, request

from webapp.api.smart_knowledge import (
    DIE_STEEL_RECOMMEND,
    HANDBOOK_PARAMS,
    MATERIAL_RECOMMEND,
    get_db,
    parse_float_param,
    parse_json_param,
    similar_score,
)
from webapp.response import fail, ok, parse_int_arg

logger = logging.getLogger(__name__)
bp = Blueprint("smart_recommend", __name__)


@bp.route("/recommend-params", methods=["GET"])
def recommend_params():
    """基于历史+手册智能推荐参数

    Query:
        page: 页面 key(如 engineering)
        calc_type: 计算类型(如 punch_force)
        current: 当前已填参数 JSON(可选,用于基于上下文推荐)
    """
    try:
        page = request.args.get("page", "")
        calc_type = request.args.get("calc_type", "")
        current = parse_json_param("current", {})

        # 1. 从手册取默认推荐
        handbook = HANDBOOK_PARAMS.get(calc_type, {})

        # 2. 从历史取最近一次同类型参数(用户上次用过的)
        recent_params = None
        db = get_db()
        if db and calc_type:
            try:
                rows = db.get_calculation_history(calc_type=calc_type, limit=1)
                if rows:
                    recent_params = rows[0].get("input_params") or {}
            except Exception as e:
                logger.debug(f"[smart] 取历史参数失败: {e}")

        # 3. 合并:历史 > 手册 > 当前
        merged = {**handbook}
        if recent_params:
            merged.update({k: v for k, v in recent_params.items() if k != "id"})

        return ok({
            "page": page,
            "calc_type": calc_type,
            "recommended": merged,
            "source": "history" if recent_params else ("handbook" if handbook else "empty"),
            "has_history": recent_params is not None,
            "current": current
        })
    except Exception:
        logger.exception("[smart] recommend-params 失败")
        return fail("推荐失败", 500)


@bp.route("/similar-history", methods=["GET"])
def similar_history():
    """根据当前参数查找相似的历史计算记录

    Query:
        page: 页面 key
        calc_type: 计算类型
        params: 当前参数 JSON
        limit: 返回条数(默认 3)
    """
    try:
        calc_type = request.args.get("calc_type", "")
        params = parse_json_param("params", {})
        limit, err = parse_int_arg("limit", 3, min_val=1, max_val=10)
        if err:
            return fail(err, 400)

        db = get_db()
        if not db or not calc_type:
            return ok({"items": []})

        # 取该类型最近 50 条,按相似度排序取 top N
        rows = db.get_calculation_history(calc_type=calc_type, limit=50)
        scored = []
        for r in rows:
            hist_params = r.get("input_params") or {}
            score = similar_score(params, hist_params)
            if score > 0:
                scored.append({
                    "id": r.get("id"),
                    "calc_type": r.get("calc_type"),
                    "params": hist_params,
                    "results": r.get("results") or {},
                    "score": round(score, 2),
                    "created_at": r.get("created_at")
                })
        scored.sort(key=lambda x: x["score"], reverse=True)
        return ok({"items": scored[:limit]})
    except Exception:
        logger.exception("[smart] similar-history 失败")
        return fail("查找相似历史失败", 500)


@bp.route("/recommend-material", methods=["GET"])
def recommend_material():
    """按工况推荐材料牌号

    Query:
        application: 应用场景(auto_terminal/connector/appliance/precision_part)
        thickness: 料厚(可选)
    """
    try:
        application = request.args.get("application", "")
        thickness = request.args.get("thickness", "")
        recommends = MATERIAL_RECOMMEND.get(application, [])

        # 补充从材料库匹配
        db = get_db()
        if db:
            try:
                all_mats = db.get_all_materials() if hasattr(db, "get_all_materials") else []
                for r in recommends:
                    for m in all_mats:
                        if (m.get("name") or m.get("code")) == r["name"]:
                            r["db_record"] = m
                            break
            except Exception:
                pass

        return ok({
            "application": application,
            "thickness": thickness,
            "items": recommends,
            "hint": f"为 {application or '该工况'} 推荐以下材料,按优先级排序"
        })
    except Exception:
        logger.exception("[smart] recommend-material 失败")
        return fail("推荐材料失败", 500)


@bp.route("/similar-quotations", methods=["GET"])
def similar_quotations():
    """根据客户/产品查找相似历史报价

    Query:
        customer: 客户名(模糊)
        product: 产品名(模糊)
        limit: 返回条数(默认 3)
    """
    try:
        customer = request.args.get("customer", "")
        product = request.args.get("product", "")
        limit, err = parse_int_arg("limit", 3, min_val=1, max_val=10)
        if err:
            return fail(err, 400)
        db = get_db()
        if not db:
            return ok({"items": []})

        items = []
        try:
            # 尝试调用 quotation_database
            from backend.quotation_database import QuotationDatabase
            qdb = QuotationDatabase()
            # 优先用现有方法取所有报价单,然后内存筛选
            all_quotes = []
            if hasattr(qdb, "get_all_quotations"):
                all_quotes = qdb.get_all_quotations() or []
            elif hasattr(qdb, "get_quotations"):
                all_quotes = qdb.get_quotations() or []

            for q in all_quotes:
                q_customer = str(q.get("customer") or q.get("client") or "")
                q_product = str(q.get("product") or q.get("product_name") or "")
                score = 0.0
                if customer and customer.lower() in q_customer.lower():
                    score += 0.5
                if product and product.lower() in q_product.lower():
                    score += 0.5
                if score > 0:
                    items.append({**q, "_score": score})
            items.sort(key=lambda x: x.get("_score", 0), reverse=True)
            items = items[:limit]
        except Exception as e:
            logger.debug(f"[smart] 取相似报价失败: {e}")

        return ok({"items": items})
    except Exception:
        logger.exception("[smart] similar-quotations 失败")
        return fail("查找相似报价失败", 500)


@bp.route("/recommend-die-steel", methods=["GET"])
def recommend_die_steel():
    """按工况推荐模具钢

    Query:
        quantity: 预计产量(万件)
        material: 被冲材料
        speed: 冲速 spm
    """
    try:
        quantity, err = parse_float_param("quantity", 50, min_val=0.1, max_val=100000)
        if err:
            return fail(err, 400)
        material = request.args.get("material", "")
        speed, err = parse_int_arg("speed", 30, min_val=1, max_val=2000)
        if err:
            return fail(err, 400)

        recommends = []
        for s in DIE_STEEL_RECOMMEND:
            score = 0
            reasons = []
            # 产量匹配
            if quantity < 30 and s["name"] in ("SKD11", "Cr12MoV"):
                score += 2
                reasons.append("小批量成本友好")
            elif 30 <= quantity < 200 and s["name"] in ("DC53", "D2", "SKD11"):
                score += 2
                reasons.append("中批量性价比优")
            elif quantity >= 200 and s["name"] in ("ASP23", "YG15"):
                score += 2
                reasons.append("大批量耐磨需求")
            # 冲速匹配
            if speed >= 100 and s["name"] in ("YG15", "ASP23"):
                score += 1
                reasons.append("高速冲压适用")
            recommends.append({**s, "score": score, "reasons": reasons})

        recommends.sort(key=lambda x: x["score"], reverse=True)
        return ok({
            "items": recommends,
            "quantity": quantity,
            "material": material,
            "speed": speed,
            "hint": f"按产量 {quantity}万件 + 冲速 {speed}spm 推荐"
        })
    except Exception:
        logger.exception("[smart] recommend-die-steel 失败")
        return fail("推荐模具钢失败", 500)


@bp.route("/compare-materials", methods=["POST"])
def compare_materials():
    """对比多个材料的参数,高亮最优/最差值

    Body:
        names: 材料名列表(如 ["SPCC", "SUS304", "C5191"])
    """
    try:
        data = request.get_json(silent=True) or {}
        names = data.get("names", []) or []

        if not names or not isinstance(names, list):
            return fail("请提供材料名列表", 400)

        db = get_db()
        if not db:
            return fail("数据库不可用", 500)

        # 取材料详情
        all_mats = db.get_all_materials() if hasattr(db, "get_all_materials") else []
        targets = []
        for n in names:
            for m in all_mats:
                if (m.get("name") or m.get("code")) == n:
                    targets.append(m)
                    break

        if not targets:
            return ok({"items": [], "hint": "未找到匹配材料"})

        # 评估指标(越大越好/越小越好)
        _METRICS = [
            {"key": "shear_strength", "label": "抗剪强度(MPa)", "bigger_better": True},
            {"key": "tensile_strength", "label": "抗拉强度(MPa)", "bigger_better": True},
            {"key": "yield_strength", "label": "屈服强度(MPa)", "bigger_better": True},
            {"key": "elongation", "label": "延伸率(%)", "bigger_better": True},
            {"key": "density", "label": "密度(g/cm³)", "bigger_better": False},
        ]

        # 计算每项指标的最优值
        metric_bests = {}
        for met in _METRICS:
            k = met["key"]
            vals = [float(t.get(k) or 0) for t in targets if t.get(k) is not None]
            if not vals:
                continue
            metric_bests[k] = max(vals) if met["bigger_better"] else min(vals)

        # 标注每条记录的指标是否为最优
        items = []
        for t in targets:
            highlights = {}
            for met in _METRICS:
                k = met["key"]
                v = t.get(k)
                if v is None or k not in metric_bests:
                    highlights[k] = "normal"
                elif float(v) == metric_bests[k]:
                    highlights[k] = "best"
                else:
                    highlights[k] = "normal"
            items.append({**t, "_highlights": highlights})

        # 综合评分(基于指标的归一化叠加,仅做参考)
        scores = []
        for t in items:
            score = 0
            for met in _METRICS:
                k = met["key"]
                v = t.get(k)
                best = metric_bests.get(k)
                if v is None or best is None or best == 0:
                    continue
                ratio = float(v) / best if met["bigger_better"] else best / float(v)
                score += min(ratio, 1.0)
            scores.append({"name": t.get("name"), "score": round(score, 2)})
        scores.sort(key=lambda x: x["score"], reverse=True)

        return ok({
            "items": items,
            "metrics": _METRICS,
            "bests": metric_bests,
            "ranking": scores,
            "hint": f"已对比 {len(targets)} 种材料,{scores[0]['name'] if scores else '-'} 综合最优"
        })
    except Exception:
        logger.exception("[smart] compare-materials 失败")
        return fail("对比失败", 500)


@bp.route("/material-insight", methods=["GET"])
def material_insight():
    """根据材料参数生成智能解读建议

    Query:
        name: 材料名
    """
    try:
        name = request.args.get("name", "")
        db = get_db()
        if not db or not name:
            return ok({"insights": [], "hint": "请提供材料名"})

        all_mats = db.get_all_materials() if hasattr(db, "get_all_materials") else []
        target = None
        for m in all_mats:
            if (m.get("name") or m.get("code")) == name:
                target = m
                break

        if not target:
            return ok({"insights": [], "hint": f"未找到材料 {name}"})

        insights = []
        shear = float(target.get("shear_strength") or 0)
        tensile = float(target.get("tensile_strength") or 0)
        density = float(target.get("density") or 0)
        category = target.get("category", "")

        # 强度评估
        if shear > 0:
            if shear >= 500:
                insights.append({"level": "success", "icon": "trending-up", "title": "高强度材料",
                                 "desc": f"抗剪强度 {shear}MPa,适合承载/耐磨件"})
            elif shear >= 300:
                insights.append({"level": "info", "icon": "activity", "title": "中等强度",
                                 "desc": f"抗剪强度 {shear}MPa,通用结构件可用"})
            else:
                insights.append({"level": "warning", "icon": "trending-down", "title": "低强度材料",
                                 "desc": f"抗剪强度 {shear}MPa,仅适合轻载/导电场景"})

        # 抗拉强度评估
        if tensile > 0:
            if tensile >= 600:
                insights.append({"level": "success", "icon": "zap", "title": "超高抗拉",
                                 "desc": f"抗拉强度 {tensile}MPa,承载/抗疲劳场景适用"})
            elif tensile >= 300:
                insights.append({"level": "info", "icon": "zap", "title": "抗拉中等",
                                 "desc": f"抗拉强度 {tensile}MPa,常规结构承载可用"})
            else:
                insights.append({"level": "warning", "icon": "zap", "title": "抗拉偏低",
                                 "desc": f"抗拉强度 {tensile}MPa,承载场景需校核强度"})

        # 成形性评估(基于延伸率)
        elong = float(target.get("elongation") or 0)
        if elong > 0:
            if elong >= 30:
                insights.append({"level": "success", "icon": "check-circle", "title": "成形性优",
                                 "desc": f"延伸率 {elong}%,适合深拉伸/复杂弯曲"})
            elif elong >= 15:
                insights.append({"level": "info", "icon": "info", "title": "成形性中",
                                 "desc": f"延伸率 {elong}%,常规成形可用"})
            else:
                insights.append({"level": "warning", "icon": "alert-triangle", "title": "成形性差",
                                 "desc": f"延伸率 {elong}%,需注意开裂风险,增大弯曲半径"})

        # 应用场景反推
        _APPLY_MAP = {
            "copper": "端子/连接器/导电件",
            "steel": "家电支架/结构件/外壳",
            "stainless": "精密件/外观件/耐腐件",
            "aluminum": "轻量化件/3C 外壳",
            "spring": "弹片/接触件/弹簧"
        }
        apply_text = _APPLY_MAP.get(category, "通用结构件")
        insights.append({"level": "info", "icon": "target", "title": "推荐应用",
                         "desc": f"基于分类 {category},推荐用于 {apply_text}"})

        # 成本评估(基于密度和分类粗略估算)
        _COST_BASE = {"copper": "中高", "steel": "低", "stainless": "中高", "aluminum": "中", "spring": "中"}
        cost_level = _COST_BASE.get(category, "中")
        insights.append({"level": "info", "icon": "dollar-sign", "title": "成本评估",
                         "desc": f"材料成本{cost_level},密度 {density} g/cm³"})

        return ok({
            "name": name,
            "insights": insights,
            "material": target,
            "hint": f"{name} 智能解读 · 共 {len(insights)} 条建议"
        })
    except Exception:
        logger.exception("[smart] material-insight 失败")
        return fail("解读失败", 500)
