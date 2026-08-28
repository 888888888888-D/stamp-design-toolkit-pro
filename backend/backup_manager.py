"""
备份管理模块
提供数据库备份、恢复、列表和删除功能
"""

import hashlib
import os
import shutil
import sqlite3
import logging
from datetime import datetime
from typing import Optional

from core.app_paths import (
    get_user_data_dir, get_config_path, get_drawings_dir,
    ensure_within_dir
)

logger = logging.getLogger(__name__)


def _compute_file_sha256(path: str) -> str:
    """计算文件的 SHA256 哈希值（用于完整性校验）"""
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


class BackupManager:
    """备份管理器"""

    def __init__(self, backup_dir: str = None):
        if backup_dir is None:
            backup_dir = os.path.join(get_user_data_dir(), "backups")
        self._backup_dir = backup_dir
        self._ensure_backup_dir()

    def _ensure_backup_dir(self):
        os.makedirs(self._backup_dir, exist_ok=True)

    def _get_db_path(self) -> str:
        from backend.database import _get_db_path
        return _get_db_path()

    def create_backup(self, description: str = "") -> dict:
        """创建完整备份：数据库 + config.json + 图纸目录 + SHA256 校验

        安全策略（Sprint 1）：
          - **加密密钥 .secret_key 不再进备份包**：密钥应单独保管，
            避免随备份外泄导致历史加密数据可被解密。

        改进(P1-27, P1增强):
          - 使用 with 上下文管理器确保 sqlite3 连接始终被关闭
          - backup API 包裹在事务中，失败自动回滚
          - 备份完成后写入 .sha256 校验文件，恢复时用于完整性校验
        """
        db_path = self._get_db_path()
        if not os.path.exists(db_path):
            return {"error": "数据库文件不存在"}

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_name = f"backup_{timestamp}.db"
        backup_path = os.path.join(self._backup_dir, backup_name)
        # 同秒内多次创建备份时追加序号避免覆盖（Windows 文件锁+秒级时间戳冲突）
        if os.path.exists(backup_path):
            counter = 2
            while os.path.exists(backup_path):
                backup_name = f"backup_{timestamp}_{counter}.db"
                backup_path = os.path.join(self._backup_dir, backup_name)
                counter += 1

        try:
            # 1. 使用 with + 显式 close 包裹 sqlite3 连接，确保资源释放
            #    注意：sqlite3.Connection.__exit__ 仅 commit/rollback，不关闭连接，
            #    Windows 上会持有文件锁导致后续 os.remove 失败，必须显式 close()。
            src = sqlite3.connect(db_path)
            try:
                dst = sqlite3.connect(backup_path)
                try:
                    src.backup(dst)
                finally:
                    dst.close()
            finally:
                src.close()

            file_size = os.path.getsize(backup_path)

            # 1.5 写入 SHA256 校验文件（与数据库备份配对，恢复时校验）
            sha256_path = backup_path + ".sha256"
            sha256_hex = None
            try:
                sha256_hex = _compute_file_sha256(backup_path)
                with open(sha256_path, "w", encoding="utf-8") as f:
                    f.write(sha256_hex)
            except (OSError, IOError) as e:
                logger.warning(f"写入 SHA256 校验文件失败（不影响备份）: {e}")

            # 2. 加密密钥不再进备份包（安全考虑）
            #    密钥应单独保管（如离线介质），避免随备份外泄导致历史加密数据可被解密。

            # 3. 备份配置文件
            config_path = get_config_path()
            if os.path.exists(config_path):
                shutil.copy2(config_path, os.path.join(self._backup_dir, f"config_{timestamp}.json"))

            # 4. 备份图纸目录
            drawings_dir = get_drawings_dir()
            if os.path.exists(drawings_dir):
                drawings_backup = os.path.join(self._backup_dir, f"drawings_{timestamp}")
                shutil.copytree(drawings_dir, drawings_backup, dirs_exist_ok=True)

            # 记录到数据库
            from backend.database import get_db
            db = get_db()
            conn = db.get_connection()
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO backups (backup_path, file_size, description) VALUES (?, ?, ?)",
                (backup_path, file_size, description)
            )
            conn.commit()

            return {
                "id": cursor.lastrowid,
                "backup_path": backup_path,
                "file_size": file_size,
                "description": description,
                "sha256": sha256_hex,
                "created_at": datetime.now().isoformat(),
                "message": "备份创建成功（含数据库/配置/图纸 + SHA256 校验，不含密钥）"
            }
        except Exception as e:
            logger.error("备份创建失败", exc_info=True)
            # 清理可能产生的不完整备份文件
            if os.path.exists(backup_path):
                try:
                    os.remove(backup_path)
                except OSError:
                    pass
            return {"error": "备份创建失败"}

    def restore_backup(self, backup_path: str) -> dict:
        """安全恢复备份：先校验完整性，再备份当前库，最后恢复

        改进(P1-28, P1增强, Sprint 1):
          - **路径穿越防护**：backup_path 必须位于备份目录内
          - SQLite PRAGMA integrity_check（逻辑一致性）
          - SHA256 校验文件比对（防篡改/传输损坏）— 当 .sha256 文件存在时强制校验
          - 使用 with 上下文管理器确保资源释放
          - 密钥不再随备份恢复（与 create_backup 对齐）
        """
        if not backup_path:
            return {"error": "备份路径不能为空"}

        # 路径穿越防护：backup_path 必须严格位于备份目录内
        try:
            backup_path = ensure_within_dir(backup_path, self._backup_dir)
        except ValueError as e:
            logger.warning(f"恢复备份路径校验失败: {e}")
            return {"error": "备份路径不合法"}

        if not os.path.exists(backup_path):
            return {"error": "备份文件不存在"}

        db_path = self._get_db_path()

        try:
            # 1. 校验备份文件完整性：SQLite 内置 PRAGMA
            #    显式 close 释放文件锁（Windows）
            test_conn = sqlite3.connect(backup_path)
            try:
                integrity_result = test_conn.execute("PRAGMA integrity_check").fetchone()[0]
            finally:
                test_conn.close()
            if integrity_result != "ok":
                return {"error": f"备份文件损坏，SQLite 完整性检查失败: {integrity_result}"}

            # 1.5 SHA256 完整性校验（如校验文件存在则强制比对）
            sha256_path = backup_path + ".sha256"
            if os.path.exists(sha256_path):
                try:
                    with open(sha256_path, "r", encoding="utf-8") as f:
                        expected_sha = f.read().strip()
                    actual_sha = _compute_file_sha256(backup_path)
                    if expected_sha != actual_sha:
                        logger.error(
                            f"备份文件 SHA256 校验失败: 期望 {expected_sha[:16]}..., 实际 {actual_sha[:16]}..."
                        )
                        return {"error": "备份文件 SHA256 校验失败，文件可能被篡改或损坏"}
                    logger.info("备份文件 SHA256 校验通过")
                except (OSError, IOError) as e:
                    logger.warning(f"读取 SHA256 校验文件失败，跳过该校验: {e}")

            # 2. 备份当前生产库（防止恢复失败丢数据）
            pre_restore_path = None
            if os.path.exists(db_path):
                pre_restore_dir = os.path.join(self._backup_dir, "pre_restore")
                os.makedirs(pre_restore_dir, exist_ok=True)
                pre_restore_path = os.path.join(
                    pre_restore_dir,
                    f"pre_restore_{datetime.now().strftime('%Y%m%d_%H%M%S')}.db"
                )
                shutil.copy2(db_path, pre_restore_path)
                logger.info(f"恢复前已备份当前库到: {pre_restore_path}")

            # 3. 关闭当前数据库连接
            from backend.database import get_db
            db = get_db()
            db.close()

            # 4. 恢复备份（显式 close 释放文件锁，Windows 兼容）
            try:
                dst = sqlite3.connect(db_path)
                try:
                    src = sqlite3.connect(backup_path)
                    try:
                        src.backup(dst)
                    finally:
                        src.close()
                finally:
                    dst.close()
            except Exception:
                # 恢复失败：尝试用 pre_restore 备份回滚
                logger.error("备份恢复失败，尝试回滚到恢复前状态")
                if pre_restore_path and os.path.exists(pre_restore_path):
                    try:
                        shutil.copy2(pre_restore_path, db_path)
                        logger.info("已回滚到恢复前的数据库")
                    except OSError as rollback_err:
                        logger.error(f"回滚失败: {rollback_err}")
                raise

            # 5. 恢复配套的配置文件和图纸目录（不再恢复密钥）
            timestamp_match = ""
            base_name = os.path.basename(backup_path)  # backup_YYYYMMDD_HHMMSS.db
            if base_name.startswith("backup_") and base_name.endswith(".db"):
                timestamp_match = base_name[7:-3]  # 提取时间戳

            if timestamp_match:
                config_backup = os.path.join(self._backup_dir, f"config_{timestamp_match}.json")
                if os.path.exists(config_backup):
                    shutil.copy2(config_backup, get_config_path())
                    logger.info("已恢复配置文件")

                drawings_backup = os.path.join(self._backup_dir, f"drawings_{timestamp_match}")
                if os.path.exists(drawings_backup):
                    drawings_dir = get_drawings_dir()
                    if os.path.exists(drawings_dir):
                        shutil.rmtree(drawings_dir)
                    shutil.copytree(drawings_backup, drawings_dir)
                    logger.info("已恢复图纸目录")

            return {
                "backup_path": backup_path,
                "restored_to": db_path,
                "restored_at": datetime.now().isoformat(),
                "integrity_check": "passed",
                "message": "备份恢复成功（含 SQLite + SHA256 双重校验，密钥需独立配置）"
            }
        except Exception:
            logger.error("备份恢复失败", exc_info=True)
            return {"error": "备份恢复失败"}

    def list_backups(self) -> list:
        """列出备份"""
        if not os.path.exists(self._backup_dir):
            return []

        backups = []
        for filename in os.listdir(self._backup_dir):
            if filename.endswith('.db'):
                filepath = os.path.join(self._backup_dir, filename)
                stat = os.stat(filepath)
                backups.append({
                    "filename": filename,
                    "path": filepath,
                    "size": stat.st_size,
                    "created_at": datetime.fromtimestamp(stat.st_ctime).isoformat()
                })

        backups.sort(key=lambda x: x["created_at"], reverse=True)
        return backups

    def delete_backup(self, backup_id: int = None,
                      backup_path: str = None) -> dict:
        """删除备份

        安全策略（Sprint 1）：
          - **路径穿越防护**：backup_path 必须位于备份目录内
          - **文件类型白名单**：仅允许删除 .db 和 .sha256 文件
        """
        if backup_id:
            from backend.database import get_db
            db = get_db()
            conn = db.get_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT backup_path FROM backups WHERE id = ?", (backup_id,))
            row = cursor.fetchone()
            if not row:
                return {"error": "备份记录不存在"}
            backup_path = row["backup_path"]
            cursor.execute("DELETE FROM backups WHERE id = ?", (backup_id,))
            conn.commit()

        if backup_path:
            # 路径穿越防护：仅允许删除备份目录内的文件
            try:
                backup_path = ensure_within_dir(backup_path, self._backup_dir)
            except ValueError as e:
                logger.warning(f"删除备份路径校验失败: {e}")
                return {"error": "备份路径不合法"}

            # 文件类型白名单：仅允许删除 .db 和 .sha256 文件
            base_name = os.path.basename(backup_path)
            if not (base_name.endswith(".db") or base_name.endswith(".sha256")):
                return {"error": "仅允许删除备份文件（.db/.sha256）"}

            if os.path.exists(backup_path):
                os.remove(backup_path)
                return {"backup_path": backup_path, "message": "备份已删除"}
            return {"error": "备份文件不存在"}

        return {"error": "请提供 backup_id 或 backup_path"}