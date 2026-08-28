"""
应用路径管理模块
统一处理开发环境和 PyInstaller 打包后的路径差异。
当 AppData 不可写时，自动回退到项目本地 _data/ 目录。
"""

import os
import sys
import tempfile
from pathlib import Path


def get_app_root() -> str:
    """获取应用根目录
    - 开发环境: 项目根目录
    - PyInstaller 打包: sys._MEIPASS (临时解压目录)
    """
    if getattr(sys, 'frozen', False):
        return getattr(sys, '_MEIPASS', os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _is_writable_dir(dir_path: str) -> bool:
    """检测目录是否可写（通过创建临时文件验证）"""
    try:
        os.makedirs(dir_path, exist_ok=True)
        test_file = os.path.join(dir_path, ".writable_test")
        with open(test_file, "w") as f:
            f.write("test")
        os.remove(test_file)
        return True
    except (OSError, IOError, PermissionError):
        return False


def _get_local_fallback_dir() -> str:
    """获取项目本地回退数据目录"""
    app_root = get_app_root()
    local_dir = os.path.join(app_root, "_data")
    return local_dir


def get_user_data_dir() -> str:
    """获取用户数据目录（配置文件、数据库、日志等）
    优先使用 %APPDATA%/StampDesignToolkit，
    不可写时回退到项目本地 _data/ 目录。
    """
    # 优先尝试 AppData
    app_data = os.environ.get("APPDATA", os.path.expanduser("~"))
    data_dir = os.path.join(app_data, "StampDesignToolkit")

    if _is_writable_dir(data_dir):
        return data_dir

    # 回退到项目本地目录
    fallback = _get_local_fallback_dir()
    if _is_writable_dir(fallback):
        return fallback

    # 最后尝试系统临时目录
    tmp_dir = os.path.join(tempfile.gettempdir(), "StampDesignToolkit")
    os.makedirs(tmp_dir, exist_ok=True)
    return tmp_dir


def get_config_path() -> str:
    """获取配置文件路径"""
    return os.path.join(get_user_data_dir(), "config.json")


def get_secret_key_path() -> str:
    """获取加密密钥文件路径"""
    return os.path.join(get_user_data_dir(), ".secret_key")


def get_db_path(filename: str = "calculation_history.db") -> str:
    """获取数据库文件路径"""
    return os.path.join(get_user_data_dir(), filename)


def get_log_dir() -> str:
    """获取日志目录路径"""
    log_dir = os.path.join(get_user_data_dir(), "logs")
    os.makedirs(log_dir, exist_ok=True)
    return log_dir


def get_resource_path(relative_path: str) -> str:
    """获取资源文件路径（打包后从 sys._MEIPASS 读取）
    用于只读资源文件，如图标、配置模板、语言包等。
    """
    app_root = get_app_root()
    return os.path.join(app_root, relative_path)


def get_drawings_dir() -> str:
    """获取图纸目录路径"""
    drawings_dir = os.path.join(get_user_data_dir(), "drawings")
    os.makedirs(drawings_dir, exist_ok=True)
    return drawings_dir


def get_exports_dir() -> str:
    """获取导出文件目录路径"""
    exports_dir = os.path.join(get_user_data_dir(), "exports")
    os.makedirs(exports_dir, exist_ok=True)
    return exports_dir


def get_uploads_dir() -> str:
    """获取上传临时目录路径"""
    uploads_dir = os.path.join(get_user_data_dir(), "uploads")
    os.makedirs(uploads_dir, exist_ok=True)
    return uploads_dir


def get_backups_dir() -> str:
    """获取备份目录路径"""
    backups_dir = os.path.join(get_user_data_dir(), "backups")
    os.makedirs(backups_dir, exist_ok=True)
    return backups_dir


def ensure_within_dir(target_path: str, base_dir: str) -> str:
    """确保 target_path 严格位于 base_dir 内部，返回解析后的绝对路径。

    用于防御路径穿越（Path Traversal）攻击：拒绝包含 ``..``、绝对路径逃逸、
    符号链接逃逸、跨盘符等输入。

    Args:
        target_path: 待校验的路径。可以是相对路径（相对于 ``base_dir`` 解析）
            或绝对路径。
        base_dir: 允许的根目录（绝对路径）。target_path 必须位于该目录内。

    Returns:
        解析后的绝对路径（字符串）。

    Raises:
        ValueError: ``target_path`` 不在 ``base_dir`` 内、参数为空、或路径
            解析失败（如跨盘符无法比较）。
    """
    if not target_path or not base_dir:
        raise ValueError("路径参数不能为空")

    try:
        base = Path(base_dir).resolve(strict=False)
        target = Path(target_path)
        if not target.is_absolute():
            # 相对路径以 base_dir 为根解析，防止相对于当前工作目录逃逸
            target = base / target
        target = target.resolve(strict=False)
    except (OSError, RuntimeError) as e:
        raise ValueError(f"路径解析失败: {e}")

    # 使用 commonpath 而非 startswith，避免 /foo/barbaz 被误判为 /foo/bar 的子路径
    try:
        common = os.path.commonpath([str(base), str(target)])
    except ValueError:
        # Windows 跨盘符或不同盘符时 commonpath 抛 ValueError
        raise ValueError("路径不在允许范围内（不同盘符）")

    if os.path.normcase(common) != os.path.normcase(str(base)):
        raise ValueError(
            f"路径越界: 目标路径不在允许目录内"
        )

    return str(target)