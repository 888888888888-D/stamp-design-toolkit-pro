"""
多语言管理模块
加载 locale/*.json 语言包，提供运行时翻译功能。
"""

import json
from pathlib import Path
from typing import Any

from core.app_paths import get_resource_path

_LOCALE_DIR = Path(get_resource_path("locales"))

_current_lang = "zh"
_translations: dict[str, dict[str, Any]] = {}


def _load_locale(lang: str) -> dict[str, Any]:
    """加载指定语言包"""
    file_path = _LOCALE_DIR / f"{lang}.json"
    if file_path.exists():
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                return json.load(f)
        except (json.JSONDecodeError, OSError):
            pass
    return {}


def init_locale(lang: str = "zh") -> None:
    """初始化语言包，预加载所有语言"""
    global _current_lang, _translations
    _current_lang = lang
    for code in ("zh", "en"):
        _translations[code] = _load_locale(code)


def set_language(lang: str) -> None:
    """运行时切换语言"""
    global _current_lang
    if lang in ("zh", "en"):
        _current_lang = lang
        if lang not in _translations:
            _translations[lang] = _load_locale(lang)


def get_language() -> str:
    """获取当前语言代码"""
    return _current_lang


def tr(key: str) -> str:
    """
    翻译函数：根据当前语言返回对应翻译文本。
    若找不到翻译则返回 key 本身。
    支持嵌套 key，如 "menu.file.open"。
    """
    data = _translations.get(_current_lang, {})
    parts = key.split(".")
    result: Any = data
    for part in parts:
        if isinstance(result, dict):
            result = result.get(part)
        else:
            return key
        if result is None:
            return key
    if isinstance(result, str):
        return result
    return key


# 模块加载时自动初始化
init_locale()