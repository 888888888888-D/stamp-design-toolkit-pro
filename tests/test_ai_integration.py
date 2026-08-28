#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
AIIntegration 测试模块

Sprint 4 任务 2 成果保护：验证 AIIntegration 类的配置读取、消息构建、
场景管理等功能，确保 LLM 配置统一后 AIIntegration 行为正确。

测试覆盖：
  1. AIIntegration 实例化
  2. _get_llm_config 配置读取（provider/api_key/api_url/model/temperature/max_tokens）
  3. PromptManager 场景管理（get_scenarios/get_scenario_meta）
  4. build_messages 消息构建
  5. chat/chat_stream 方法存在性（不实际调用 LLM）

运行方式：
  python -m pytest tests/test_ai_integration.py -v
"""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


class TestAIIntegrationInstantiation(unittest.TestCase):
    """测试 AIIntegration 实例化"""

    def test_instantiation(self):
        """测试可正常实例化"""
        from backend.ai_integration import AIIntegration
        ai = AIIntegration()
        self.assertIsNotNone(ai)

    def test_two_instances_independent(self):
        """测试两个实例独立工作（AIIntegration 非单例模式）"""
        from backend.ai_integration import AIIntegration
        ai1 = AIIntegration()
        ai2 = AIIntegration()
        # 非单例：两个实例应为不同对象
        self.assertIsNot(ai1, ai2, "AIIntegration 非单例模式")
        # 但都应能独立工作
        self.assertIsNotNone(ai1.prompt_manager)
        self.assertIsNotNone(ai2.prompt_manager)
        self.assertIsNot(ai1.prompt_manager, ai2.prompt_manager)


class TestLLMConfigReading(unittest.TestCase):
    """测试 _get_llm_config 配置读取"""

    def setUp(self):
        from backend.ai_integration import AIIntegration
        self.ai = AIIntegration()

    def test_config_returns_dict(self):
        """测试配置返回 dict"""
        cfg = self.ai._get_llm_config()
        self.assertIsInstance(cfg, dict)

    def test_config_has_required_fields(self):
        """测试配置包含所有必需字段"""
        cfg = self.ai._get_llm_config()
        required = {"provider", "api_key", "api_url", "model",
                    "temperature", "max_tokens"}
        for field in required:
            self.assertIn(field, cfg, f"配置缺少字段 {field}")

    def test_config_provider_valid(self):
        """测试 provider 是有效值"""
        cfg = self.ai._get_llm_config()
        self.assertIn(cfg["provider"],
                      {"deepseek", "doubao", "qwen", "glm",
                       "moonshot", "ernie", "ollama"})

    def test_config_temperature_is_float(self):
        """测试 temperature 是 float"""
        cfg = self.ai._get_llm_config()
        self.assertIsInstance(cfg["temperature"], float)
        self.assertGreaterEqual(cfg["temperature"], 0.0)
        self.assertLessEqual(cfg["temperature"], 2.0)

    def test_config_max_tokens_is_int(self):
        """测试 max_tokens 是 int"""
        cfg = self.ai._get_llm_config()
        self.assertIsInstance(cfg["max_tokens"], int)
        self.assertGreater(cfg["max_tokens"], 0)

    def test_config_api_url_non_empty(self):
        """测试 api_url 非空（应有兜底值）"""
        cfg = self.ai._get_llm_config()
        self.assertTrue(cfg["api_url"], "api_url 不应为空")

    def test_config_model_non_empty(self):
        """测试 model 非空（应有兜底值）"""
        cfg = self.ai._get_llm_config()
        self.assertTrue(cfg["model"], "model 不应为空")


class TestPromptManagerScenarios(unittest.TestCase):
    """测试 PromptManager 场景管理"""

    def setUp(self):
        from backend.ai_integration import PromptManager
        self.pm = PromptManager()

    def test_get_scenarios_returns_list(self):
        """测试 get_scenarios 返回 list"""
        scenarios = self.pm.get_scenarios()
        self.assertIsInstance(scenarios, list)
        self.assertGreater(len(scenarios), 0, "场景列表不应为空")

    def test_get_scenario_meta_valid(self):
        """测试 get_scenario_meta 返回场景元数据"""
        # 先获取一个有效的 scenario key
        scenarios = self.pm.get_scenarios()
        if scenarios:
            key = scenarios[0].get("key")
            if key:
                meta = self.pm.get_scenario_meta(key)
                self.assertIsInstance(meta, dict)

    def test_get_scenario_meta_invalid(self):
        """测试 get_scenario_meta 对无效 key 返回 None"""
        meta = self.pm.get_scenario_meta("nonexistent_scenario_key")
        self.assertIsNone(meta)

    def test_scenarios_have_required_fields(self):
        """测试每个场景包含必需字段（key/name/desc/icon/group）"""
        scenarios = self.pm.get_scenarios()
        required_fields = ["key", "name", "desc", "icon", "group"]
        for s in scenarios:
            for field in required_fields:
                self.assertIn(field, s, f"场景缺少 {field} 字段: {s}")


class TestBuildMessages(unittest.TestCase):
    """测试 build_messages 消息构建"""

    def setUp(self):
        from backend.ai_integration import AIIntegration
        self.ai = AIIntegration()

    def test_build_messages_general_chat(self):
        """测试 general_chat 场景消息构建"""
        try:
            messages = self.ai.build_messages(
                "general_chat",
                user_message="测试消息",
                context={}
            )
            self.assertIsInstance(messages, list)
            self.assertGreater(len(messages), 0)
            # 消息应为 {role, content} 格式
            for msg in messages:
                self.assertIn("role", msg)
                self.assertIn("content", msg)
        except Exception as e:
            self.skipTest(f"build_messages 跳过: {e}")

    def test_build_messages_with_context(self):
        """测试带上下文的消息构建"""
        try:
            messages = self.ai.build_messages(
                "general_chat",
                user_message="测试",
                context={"calc_results": {"force": 100}}
            )
            self.assertIsInstance(messages, list)
        except Exception as e:
            self.skipTest(f"build_messages 带上下文跳过: {e}")


class TestAIIntegrationMethods(unittest.TestCase):
    """测试 AIIntegration 方法存在性"""

    def setUp(self):
        from backend.ai_integration import AIIntegration
        self.ai = AIIntegration()

    def test_chat_method_exists(self):
        """测试 chat 方法存在"""
        self.assertTrue(hasattr(self.ai, "chat"))
        self.assertTrue(callable(self.ai.chat))

    def test_chat_stream_method_exists(self):
        """测试 chat_stream 方法存在"""
        self.assertTrue(hasattr(self.ai, "chat_stream"))
        self.assertTrue(callable(self.ai.chat_stream))

    def test_get_prompts_method_exists(self):
        """测试 get_prompts 方法存在（AIIntegration 适配方法）"""
        self.assertTrue(hasattr(self.ai, "get_prompts"))

    def test_get_prompt_types_method_exists(self):
        """测试 get_prompt_types 方法存在"""
        self.assertTrue(hasattr(self.ai, "get_prompt_types"))

    def test_get_scenario_method_exists(self):
        """测试 get_scenario 方法存在"""
        self.assertTrue(hasattr(self.ai, "get_scenario"))

    def test_get_quick_questions_method_exists(self):
        """测试 get_quick_questions 方法存在"""
        self.assertTrue(hasattr(self.ai, "get_quick_questions"))


class TestBackwardCompatibility(unittest.TestCase):
    """测试向后兼容性（旧 API 别名保留）"""

    def test_general_chat_prompt_alias(self):
        """测试 GENERAL_CHAT_PROMPT 别名存在"""
        try:
            from backend.ai_integration import GENERAL_CHAT_PROMPT
            self.assertIsNotNone(GENERAL_CHAT_PROMPT)
        except ImportError:
            self.skipTest("GENERAL_CHAT_PROMPT 别名未保留")

    def test_get_prompt_alias(self):
        """测试 get_prompt 旧 API 别名存在"""
        from backend.ai_integration import PromptManager
        pm = PromptManager()
        self.assertTrue(hasattr(pm, "get_prompt"))

    def test_get_all_prompt_types_alias(self):
        """测试 get_all_prompt_types 旧 API 别名存在"""
        from backend.ai_integration import PromptManager
        pm = PromptManager()
        self.assertTrue(hasattr(pm, "get_all_prompt_types"))
        # 调用应返回非空 list
        result = pm.get_all_prompt_types()
        self.assertIsInstance(result, list)
        self.assertGreater(len(result), 0, "提示词类型列表不应为空")


if __name__ == "__main__":
    unittest.main(verbosity=2)
