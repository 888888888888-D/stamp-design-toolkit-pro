#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
LLM 提供商配置统一数据源测试模块

Sprint 4 任务 2 成果保护：验证 LLM_PROVIDERS 作为单一数据源（SSOT）的完整性，
以及 ai_integration.py / terminal_llm_adapter.py 两个消费方与统一数据源的一致性。

测试覆盖：
  1. LLM_PROVIDERS 数据完整性（7 个提供商，字段齐全）
  2. 访问函数行为（get_llm_providers / get_llm_provider_config / base_url / default_model）
  3. 深拷贝隔离性（修改返回值不影响原数据）
  4. ai_integration.PROVIDER_BASE_URLS 与统一数据源一致
  5. terminal_llm_adapter.PROVIDER_CONFIGS 与统一数据源一致
  6. deepseek_client 模块已删除（Sprint 4 延伸任务验证）

运行方式：
  python -m pytest tests/test_llm_providers.py -v
"""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# 7 个预期的提供商
EXPECTED_PROVIDERS = {"deepseek", "doubao", "qwen", "glm", "moonshot", "ernie", "ollama"}

# 每个提供商必须包含的字段
REQUIRED_FIELDS = {"name", "base_url", "default_model", "models",
                   "max_tokens", "context_window",
                   "supports_streaming", "supports_vision"}


class TestLLMProvidersDataIntegrity(unittest.TestCase):
    """测试 LLM_PROVIDERS 数据完整性"""

    def test_providers_count(self):
        """测试提供商数量为 7"""
        from core.config_manager import LLM_PROVIDERS
        self.assertEqual(len(LLM_PROVIDERS), 7, "应有 7 个 LLM 提供商")

    def test_providers_keys(self):
        """测试提供商 key 完整"""
        from core.config_manager import LLM_PROVIDERS
        self.assertEqual(set(LLM_PROVIDERS.keys()), EXPECTED_PROVIDERS)

    def test_required_fields(self):
        """测试每个提供商包含所有必需字段"""
        from core.config_manager import LLM_PROVIDERS
        for provider, cfg in LLM_PROVIDERS.items():
            for field in REQUIRED_FIELDS:
                self.assertIn(
                    field, cfg,
                    f"提供商 {provider} 缺少字段 {field}"
                )

    def test_models_is_non_empty_list(self):
        """测试每个提供商的 models 是非空列表"""
        from core.config_manager import LLM_PROVIDERS
        for provider, cfg in LLM_PROVIDERS.items():
            self.assertIsInstance(
                cfg["models"], list,
                f"提供商 {provider} 的 models 应为 list"
            )
            self.assertGreater(
                len(cfg["models"]), 0,
                f"提供商 {provider} 的 models 不应为空"
            )

    def test_base_url_is_valid_url(self):
        """测试每个提供商的 base_url 是有效的 URL"""
        from core.config_manager import LLM_PROVIDERS
        for provider, cfg in LLM_PROVIDERS.items():
            url = cfg["base_url"]
            self.assertIsInstance(url, str)
            self.assertTrue(
                url.startswith("http://") or url.startswith("https://"),
                f"提供商 {provider} 的 base_url 不是有效 URL: {url}"
            )

    def test_default_model_in_models(self):
        """测试 default_model 在 models 列表中"""
        from core.config_manager import LLM_PROVIDERS
        for provider, cfg in LLM_PROVIDERS.items():
            self.assertIn(
                cfg["default_model"], cfg["models"],
                f"提供商 {provider} 的 default_model 不在 models 列表中"
            )

    def test_ollama_no_vision(self):
        """测试 ollama 不支持 vision（本地模型）"""
        from core.config_manager import LLM_PROVIDERS
        self.assertFalse(
            LLM_PROVIDERS["ollama"]["supports_vision"],
            "ollama 本地部署不应支持 vision"
        )

    def test_all_support_streaming(self):
        """测试所有提供商支持 streaming"""
        from core.config_manager import LLM_PROVIDERS
        for provider, cfg in LLM_PROVIDERS.items():
            self.assertTrue(
                cfg["supports_streaming"],
                f"提供商 {provider} 应支持 streaming"
            )


class TestLLMProvidersAccessFunctions(unittest.TestCase):
    """测试访问函数行为"""

    def test_get_llm_providers_returns_dict(self):
        """测试 get_llm_providers 返回 dict"""
        from core.config_manager import get_llm_providers
        result = get_llm_providers()
        self.assertIsInstance(result, dict)
        self.assertEqual(len(result), 7)

    def test_get_llm_provider_config_valid(self):
        """测试 get_llm_provider_config 返回指定提供商配置"""
        from core.config_manager import get_llm_provider_config
        cfg = get_llm_provider_config("deepseek")
        self.assertIsInstance(cfg, dict)
        self.assertIn("base_url", cfg)
        self.assertIn("default_model", cfg)

    def test_get_llm_provider_config_invalid(self):
        """测试 get_llm_provider_config 对未知提供商返回空 dict"""
        from core.config_manager import get_llm_provider_config
        cfg = get_llm_provider_config("unknown_provider")
        self.assertEqual(cfg, {})

    def test_get_llm_provider_base_url(self):
        """测试 get_llm_provider_base_url 返回 base_url"""
        from core.config_manager import get_llm_provider_base_url, LLM_PROVIDERS
        for provider in EXPECTED_PROVIDERS:
            url = get_llm_provider_base_url(provider)
            self.assertEqual(url, LLM_PROVIDERS[provider]["base_url"])

    def test_get_llm_provider_base_url_invalid(self):
        """测试 get_llm_provider_base_url 对未知提供商返回空串"""
        from core.config_manager import get_llm_provider_base_url
        self.assertEqual(get_llm_provider_base_url("unknown"), "")

    def test_get_llm_provider_default_model(self):
        """测试 get_llm_provider_default_model 返回默认模型"""
        from core.config_manager import get_llm_provider_default_model, LLM_PROVIDERS
        for provider in EXPECTED_PROVIDERS:
            model = get_llm_provider_default_model(provider)
            self.assertEqual(model, LLM_PROVIDERS[provider]["default_model"])

    def test_get_llm_provider_default_model_invalid(self):
        """测试 get_llm_provider_default_model 对未知提供商返回空串"""
        from core.config_manager import get_llm_provider_default_model
        self.assertEqual(get_llm_provider_default_model("unknown"), "")


class TestDeepCopyIsolation(unittest.TestCase):
    """测试深拷贝隔离性（修改返回值不影响原数据）"""

    def test_get_llm_providers_isolated(self):
        """测试 get_llm_providers 返回深拷贝，修改不影响原数据"""
        from core.config_manager import get_llm_providers, LLM_PROVIDERS
        original = LLM_PROVIDERS["deepseek"]["base_url"]
        providers_copy = get_llm_providers()
        # 修改副本
        providers_copy["deepseek"]["base_url"] = "https://modified.example.com"
        # 原数据应不受影响
        self.assertEqual(LLM_PROVIDERS["deepseek"]["base_url"], original)

    def test_get_llm_provider_config_isolated(self):
        """测试 get_llm_provider_config 返回深拷贝"""
        from core.config_manager import get_llm_provider_config, LLM_PROVIDERS
        original = LLM_PROVIDERS["glm"]["default_model"]
        cfg_copy = get_llm_provider_config("glm")
        # 修改副本
        cfg_copy["default_model"] = "modified-model"
        # 原数据应不受影响
        self.assertEqual(LLM_PROVIDERS["glm"]["default_model"], original)


class TestAiIntegrationConsistency(unittest.TestCase):
    """测试 ai_integration.py 与统一数据源的一致性"""

    def test_provider_base_urls_count(self):
        """测试 PROVIDER_BASE_URLS 包含 7 个提供商"""
        from backend.ai_integration import PROVIDER_BASE_URLS
        self.assertEqual(len(PROVIDER_BASE_URLS), 7)

    def test_provider_base_urls_match(self):
        """测试 PROVIDER_BASE_URLS 与 LLM_PROVIDERS 一致"""
        from backend.ai_integration import PROVIDER_BASE_URLS
        from core.config_manager import LLM_PROVIDERS
        for provider in EXPECTED_PROVIDERS:
            self.assertEqual(
                PROVIDER_BASE_URLS[provider],
                LLM_PROVIDERS[provider]["base_url"],
                f"ai_integration.PROVIDER_BASE_URLS[{provider}] 与统一数据源不一致"
            )


class TestTerminalLlmAdapterConsistency(unittest.TestCase):
    """测试 terminal_llm_adapter.py 与统一数据源的一致性"""

    def test_provider_configs_count(self):
        """测试 PROVIDER_CONFIGS 包含 7 个提供商"""
        from backend.ai.llm_adapter import LLMAdapter, LLMProvider
        adapter = LLMAdapter()
        configs = adapter.PROVIDER_CONFIGS
        self.assertEqual(len(configs), len(LLMProvider))

    def test_provider_configs_match(self):
        """测试 PROVIDER_CONFIGS 与 LLM_PROVIDERS 一致"""
        from backend.ai.llm_adapter import LLMAdapter, LLMProvider
        from core.config_manager import LLM_PROVIDERS
        adapter = LLMAdapter()
        configs = adapter.PROVIDER_CONFIGS
        for provider_enum in LLMProvider:
            cfg = configs[provider_enum]
            unified = LLM_PROVIDERS[provider_enum.value]
            self.assertEqual(cfg["base_url"], unified["base_url"])
            self.assertEqual(cfg["default_model"], unified["default_model"])
            self.assertEqual(cfg["models"], unified["models"])

    def test_get_available_providers(self):
        """测试 get_available_providers 返回 7 个提供商"""
        from backend.ai.llm_adapter import LLMAdapter
        adapter = LLMAdapter()
        providers = adapter.get_available_providers()
        self.assertEqual(len(providers), 7)
        for p in providers:
            self.assertIn("id", p)
            self.assertIn("name", p)
            self.assertIn("models", p)
            self.assertIn("default_model", p)


class TestDeepseekClientRemoved(unittest.TestCase):
    """验证 deepseek_client 模块已删除（Sprint 4 延伸任务）"""

    def test_module_not_importable(self):
        """测试 core.deepseek_client 不可导入"""
        try:
            import core.deepseek_client  # noqa: F401
            self.fail("core.deepseek_client 应已被删除，但仍可导入")
        except ModuleNotFoundError:
            pass  # 预期行为
        except ImportError:
            pass  # 预期行为

    def test_file_not_exists(self):
        """测试 core/deepseek_client.py 文件不存在"""
        file_path = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            "core", "deepseek_client.py"
        )
        self.assertFalse(os.path.exists(file_path))


if __name__ == "__main__":
    unittest.main(verbosity=2)
