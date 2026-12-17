"""系统管理服务 —— 封装 backend.system_manager / backup_manager / export_engine / report_generator / notification_manager / review_manager / auth_manager / update_checker"""

from __future__ import annotations

from typing import Any

from core.logger import logger


class SystemService:
    """系统管理服务"""

    def __init__(self) -> None:
        self._system_mgr = None
        self._backup_mgr = None
        self._export_engine = None
        self._report_gen = None
        self._notification_mgr = None
        self._review_mgr = None
        self._auth_mgr = None
        self._config_mgr = None

    @property
    def system_manager(self):
        if self._system_mgr is None:
            try:
                from backend.system_manager import SystemManager
                self._system_mgr = SystemManager()
            except Exception:
                logger.exception("初始化 SystemManager 失败")
        return self._system_mgr

    @property
    def backup_manager(self):
        if self._backup_mgr is None:
            try:
                from backend.backup_manager import BackupManager
                self._backup_mgr = BackupManager()
            except Exception:
                logger.exception("初始化 BackupManager 失败")
        return self._backup_mgr

    @property
    def export_engine(self):
        if self._export_engine is None:
            try:
                from backend.export_engine import ExportEngine
                self._export_engine = ExportEngine()
            except Exception:
                logger.exception("初始化 ExportEngine 失败")
        return self._export_engine

    @property
    def report_generator(self):
        if self._report_gen is None:
            try:
                from backend.report_generator import ReportGenerator
                self._report_gen = ReportGenerator()
            except Exception:
                logger.exception("初始化 ReportGenerator 失败")
        return self._report_gen

    @property
    def notification_manager(self):
        if self._notification_mgr is None:
            try:
                from backend.notification_manager import NotificationManager
                self._notification_mgr = NotificationManager()
            except Exception:
                logger.exception("初始化 NotificationManager 失败")
        return self._notification_mgr

    @property
    def review_manager(self):
        if self._review_mgr is None:
            try:
                from backend.review_manager import ReviewManager
                self._review_mgr = ReviewManager()
            except Exception:
                logger.exception("初始化 ReviewManager 失败")
        return self._review_mgr

    @property
    def auth_manager(self):
        if self._auth_mgr is None:
            try:
                from backend.auth_manager import AuthManager
                self._auth_mgr = AuthManager()
            except Exception:
                logger.exception("初始化 AuthManager 失败")
        return self._auth_mgr

    # ------------------------------------------------------------------
    # 系统参数（ConfigManager 桥接）
    # 修复：原先调用 SystemManager 不存在的 get_params/update_params 方法，
    # 静默返回空——导致 AI 设置页保存的 API Key 全部丢失。
    # 现在 config.json（ConfigManager）是唯一持久化源，读写均走此处。
    # ------------------------------------------------------------------
    _AI_FIELD_MAP = {  # 前端 ai_config 字段 → ConfigManager 键
        "provider": "ai_provider",
        "api_key": "ai_api_key",
        "base_url": "ai_api_url",
        "model": "ai_model",
        "temperature": "ai_temperature",
        "max_tokens": "ai_max_tokens",
        "timeout": "ai_timeout",
        "retry_count": "ai_retry_count",
        "execution_mode": "ai_execution_mode",
        "system_prompt": "ai_system_prompt",
    }

    @property
    def config_manager(self):
        if self._config_mgr is None:
            try:
                from core.config_manager import ConfigManager
                self._config_mgr = ConfigManager()
            except Exception:
                logger.exception("初始化 ConfigManager 失败")
        return self._config_mgr

    def get_system_params(self) -> dict:
        cm = self.config_manager
        if cm is None:
            return {}
        from core.config_manager import SENSITIVE_FIELDS
        data = cm.as_dict()
        # 敏感字段（API Key 等）永不以明文回传
        public = {k: v for k, v in data.items() if k not in SENSITIVE_FIELDS}

        provider = data.get("ai_provider", "deepseek") or "deepseek"
        api_key = data.get("ai_api_key", "") or data.get(f"{provider}_api_key", "") or ""
        public["ai_config"] = {
            "provider": provider,
            "api_key": "",               # 明文不回传，用 api_key_set 标记
            "api_key_set": bool(api_key),
            "base_url": data.get("ai_api_url", ""),
            "model": data.get("ai_model", ""),
            "temperature": data.get("ai_temperature", 0.7),
            "max_tokens": data.get("ai_max_tokens", 2048),
            "timeout": data.get("ai_timeout", 30),
            "retry_count": data.get("ai_retry_count", 3),
            "execution_mode": data.get("ai_execution_mode", "stream"),
            "system_prompt": data.get("ai_system_prompt", ""),
        }
        return public

    def update_system_params(self, params: dict) -> bool:
        cm = self.config_manager
        if cm is None or not isinstance(params, dict):
            return False
        try:
            data = dict(params)
            # ai_config 子对象 → 映射为 ai_* 键（空值表示保持不变）
            ai = data.pop("ai_config", None)
            if isinstance(ai, dict):
                for front_key, cfg_key in self._AI_FIELD_MAP.items():
                    v = ai.get(front_key)
                    if v is not None and v != "":
                        cm.set(cfg_key, v)
            # 其余扁平键直接写入 config.json
            for k, v in data.items():
                if k.startswith("_") or v is None:
                    continue
                cm.set(k, v)
            cm.save()
            return True
        except Exception:
            logger.exception("更新系统参数失败")
            return False

    # ------------------------------------------------------------------
    # 操作日志
    # ------------------------------------------------------------------
    def get_logs(self, limit: int = 100, level: str = "") -> list[dict]:
        try:
            if self.system_manager and hasattr(self.system_manager, "get_logs"):
                return self.system_manager.get_logs(limit=limit, level=level) or []
        except Exception:
            pass
        return []

    def clear_logs(self) -> bool:
        try:
            if self.system_manager and hasattr(self.system_manager, "clear_logs"):
                return self.system_manager.clear_logs()
        except Exception:
            pass
        return False

    # ------------------------------------------------------------------
    # 备份
    # ------------------------------------------------------------------
    def backup(self, dest_dir: str = "") -> str | None:
        """执行备份，返回备份文件路径"""
        try:
            if self.backup_manager and hasattr(self.backup_manager, "create_backup"):
                if dest_dir:
                    logger.warning(f"备份目录固定为默认备份目录，忽略 dest_dir={dest_dir!r}")
                result = self.backup_manager.create_backup()
                if result.get("error"):
                    logger.warning(f"备份失败: {result['error']}")
                    return None
                return result.get("backup_path")
        except Exception as e:
            logger.warning(f"备份失败: {e}")
        return None

    def restore(self, backup_path: str) -> bool:
        try:
            if self.backup_manager and hasattr(self.backup_manager, "restore_backup"):
                result = self.backup_manager.restore_backup(backup_path)
                if result.get("error"):
                    logger.warning(f"恢复备份失败: {result['error']}")
                    return False
                return True
        except Exception as e:
            logger.warning(f"恢复备份失败: {e}")
        return False

    def list_backups(self) -> list[dict]:
        try:
            if self.backup_manager and hasattr(self.backup_manager, "list_backups"):
                return self.backup_manager.list_backups() or []
        except Exception:
            return []

    def delete_backup(self, backup_id: int) -> bool:
        try:
            if self.backup_manager and hasattr(self.backup_manager, "delete_backup"):
                return self.backup_manager.delete_backup(backup_id)
        except Exception:
            return False

    # ------------------------------------------------------------------
    # 导出
    # ------------------------------------------------------------------
    def export(self, data: Any, file_path: str, fmt: str = "excel") -> bool:
        """导出数据到文件

        Args:
            data: dict / list / str 数据
            file_path: 目标文件路径
            fmt: 格式 excel / pdf / word / json
        """
        try:
            if self.export_engine is None:
                return False
            method_map = {
                "excel": "export_to_excel",
                "pdf": "export_to_pdf",
                "word": "export_to_word",
                "json": "export_to_json",
            }
            method_name = method_map.get(fmt)
            if method_name and hasattr(self.export_engine, method_name):
                method = getattr(self.export_engine, method_name)
                method(data, file_path)
                return True
        except Exception as e:
            logger.warning(f"导出失败 [{fmt}]: {e}")
        return False

    # ------------------------------------------------------------------
    # 报告生成
    # ------------------------------------------------------------------
    def generate_report(self, report_type: str, params: dict) -> str | None:
        """生成报告，返回文件路径"""
        try:
            if self.report_generator is None:
                return None
            method_map = {
                "calculation": "generate_calculation_report",
                "quotation": "generate_quotation_report",
                "project": "generate_project_report",
                "summary": "generate_summary_report",
            }
            method_name = method_map.get(report_type)
            if method_name and hasattr(self.report_generator, method_name):
                method = getattr(self.report_generator, method_name)
                return method(params)
        except Exception as e:
            logger.warning(f"生成报告失败 [{report_type}]: {e}")
        return None

    # ------------------------------------------------------------------
    # 通知
    # ------------------------------------------------------------------
    def get_notifications(self, limit: int = 50, unread_only: bool = False) -> list[dict]:
        try:
            if self.notification_manager and hasattr(self.notification_manager, "get_notifications"):
                return self.notification_manager.get_notifications(limit=limit, unread_only=unread_only) or []
        except Exception:
            return []

    def get_unread_count(self) -> int:
        try:
            if self.notification_manager and hasattr(self.notification_manager, "get_unread_count"):
                return self.notification_manager.get_unread_count() or 0
        except Exception:
            return 0

    def mark_read(self, notification_id: int) -> bool:
        try:
            if self.notification_manager and hasattr(self.notification_manager, "mark_read"):
                return self.notification_manager.mark_read(notification_id)
        except Exception:
            return False

    def send_notification(self, title: str, content: str, type: str = "info") -> bool:
        try:
            if self.notification_manager and hasattr(self.notification_manager, "send"):
                return self.notification_manager.send(title, content, type)
        except Exception:
            return False

    # ------------------------------------------------------------------
    # 审核
    # ------------------------------------------------------------------
    def submit_for_review(self, item_type: str, item_id: int, comment: str = "") -> bool:
        try:
            if self.review_manager and hasattr(self.review_manager, "submit"):
                return self.review_manager.submit(item_type, item_id, comment)
        except Exception:
            return False

    def approve(self, review_id: int, comment: str = "") -> bool:
        try:
            if self.review_manager and hasattr(self.review_manager, "approve"):
                return self.review_manager.approve(review_id, comment)
        except Exception:
            return False

    def reject(self, review_id: int, reason: str = "") -> bool:
        try:
            if self.review_manager and hasattr(self.review_manager, "reject"):
                return self.review_manager.reject(review_id, reason)
        except Exception:
            return False

    # ------------------------------------------------------------------
    # 认证
    # ------------------------------------------------------------------
    def login(self, username: str, password: str) -> dict:
        """登录，返回 dict（成功含 success=True/user；失败含 error/可选 locked）

        修正 P0-A1：原签名声明 -> bool，但 AuthManager.login 实际返回 dict，
        导致 `if not success:` 对非空 dict 永远为 False，错误密码也能登录。
        """
        try:
            if self.auth_manager and hasattr(self.auth_manager, "login"):
                result = self.auth_manager.login(username, password)
                if isinstance(result, dict):
                    return result
                # 兼容旧版返回 bool 的实现
                return {"success": bool(result)}
        except Exception:
            logger.exception("登录异常")
        return {"error": "登录服务异常"}

    def logout(self, token: str = None) -> None:
        """登出

        Args:
            token: 可选。如果提供，传递给 AuthManager 使该 token 立即失效。
        """
        try:
            if self.auth_manager and hasattr(self.auth_manager, "logout"):
                self.auth_manager.logout(token)
        except Exception:
            pass

    def check_permission(self, perm: str, token: str = None) -> bool:
        """权限检查 —— Fail-Closed：异常时一律拒绝

        基于请求携带的 Bearer token 解析用户后检查权限；
        未提供 token 或 token 无效时一律拒绝（False）。
        """
        try:
            if self.auth_manager is None:
                logger.error("auth_manager 未初始化，拒绝访问")
                return False
            if not token:
                return False
            user = self.auth_manager.get_user_by_token(token)
            if not user:
                return False
            return bool(self.auth_manager.check_permission(user, perm))
        except Exception:
            logger.exception("权限检查异常，拒绝访问")
            return False
