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
    # 系统参数
    # ------------------------------------------------------------------
    def get_system_params(self) -> dict:
        try:
            if self.system_manager and hasattr(self.system_manager, "get_params"):
                return self.system_manager.get_params() or {}
        except Exception:
            pass
        return {}

    def update_system_params(self, params: dict) -> bool:
        try:
            if self.system_manager and hasattr(self.system_manager, "update_params"):
                return self.system_manager.update_params(params)
        except Exception as e:
            logger.warning(f"更新系统参数失败: {e}")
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
            if self.backup_manager and hasattr(self.backup_manager, "backup"):
                return self.backup_manager.backup(dest_dir)
        except Exception as e:
            logger.warning(f"备份失败: {e}")
        return None

    def restore(self, backup_path: str) -> bool:
        try:
            if self.backup_manager and hasattr(self.backup_manager, "restore"):
                return self.backup_manager.restore(backup_path)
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

    def check_permission(self, perm: str) -> bool:
        """权限检查 —— Fail-Closed：异常时一律拒绝

        修正 P0-A2：原调用 self.auth_manager.check_permission(perm) 缺少 user 参数，
        抛 TypeError 被 except 吞掉后 return True（fail-open）。
        改为调用 check_current_user_permission（0 参版本，内部读取 _current_user）。
        """
        try:
            if self.auth_manager is None:
                logger.error("auth_manager 未初始化，拒绝访问")
                return False
            if hasattr(self.auth_manager, "check_current_user_permission"):
                return bool(self.auth_manager.check_current_user_permission(perm))
            logger.error("auth_manager 缺少 check_current_user_permission 方法，拒绝访问")
            return False
        except Exception:
            logger.exception("权限检查异常，拒绝访问")
            return False
