#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""配置管理器单元测试。

覆盖范围（P1）:
    - 单例模式：两次实例化应返回同一对象
    - 默认值：首次加载即提供完整 DEFAULT_CONFIG
    - get / set 基本读写
    - load / save 持久化往返（save 后 load 应回到原值）
    - 敏感字段加密往返：ai_api_key 等加密落盘但读出明文
    - 非敏感字段不加密
    - 文件不存在时使用默认配置
"""

from __future__ import annotations

import json
import importlib
import threading
from pathlib import Path

import pytest


@pytest.fixture
def fresh_config_manager(isolated_appdata):
    """每个测试用例独享的 ConfigManager 单例。

    ConfigManager 是单例，需要重置 _instance 才能在新隔离目录下重新初始化。
    """
    from core import config_manager as cm_module
    from core.config_manager import ConfigManager

    # 重置单例
    ConfigManager._instance = None
    # 强制重新读取模块路径常量（路径在模块导入时已绑定到旧 APPDATA）
    importlib.reload(cm_module)
    # 创建新实例
    config = ConfigManager()
    yield config
    # teardown
    ConfigManager._instance = None


class TestConfigManagerSingleton:
    """单例模式验证。"""

    def test_singleton_returns_same_instance(self, fresh_config_manager):
        from core.config_manager import ConfigManager
        c1 = ConfigManager()
        c2 = ConfigManager()
        assert c1 is c2

    def test_singleton_thread_safe(self, fresh_config_manager):
        """并发获取单例应返回同一对象。"""
        from core.config_manager import ConfigManager
        instances = []

        def get_instance():
            instances.append(ConfigManager())

        threads = [threading.Thread(target=get_instance) for _ in range(8)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        first = instances[0]
        assert all(inst is first for inst in instances)


class TestConfigDefaults:
    """默认配置完整性。"""

    def test_default_values_present(self, fresh_config_manager):
        """DEFAULT_CONFIG 中所有键在加载后应可读。"""
        from core.config_manager import DEFAULT_CONFIG
        for key, expected in DEFAULT_CONFIG.items():
            actual = fresh_config_manager.get(key)
            assert actual == expected, f"默认值不匹配: {key} expected={expected} actual={actual}"

    def test_unknown_key_returns_default(self, fresh_config_manager):
        """未配置 key 返回传入的 default。"""
        assert fresh_config_manager.get("__not_exists__", "fallback") == "fallback"
        assert fresh_config_manager.get("__not_exists__") is None

    def test_specific_defaults(self, fresh_config_manager):
        """关键默认值断言（防止误改）。"""
        assert fresh_config_manager.get("ui.theme") == "default"
        assert fresh_config_manager.get("language") == "zh"
        assert fresh_config_manager.get("unit_length") == "mm"
        assert fresh_config_manager.get("unit_force") == "kN"
        assert fresh_config_manager.get("decimal_places") == 2
        assert fresh_config_manager.get("max_history") == 10
        assert fresh_config_manager.get("ai_provider") == "deepseek"

    def test_module_flag_helpers(self, fresh_config_manager):
        """is_terminal_module_enabled / is_terminal_toolbox_enabled 默认为 True。"""
        assert fresh_config_manager.is_terminal_module_enabled() is True
        assert fresh_config_manager.is_terminal_toolbox_enabled() is True


class TestConfigGetSet:
    """get/set 基本读写。"""

    def test_set_and_get_string(self, fresh_config_manager):
        fresh_config_manager.set("test_key", "hello")
        assert fresh_config_manager.get("test_key") == "hello"

    def test_set_and_get_int(self, fresh_config_manager):
        fresh_config_manager.set("int_key", 42)
        assert fresh_config_manager.get("int_key") == 42

    def test_set_and_get_list(self, fresh_config_manager):
        fresh_config_manager.set("list_key", [1, 2, 3])
        assert fresh_config_manager.get("list_key") == [1, 2, 3]

    def test_set_and_get_dict(self, fresh_config_manager):
        fresh_config_manager.set("dict_key", {"a": 1, "b": 2})
        assert fresh_config_manager.get("dict_key") == {"a": 1, "b": 2}

    def test_set_and_get_bool(self, fresh_config_manager):
        fresh_config_manager.set("bool_key", False)
        assert fresh_config_manager.get("bool_key") is False

    def test_set_overwrites_existing(self, fresh_config_manager):
        fresh_config_manager.set("ui.theme", "new_theme")
        assert fresh_config_manager.get("ui.theme") == "new_theme"


class TestConfigPersistence:
    """save / load 持久化往返。"""

    def test_save_then_reload_preserves_values(self, fresh_config_manager):
        """save 后重新 load 应保留修改值。"""
        fresh_config_manager.set("custom_key", "persistent_value")
        fresh_config_manager.set("decimal_places", 4)
        fresh_config_manager.save()

        # 重新加载同一实例
        fresh_config_manager.load()
        assert fresh_config_manager.get("custom_key") == "persistent_value"
        assert fresh_config_manager.get("decimal_places") == 4

    def test_save_writes_valid_json(self, fresh_config_manager):
        """保存后磁盘文件应是合法 JSON。"""
        fresh_config_manager.set("persistence_test", 123)
        fresh_config_manager.save()

        from core.config_manager import CONFIG_PATH
        assert Path(CONFIG_PATH).exists()
        with open(CONFIG_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
        assert data["persistence_test"] == 123

    def test_load_missing_file_uses_defaults(self, fresh_config_manager):
        """文件不存在时应使用 DEFAULT_CONFIG，不抛异常。"""
        from core.config_manager import CONFIG_PATH
        # 确保文件不存在
        if Path(CONFIG_PATH).exists():
            Path(CONFIG_PATH).unlink()
        fresh_config_manager.load()
        assert fresh_config_manager.get("ui.theme") == "default"

    def test_load_corrupt_json_uses_defaults(self, fresh_config_manager):
        """损坏 JSON 应降级为默认配置。"""
        from core.config_manager import CONFIG_PATH
        Path(CONFIG_PATH).parent.mkdir(parents=True, exist_ok=True)
        Path(CONFIG_PATH).write_text("{ this is not valid json", encoding="utf-8")

        fresh_config_manager.load()
        # 应回退到默认值，而非抛异常
        assert fresh_config_manager.get("ui.theme") == "default"


class TestSensitiveFieldEncryption:
    """敏感字段加密往返。"""

    def test_ai_api_key_encrypted_on_disk(self, fresh_config_manager):
        """ai_api_key 在内存中是明文，但落盘后是密文。"""
        from core.config_manager import CONFIG_PATH, SENSITIVE_FIELDS
        assert "ai_api_key" in SENSITIVE_FIELDS

        fresh_config_manager.set("ai_api_key", "sk-test-secret-key-12345")
        fresh_config_manager.save()

        # 直接读磁盘文件，应该是加密后的密文
        with open(CONFIG_PATH, "r", encoding="utf-8") as f:
            disk_data = json.load(f)
        assert disk_data["ai_api_key"] != "sk-test-secret-key-12345"
        # 密文应非空且不同于明文
        assert disk_data["ai_api_key"]
        assert "sk-test-secret-key-12345" not in disk_data["ai_api_key"]

    def test_ai_api_key_decrypted_on_load(self, fresh_config_manager):
        """save 后重新 load 应能恢复明文。"""
        fresh_config_manager.set("ai_api_key", "sk-round-trip-xyz")
        fresh_config_manager.save()
        fresh_config_manager.load()
        assert fresh_config_manager.get("ai_api_key") == "sk-round-trip-xyz"

    def test_all_providers_api_keys_encrypted(self, fresh_config_manager):
        """所有 *_api_key 字段都应被加密。"""
        from core.config_manager import CONFIG_PATH, SENSITIVE_FIELDS
        for field in SENSITIVE_FIELDS:
            fresh_config_manager.set(field, f"secret-for-{field}")

        fresh_config_manager.save()
        with open(CONFIG_PATH, "r", encoding="utf-8") as f:
            disk_data = json.load(f)

        for field in SENSITIVE_FIELDS:
            disk_val = disk_data[field]
            # 明文不应直接出现在磁盘
            assert disk_val != f"secret-for-{field}"
            assert f"secret-for-{field}" not in disk_val

    def test_non_sensitive_field_not_encrypted(self, fresh_config_manager):
        """非敏感字段应明文落盘。"""
        from core.config_manager import CONFIG_PATH
        fresh_config_manager.set("language", "en")
        fresh_config_manager.set("decimal_places", 5)
        fresh_config_manager.save()
        with open(CONFIG_PATH, "r", encoding="utf-8") as f:
            disk_data = json.load(f)
        assert disk_data["language"] == "en"
        assert disk_data["decimal_places"] == 5

    def test_empty_api_key_not_encrypted(self, fresh_config_manager):
        """空 api_key 不应被加密（避免空字符串被 Fernet 处理）。"""
        from core.config_manager import CONFIG_PATH
        fresh_config_manager.set("ai_api_key", "")
        fresh_config_manager.save()
        with open(CONFIG_PATH, "r", encoding="utf-8") as f:
            disk_data = json.load(f)
        assert disk_data["ai_api_key"] == ""


class TestLLMProviders:
    """LLM_PROVIDERS 单一数据源。"""

    def test_all_seven_providers_present(self, fresh_config_manager):
        from core.config_manager import LLM_PROVIDERS
        expected = {"deepseek", "doubao", "qwen", "glm", "moonshot", "ernie", "ollama"}
        assert set(LLM_PROVIDERS.keys()) == expected

    def test_provider_has_required_fields(self, fresh_config_manager):
        """每个 provider 必须包含必备字段。"""
        from core.config_manager import LLM_PROVIDERS
        required = {"name", "base_url", "default_model", "models", "max_tokens"}
        for key, cfg in LLM_PROVIDERS.items():
            for field in required:
                assert field in cfg, f"provider {key} 缺少字段 {field}"

    def test_get_llm_provider_config_returns_copy(self, fresh_config_manager):
        """get_llm_provider_config 返回副本，外部修改不污染源数据。"""
        from core.config_manager import get_llm_provider_config, LLM_PROVIDERS
        cfg = get_llm_provider_config("deepseek")
        cfg["name"] = "TAMPERED"
        # 源数据不应被修改
        assert LLM_PROVIDERS["deepseek"]["name"] != "TAMPERED"

    def test_get_llm_provider_unknown_returns_empty(self, fresh_config_manager):
        from core.config_manager import get_llm_provider_config
        assert get_llm_provider_config("non_existent") == {}
