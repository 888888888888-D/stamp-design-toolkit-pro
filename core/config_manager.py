"""
配置管理器模块
管理 config.json 配置文件的读写，支持原子写入和敏感字段加密。
"""

import json
import logging
import os
import tempfile
import threading
from pathlib import Path
from typing import Any

from cryptography.fernet import Fernet

from core.app_paths import get_config_path, get_secret_key_path

_logger = logging.getLogger(__name__)

# 配置文件路径（支持 PyInstaller 打包）
CONFIG_PATH = Path(get_config_path())
SECRET_KEY_PATH = Path(get_secret_key_path())

# 敏感字段列表（全部国内模型）
# 修正 P0-C4：ai_api_key 是 v2.0 统一字段（AIIntegration 实际优先读取），
# 原遗漏导致主密钥明文落盘到 config.json
SENSITIVE_FIELDS = {
    "ai_api_key",  # v2.0 统一字段（必须加密）
    "deepseek_api_key", "doubao_api_key", "qwen_api_key",
    "glm_api_key", "moonshot_api_key", "ernie_api_key",
}

# 默认配置
DEFAULT_CONFIG = {
    "ui.theme": "default",  # Web 前端主题（default/light/dark）
    "language": "zh",
    "unit_length": "mm",
    "unit_force": "kN",
    "decimal_places": 2,
    "recent_projects": [],
    "max_history": 10,
    "auto_save_history": True,
    "deepseek_api_key": "",
    "deepseek_model": "deepseek-v4-flash",
    "ai_provider": "deepseek",
    "ai_model": "deepseek-v4-flash",
    "ai_temperature": 0.7,
    "ai_max_tokens": 4096,
    "doubao_api_key": "",
    "qwen_api_key": "",
    "glm_api_key": "",
    "moonshot_api_key": "",
    "ernie_api_key": "",
    "onboarding_completed": False,
    "terminal_module_enabled": True,
    "terminal_toolbox_enabled": True,

    # ===== 任务三：性能优化配置 =====
    # 计算结果缓存（core/calc_cache.py）
    "cache.ttl_sec": 300,            # 缓存 TTL（秒），默认 5 分钟
    "cache.max_size": 512,           # 最大缓存条目数
    "cache.enable_stats": True,      # 是否启用命中率统计
    # 数据库维护（core/db_maintenance.py）
    "maintenance.vacuum_threshold_mb": 50,      # VACUUM 触发阈值（MB）
    "maintenance.history_retention_days": 90,   # 历史数据保留天数
    "maintenance.auto_cleanup_enabled": False,   # 是否自动清理过期历史（默认关闭，需手动触发）

    # ===== 任务五：日志系统配置 =====
    # 这些配置在应用启动时由 core/logger.py 读取并应用
    # 文件大小/保留天数变更需重启生效（RotatingFileHandler 初始化参数）
    # 日志级别支持运行时动态调整（set_log_level / apply_log_config）
    "log.level": "INFO",                # 主日志级别：DEBUG/INFO/WARNING/ERROR
    "log.console_level": "INFO",        # 控制台输出级别（独立控制，便于调试时降级）
    "log.max_days": 30,                 # 主日志按天保留天数
    "log.error_max_bytes": 10485760,    # 错误日志单文件大小（10MB）
    "log.error_backup_count": 5,        # 错误日志保留份数
    "log.slow_max_bytes": 10485760,     # 慢日志单文件大小（10MB）
    "log.slow_backup_count": 3,         # 慢日志保留份数
    "log.slow_threshold_ms": 1000,      # 慢操作阈值（毫秒）
}

# ======================================================================
# LLM 提供商统一配置（单一数据源 / Single Source of Truth）
# ======================================================================
# Sprint 4 任务 2：消除 ai_integration.py 与 terminal_llm_adapter.py 中
# 重复硬编码的 7 个提供商 base_url + default_model 配置。
# 所有 LLM 提供商元数据统一在此处维护，两个消费方均通过访问函数读取。
LLM_PROVIDERS: dict[str, dict] = {
    "deepseek": {
        "name": "DeepSeek（深度求索）",
        "base_url": "https://api.deepseek.com/v1",
        "default_model": "deepseek-v4-flash",
        "models": ["deepseek-v4-pro", "deepseek-v4-flash", "deepseek-chat", "deepseek-reasoner"],
        "max_tokens": 8192,
        "context_window": 1000000,
        "supports_streaming": True,
        "supports_vision": False,
    },
    "doubao": {
        "name": "豆包（字节跳动）",
        "base_url": "https://ark.cn-beijing.volces.com/api/v3",
        "default_model": "doubao-seed-2-1-pro-260628",
        "models": [
            "doubao-seed-2-1-pro-260628", "doubao-seed-2-1-turbo-260628",
            "doubao-seed-evolving", "doubao-seed-2.0-pro",
            "doubao-seed-2.0-lite", "doubao-seed-1.6-flash",
        ],
        "max_tokens": 8192,
        "context_window": 256000,
        "supports_streaming": True,
        "supports_vision": True,
    },
    "qwen": {
        "name": "通义千问（阿里云）",
        "base_url": "https://dashscope.aliyuncs.com/compatible-mode/v1",
        "default_model": "qwen3.7-plus",
        "models": ["qwen3.7-max", "qwen3.7-plus", "qwen3.7-flash",
                   "qwen-max", "qwen-plus", "qwen-turbo", "qwen-long"],
        "max_tokens": 8192,
        "context_window": 1000000,
        "supports_streaming": True,
        "supports_vision": True,
    },
    "glm": {
        "name": "智谱GLM（智谱AI）",
        "base_url": "https://open.bigmodel.cn/api/paas/v4",
        "default_model": "glm-5.2",
        "models": ["glm-5.2", "glm-5.1", "glm-5-turbo",
                   "glm-4-plus", "glm-4-air", "glm-4-flash", "glm-4-flashx"],
        "max_tokens": 8192,
        "context_window": 1000000,
        "supports_streaming": True,
        "supports_vision": True,
    },
    "moonshot": {
        "name": "Kimi（月之暗面）",
        "base_url": "https://api.moonshot.cn/v1",
        "default_model": "kimi-k2.6",
        "models": ["kimi-k2.7-code", "kimi-k2.7-code-highspeed", "kimi-k2.6",
                   "kimi-k2.5", "moonshot-v1-128k", "moonshot-v1-32k", "moonshot-v1-8k"],
        "max_tokens": 8192,
        "context_window": 256000,
        "supports_streaming": True,
        "supports_vision": True,
    },
    "ernie": {
        "name": "文心一言（百度）",
        "base_url": "https://qianfan.baidubce.com/v2",
        "default_model": "ernie-5.0-pro",
        "models": ["ernie-5.0-ultra", "ernie-5.0-pro", "ernie-5.0-lite",
                   "ernie-4.0-turbo-8k", "ernie-4.0-8k", "ernie-3.5-8k",
                   "ernie-speed-8k", "ernie-lite-8k"],
        "max_tokens": 4096,
        "context_window": 512000,
        "supports_streaming": True,
        "supports_vision": True,
    },
    "ollama": {
        "name": "Ollama（本地部署）",
        "base_url": "http://localhost:11434/v1",
        "default_model": "qwen3:14b",
        "models": ["qwen3:14b", "qwen3:32b", "qwen2.5:32b", "qwen2.5:72b",
                   "deepseek-v4:16b", "deepseek-r1:14b", "deepseek-r1:32b",
                   "glm-5:9b", "kimi-k2:32b"],
        "max_tokens": 4096,
        "context_window": 32000,
        "supports_streaming": True,
        "supports_vision": False,
    },
}


def get_llm_providers() -> dict[str, dict]:
    """获取全部 LLM 提供商配置（返回深拷贝，避免外部修改污染单一数据源）。"""
    return {k: dict(v) for k, v in LLM_PROVIDERS.items()}


def get_llm_provider_config(provider: str) -> dict:
    """获取指定 LLM 提供商的配置（返回副本；未知提供商返回空 dict）。"""
    cfg = LLM_PROVIDERS.get(provider, {})
    return dict(cfg)


def get_llm_provider_base_url(provider: str) -> str:
    """获取指定 LLM 提供商的默认 base_url（未知提供商返回空串）。"""
    return LLM_PROVIDERS.get(provider, {}).get("base_url", "")


def get_llm_provider_default_model(provider: str) -> str:
    """获取指定 LLM 提供商的默认模型名（未知提供商返回空串）。"""
    return LLM_PROVIDERS.get(provider, {}).get("default_model", "")


def _get_or_create_fernet() -> Fernet:
    """获取或创建 Fernet 加密实例

    修正(P1-26): 密钥文件损坏时自动重建，避免启动崩溃
    """
    import logging
    _logger = logging.getLogger(__name__)
    try:
        if SECRET_KEY_PATH.exists():
            with open(SECRET_KEY_PATH, "rb") as f:
                key = f.read()
            return Fernet(key)
    except (ValueError, OSError):
        _logger.exception("密钥文件损坏，将重建")
    # 密钥不存在或损坏，重新生成
    key = Fernet.generate_key()
    try:
        SECRET_KEY_PATH.parent.mkdir(parents=True, exist_ok=True)
        with open(SECRET_KEY_PATH, "wb") as f:
            f.write(key)
    except OSError:
        _logger.exception("密钥文件写入失败")
        raise
    _logger.warning("已重新生成加密密钥，已加密的API Key需要重新配置")
    return Fernet(key)


class ConfigManager:
    """配置管理器（单例模式）"""

    _instance = None
    _lock = threading.Lock()

    def __new__(cls) -> "ConfigManager":
        with cls._lock:
            if cls._instance is None:
                cls._instance = super().__new__(cls)
                cls._instance._initialized = False
        return cls._instance

    def __init__(self) -> None:
        if self._initialized:
            return
        self._initialized = True
        self._data: dict[str, Any] = {}
        self._fernet = _get_or_create_fernet()
        self.load()

    # ------------------------------------------------------------------
    # 公共 API
    # ------------------------------------------------------------------

    def get(self, key: str, default: Any = None) -> Any:
        """获取配置项"""
        return self._data.get(key, default)

    def as_dict(self) -> dict:
        """返回配置字典的浅拷贝（任务五：供其他模块批量读取配置）

        用于 core/logger.py 的 apply_log_config() 等场景，
        避免外部直接访问 _data 私有属性。
        """
        return dict(self._data)

    def set(self, key: str, value: Any) -> None:
        """设置配置项"""
        self._data[key] = value

    def is_terminal_module_enabled(self) -> bool:
        """检查端子模块是否启用"""
        return self._data.get("terminal_module_enabled", True)

    def is_terminal_toolbox_enabled(self) -> bool:
        """检查端子工具箱模块是否启用"""
        return self._data.get("terminal_toolbox_enabled", True)

    def load(self) -> None:
        """从文件加载配置，若文件不存在则使用默认配置"""
        if CONFIG_PATH.exists():
            try:
                with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                    loaded = json.load(f)
            except (json.JSONDecodeError, OSError):
                loaded = {}
            self._data = {**DEFAULT_CONFIG, **loaded}
        else:
            self._data = dict(DEFAULT_CONFIG)
        self._decrypt_sensitive_fields()

    def save(self) -> None:
        """原子写入：先写临时文件，再 fsync + replace"""
        self._encrypt_sensitive_fields()
        tmp_path = None
        try:
            tmp_fd, tmp_path = tempfile.mkstemp(
                dir=CONFIG_PATH.parent,
                prefix=".config_",
                suffix=".tmp",
            )
            with os.fdopen(tmp_fd, "w", encoding="utf-8") as f:
                json.dump(self._data, f, ensure_ascii=False, indent=2)
                f.flush()
                os.fsync(f.fileno())
            os.replace(tmp_path, CONFIG_PATH)
        except Exception:
            if tmp_path and os.path.exists(tmp_path):
                os.remove(tmp_path)
            raise
        finally:
            self._decrypt_sensitive_fields()

    # ------------------------------------------------------------------
    # 内部方法
    # ------------------------------------------------------------------

    def _encrypt_sensitive_fields(self) -> None:
        """加密敏感字段"""
        for field in SENSITIVE_FIELDS:
            if field in self._data and self._data[field]:
                plain = self._data[field]
                encrypted = self._fernet.encrypt(plain.encode("utf-8")).decode("utf-8")
                self._data[field] = encrypted

    def _decrypt_sensitive_fields(self) -> None:
        """解密敏感字段"""
        for field in SENSITIVE_FIELDS:
            if field in self._data and self._data[field]:
                try:
                    decrypted = self._fernet.decrypt(self._data[field].encode("utf-8")).decode("utf-8")
                    self._data[field] = decrypted
                except Exception as e:
                    _logger.warning(f"API Key解密失败: {e}")
