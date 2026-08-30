"""智能化 API 子蓝图 —— 统计洞察与系统诊断 /api/smart/*

从原 smart.py 拆分,端点清单:
    GET/POST /diagnose         系统一键诊断(数据库/磁盘/AI/日志)
    POST/GET  /fix-suggestion  修复建议
    POST      /auto-fix        自动修复执行
    GET      /statistics-insights  统计智能洞察
"""

from __future__ import annotations

import logging
import os
import shutil
from datetime import datetime, timedelta

from flask import Blueprint, request

from webapp.api.smart_knowledge import get_db
from webapp.response import fail, ok, parse_int_arg

logger = logging.getLogger(__name__)
bp = Blueprint("smart_diagnose", __name__)


@bp.route("/statistics-insights", methods=["GET"])
def statistics_insights():
    """生成统计洞察文案(异常识别 + 趋势建议)

    Query:
        days: 统计周期(默认 30)
    """
    try:
        days, err = parse_int_arg("days", 30, min_val=1, max_val=365)
        if err:
            return fail(err, 400)
        insights: list[dict] = []

        # 从 history_service 取趋势数据
        try:
            from app.mvvm.services import ServiceLocator
            svc = ServiceLocator.get("history")
            trends = svc.analyze_trends(days) if svc else []
            # 简单异常识别:计算次数突增/突降
            if isinstance(trends, list) and len(trends) >= 2:
                recent_avg = sum(t.get("count", 0) for t in trends[-3:]) / min(3, len(trends))
                older_avg = sum(t.get("count", 0) for t in trends[:-3]) / max(1, len(trends) - 3)
                if older_avg > 0:
                    change = (recent_avg - older_avg) / older_avg
                    if change > 0.3:
                        insights.append({
                            "level": "info", "icon": "trending-up",
                            "title": "计算活动上升",
                            "desc": f"近 3 天计算次数较前期上升 {int(change*100)}%,设计活动密集"
                        })
                    elif change < -0.3:
                        insights.append({
                            "level": "warning", "icon": "trending-down",
                            "title": "计算活动下降",
                            "desc": f"近 3 天计算次数较前期下降 {int(abs(change)*100)}%,建议检查项目进度"
                        })
        except Exception as e:
            logger.debug(f"[smart] 取趋势失败: {e}")

        # 静态洞察(基于天数)
        insights.append({
            "level": "info", "icon": "lightbulb",
            "title": "周期建议",
            "desc": f"过去 {days} 天的设计活动已汇总,建议每月初回顾统计趋势"
        })

        # 数据库大小检查
        try:
            db = get_db()
            if db:
                count = db.get_calculation_count() if hasattr(db, "get_calculation_count") else 0
                if count > 10000:
                    insights.append({
                        "level": "warning", "icon": "database",
                        "title": "历史记录过多",
                        "desc": f"当前共 {count} 条历史,建议归档 6 个月以前的记录以提升性能"
                    })
                else:
                    insights.append({
                        "level": "success", "icon": "check-circle",
                        "title": "数据规模正常",
                        "desc": f"当前共 {count} 条历史记录,性能良好"
                    })
        except Exception:
            pass

        return ok({"insights": insights, "days": days})
    except Exception:
        logger.exception("[smart] statistics-insights 失败")
        return fail("生成洞察失败", 500)


@bp.route("/diagnose", methods=["GET"])
def diagnose():
    """系统一键诊断:数据库/磁盘/AI/日志

    返回各子系统健康度 + 问题列表
    """
    try:
        checks = []

        # 1. 数据库检查
        db_ok = False
        db_msg = ""
        try:
            db = get_db()
            if db:
                count = db.get_calculation_count() if hasattr(db, "get_calculation_count") else 0
                db_ok = True
                db_msg = f"正常 · {count} 条记录"
            else:
                db_msg = "数据库连接失败"
        except Exception as e:
            db_msg = f"异常: {e}"
        checks.append({"key": "database", "label": "数据库", "ok": db_ok, "msg": db_msg, "severity": "critical" if not db_ok else "ok"})

        # 2. 磁盘空间检查(APPDATA 目录)
        disk_ok = False
        disk_msg = ""
        try:
            from core.app_paths import get_user_data_dir
            data_dir = get_user_data_dir()
            usage = shutil.disk_usage(data_dir)
            free_gb = usage.free / (1024 ** 3)
            total_gb = usage.total / (1024 ** 3)
            disk_ok = free_gb > 1
            disk_msg = f"{free_gb:.1f}GB 可用 / 共 {total_gb:.1f}GB"
        except Exception as e:
            disk_msg = f"检查失败: {e}"
        checks.append({"key": "disk", "label": "磁盘空间", "ok": disk_ok, "msg": disk_msg, "severity": "critical" if not disk_ok else "ok"})

        # 3. AI 配置检查
        ai_ok = False
        ai_msg = ""
        try:
            from core.config_manager import ConfigManager
            cfg = ConfigManager().as_dict()
            llm = (cfg.get("llm") or {})
            provider = llm.get("provider", "")
            api_key = llm.get("api_key", "")
            if provider and api_key:
                ai_ok = True
                ai_msg = f"已配置 {provider}"
            else:
                ai_msg = "未配置 LLM,AI 功能不可用"
        except Exception as e:
            ai_msg = f"检查失败: {e}"
        checks.append({"key": "ai", "label": "AI 配置", "ok": ai_ok, "msg": ai_msg, "severity": "warning" if not ai_ok else "ok"})

        # 4. 日志检查
        log_ok = False
        log_msg = ""
        try:
            from core.app_paths import get_user_data_dir
            log_dir = os.path.join(get_user_data_dir(), "logs")
            if os.path.isdir(log_dir):
                log_files = [f for f in os.listdir(log_dir) if f.endswith(".log")]
                total_size = sum(os.path.getsize(os.path.join(log_dir, f)) for f in log_files)
                size_mb = total_size / (1024 * 1024)
                log_ok = size_mb < 100
                log_msg = f"{len(log_files)} 个文件 / {size_mb:.1f}MB"
            else:
                log_msg = "日志目录不存在"
        except Exception as e:
            log_msg = f"检查失败: {e}"
        checks.append({"key": "logs", "label": "日志", "ok": log_ok, "msg": log_msg, "severity": "warning" if not log_ok else "ok"})

        # 计算总分
        severity_weight = {"ok": 0, "warning": 10, "critical": 25}
        score = max(0, 100 - sum(severity_weight.get(c["severity"], 0) for c in checks))

        return ok({
            "score": score,
            "checks": checks,
            "summary": f"系统健康度 {score}/100 · {sum(1 for c in checks if c['ok'])}/{len(checks)} 项正常"
        })
    except Exception:
        logger.exception("[smart] diagnose 失败")
        return fail("诊断失败", 500)


@bp.route("/fix-suggestion", methods=["POST", "GET"])
def fix_suggestion():
    """根据问题 key 返回修复建议

    Body/Query:
        issue: 问题 key(database_locked/disk_full/ai_unconfigured/log_bloat)
    """
    try:
        if request.method == "POST":
            data = request.get_json(silent=True) or {}
            issue = data.get("issue", "")
        else:
            issue = request.args.get("issue", "")

        _FIXES = {
            "database_locked": {
                "label": "数据库锁定",
                "diagnosis": "WAL/SHM 文件可能残留,导致 SQLite 锁定",
                "steps": [
                    "关闭所有正在使用数据库的进程",
                    "删除 calculation_history.db-shm 和 calculation_history.db-wal",
                    "重启应用"
                ],
                "auto_fixable": False,
                "severity": "critical"
            },
            "disk_full": {
                "label": "磁盘空间不足",
                "diagnosis": "可用空间低于 1GB,可能影响数据库写入",
                "steps": [
                    "清理日志:删除 30 天前的 mold_studio.log.* 文件",
                    "清理备份:删除 90 天前的 .bak 文件",
                    "清空浏览器缓存"
                ],
                "auto_fixable": True,
                "severity": "critical"
            },
            "ai_unconfigured": {
                "label": "AI 未配置",
                "diagnosis": "未配置 LLM 提供商和 API Key,AI 功能不可用",
                "steps": [
                    "进入 AI 设置页面",
                    "选择 LLM 提供商(推荐 DeepSeek 性价比高)",
                    "填入 API Key",
                    "点击测试连接"
                ],
                "auto_fixable": False,
                "severity": "warning"
            },
            "log_bloat": {
                "label": "日志过大",
                "diagnosis": "日志文件超过 100MB,影响启动速度",
                "steps": [
                    "归档旧日志到 logs/archive/",
                    "压缩 7 天前的日志",
                    "调整日志级别为 WARNING"
                ],
                "auto_fixable": True,
                "severity": "warning"
            }
        }
        fix = _FIXES.get(issue)
        if not fix:
            return fail(f"未知问题: {issue}", 404)
        return ok({"issue": issue, **fix})
    except Exception:
        logger.exception("[smart] fix-suggestion 失败")
        return fail("获取修复建议失败", 500)


@bp.route("/auto-fix", methods=["POST"])
def auto_fix():
    """执行自动修复

    Body:
        issue: 问题 key(仅支持 auto_fixable=True 的)
    """
    try:
        data = request.get_json(silent=True) or {}
        issue = data.get("issue", "")
        result = {"issue": issue, "fixed": False, "msg": ""}

        if issue == "log_bloat":
            try:
                from core.app_paths import get_user_data_dir
                log_dir = os.path.join(get_user_data_dir(), "logs")
                archive_dir = os.path.join(log_dir, "archive")
                os.makedirs(archive_dir, exist_ok=True)
                moved = 0
                cutoff = datetime.now() - timedelta(days=7)
                for f in os.listdir(log_dir):
                    if not f.endswith(".log") and not f.endswith(".log.*"):
                        continue
                    fp = os.path.join(log_dir, f)
                    if os.path.isfile(fp):
                        mtime = datetime.fromtimestamp(os.path.getmtime(fp))
                        if mtime < cutoff:
                            shutil.move(fp, os.path.join(archive_dir, f))
                            moved += 1
                result["fixed"] = True
                result["msg"] = f"已归档 {moved} 个旧日志到 archive/"
            except Exception as e:
                result["msg"] = f"归档失败: {e}"

        elif issue == "disk_full":
            try:
                from core.app_paths import get_user_data_dir
                log_dir = os.path.join(get_user_data_dir(), "logs")
                backup_dir = os.path.join(get_user_data_dir(), "backups")
                freed = 0
                for d in (log_dir, backup_dir):
                    if not os.path.isdir(d):
                        continue
                    cutoff = datetime.now() - timedelta(days=90)
                    for f in os.listdir(d):
                        fp = os.path.join(d, f)
                        if os.path.isfile(fp):
                            mtime = datetime.fromtimestamp(os.path.getmtime(fp))
                            if mtime < cutoff and (f.endswith(".bak") or ".log." in f):
                                size = os.path.getsize(fp)
                                os.remove(fp)
                                freed += size
                result["fixed"] = True
                result["msg"] = f"已清理 {freed / (1024*1024):.1f}MB 旧文件"
            except Exception as e:
                result["msg"] = f"清理失败: {e}"
        else:
            result["msg"] = "该问题不支持自动修复,请参考修复建议手动处理"

        return ok(result)
    except Exception:
        logger.exception("[smart] auto-fix 失败")
        return fail("自动修复失败", 500)
