"""AI 集成蓝图 —— /api/ai/*

封装 AIService：对话（含 SSE 流式）/提示词/会话/CAD智能辅助

输入验证：
  - message 最长 10000 字符（防止超长输入导致 LLM API 成本失控）
  - intent  最长 1000 字符
  - drawing_id 必须为正整数
"""

from __future__ import annotations

import json
import logging

from flask import Blueprint, Response, request, stream_with_context

from webapp.response import fail, ok

logger = logging.getLogger(__name__)
bp = Blueprint("ai", __name__)

# 输入长度上限（防止超长输入导致 LLM API 成本失控或超时）
_MAX_MESSAGE_LEN = 10000
_MAX_INTENT_LEN = 1000


def _service():
    from app.mvvm.services import ServiceLocator
    return ServiceLocator.get("ai")


# ------------------------------------------------------------------
# 对话
# ------------------------------------------------------------------
@bp.route("/chat", methods=["POST"])
def chat():
    data = request.get_json(silent=True) or {}
    message = data.get("message", "")
    context = data.get("context", {})
    if not message:
        return fail("message 不能为空")
    if len(message) > _MAX_MESSAGE_LEN:
        return fail(f"message 过长（上限 {_MAX_MESSAGE_LEN} 字符）", 400)
    try:
        reply = _service().chat(message, context)
        return ok({"reply": reply})
    except Exception:
        logger.exception("AI 对话失败")
        return fail("AI 对话失败", 500)


@bp.route("/chat/stream", methods=["POST"])
def chat_stream():
    """SSE 流式对话

    响应 Content-Type: text/event-stream
    每行格式: data: {"chunk":"..."}\\n\\n
    结尾: data: {"done":true}\\n\\n
    """
    data = request.get_json(silent=True) or {}
    message = data.get("message", "")
    context = data.get("context", {})
    if not message:
        return fail("message 不能为空")
    if len(message) > _MAX_MESSAGE_LEN:
        return fail(f"message 过长（上限 {_MAX_MESSAGE_LEN} 字符）", 400)

    service = _service()

    def generate():
        try:
            for chunk in service.chat_stream(message, context):
                if chunk is None:
                    continue
                payload = json.dumps({"chunk": str(chunk)}, ensure_ascii=False)
                yield f"data: {payload}\n\n"
            yield f"data: {json.dumps({'done': True})}\n\n"
        except Exception:
            # 安全修正：详细异常仅写日志，不向客户端暴露 str(e)
            # （可能含 API Key、内部路径、SQL 等敏感信息）
            logger.exception("AI 流式对话失败")
            err_payload = json.dumps(
                {"error": "AI 对话失败，请稍后重试或检查 API 配置"},
                ensure_ascii=False,
            )
            yield f"data: {err_payload}\n\n"

    return Response(
        stream_with_context(generate()),
        mimetype="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
            "Connection": "keep-alive",
        },
    )


# ------------------------------------------------------------------
# 提示词
# ------------------------------------------------------------------
@bp.route("/prompts", methods=["GET"])
def list_prompts():
    try:
        return ok(_service().get_prompts())
    except Exception:
        logger.exception("获取提示词失败")
        return fail("获取提示词失败", 500)


@bp.route("/prompts", methods=["POST"])
def add_prompt():
    data = request.get_json(silent=True) or {}
    try:
        new_id = _service().add_prompt(data)
        if new_id is None:
            return fail("添加提示词失败")
        return ok({"id": new_id})
    except Exception:
        logger.exception("添加提示词失败")
        return fail("添加提示词失败", 500)


@bp.route("/prompts/<int:pid>", methods=["DELETE"])
def delete_prompt(pid: int):
    try:
        return ok({"ok": _service().delete_prompt(pid)})
    except Exception:
        logger.exception("删除提示词失败")
        return fail("删除提示词失败", 500)


# ------------------------------------------------------------------
# 会话
# ------------------------------------------------------------------
@bp.route("/sessions", methods=["GET"])
def list_sessions():
    try:
        return ok(_service().get_sessions())
    except Exception:
        logger.exception("获取会话失败")
        return fail("获取会话失败", 500)


@bp.route("/sessions", methods=["POST"])
def create_session():
    data = request.get_json(silent=True) or {}
    title = data.get("title", "")
    try:
        new_id = _service().create_session(title)
        if new_id is None:
            return fail("创建会话失败")
        return ok({"id": new_id})
    except Exception:
        logger.exception("创建会话失败")
        return fail("创建会话失败", 500)


@bp.route("/sessions/<int:sid>", methods=["DELETE"])
def delete_session(sid: int):
    try:
        return ok({"ok": _service().delete_session(sid)})
    except Exception:
        logger.exception("删除会话失败")
        return fail("删除会话失败", 500)


# ------------------------------------------------------------------
# 快速问题建议
# ------------------------------------------------------------------

_QUICK_QUESTIONS = {
    "mold_design": [
        "如何选择合适的模具钢材料？",
        "冲裁力计算的关键参数有哪些？",
        "回弹补偿的常用方法是什么？",
        "级进模工位设计的注意事项",
        "模具寿命预估的经验公式",
    ],
    "stamping": [
        "冲压工艺方案如何选型？",
        "料厚公差对成形质量的影响",
        "如何优化排样提高材料利用率？",
    ],
    "cad": [
        "如何快速生成标准模架？",
        "AutoCAD 二次开发常用技巧",
        "冲头凹模配合间隙怎么定？",
    ],
}

@bp.route("/quick-questions", methods=["GET"])
def quick_questions():
    """获取指定场景的快速问题建议列表。"""
    scenario = request.args.get("scenario", "mold_design")
    questions = _QUICK_QUESTIONS.get(scenario, _QUICK_QUESTIONS["mold_design"])
    try:
        suggestion = _service().get_daily_tip() if hasattr(_service(), 'get_daily_tip') else None
    except Exception:
        suggestion = None
    return ok({
        "scenario": scenario,
        "questions": questions,
        "suggestion": suggestion,
    })


# ------------------------------------------------------------------
# CAD 智能辅助
# ------------------------------------------------------------------
@bp.route("/analyze-drawing", methods=["POST"])
def analyze_drawing():
    data = request.get_json(silent=True) or {}
    drawing_id = data.get("drawing_id")
    if drawing_id is None:
        return fail("drawing_id 不能为空")
    try:
        drawing_id = int(drawing_id)
    except (ValueError, TypeError):
        return fail("drawing_id 必须是正整数", 400)
    if drawing_id <= 0:
        return fail("drawing_id 必须大于 0", 400)
    try:
        return ok(_service().analyze_drawing(drawing_id))
    except Exception:
        logger.exception("AI 审图失败")
        return fail("AI 审图失败", 500)


@bp.route("/suggest-design", methods=["POST"])
def suggest_design():
    data = request.get_json(silent=True) or {}
    # 保留完整结构（含 calc_type）；服务层同时兼容嵌套/扁平两种格式
    params = data.get("params", data) if "calc_type" not in data else data
    try:
        return ok(_service().suggest_design(params))
    except Exception:
        logger.exception("AI 设计建议失败")
        return fail("AI 设计建议失败", 500)


@bp.route("/cad-command", methods=["POST"])
def cad_command():
    data = request.get_json(silent=True) or {}
    intent = data.get("intent", "")
    if not intent:
        return fail("intent 不能为空")
    if len(intent) > _MAX_INTENT_LEN:
        return fail(f"intent 过长（上限 {_MAX_INTENT_LEN} 字符）", 400)
    try:
        return ok({"command": _service().generate_cad_command(intent)})
    except Exception:
        logger.exception("AI CAD 命令生成失败")
        return fail("AI CAD 命令生成失败", 500)
