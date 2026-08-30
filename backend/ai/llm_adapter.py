"""
多LLM模型适配器 v3.0
全部使用国内大模型，统一调用接口，兼容 OpenAI 协议。
支持 DeepSeek / 豆包 / 通义千问 / 智谱GLM / Kimi / 文心一言 / 本地Ollama。
支持按场景自动匹配最优模型，模型参数可配置。
"""

import json
from enum import Enum
from typing import Callable

from core.logger import logger


class LLMProvider(Enum):
    DEEPSEEK = "deepseek"
    DOUBAO = "doubao"
    QWEN = "qwen"
    GLM = "glm"
    MOONSHOT = "moonshot"
    ERNIE = "ernie"
    OLLAMA = "ollama"


class LLMAdapter:
    """多LLM模型统一适配器 - 全部国内模型"""

    # 各平台默认配置
    # Sprint 4 任务 2：改为从 core.config_manager 统一数据源派生，消除硬编码重复
    # 通过类方法 _build_provider_configs() 懒构建，避免循环导入和加载顺序问题
    _PROVIDER_CONFIGS_CACHE: dict = None  # type: ignore[assignment]

    @classmethod
    def _build_provider_configs(cls) -> dict:
        """从 config_manager.LLM_PROVIDERS 构建 Enum 键格式的提供商配置。"""
        if cls._PROVIDER_CONFIGS_CACHE is not None:
            return cls._PROVIDER_CONFIGS_CACHE
        try:
            from core.config_manager import get_llm_providers
            providers = get_llm_providers()
        except Exception:
            providers = {}
        # Enum 键 -> 字符串键 的映射
        enum_map = {p.value: p for p in LLMProvider}
        configs = {}
        for key, cfg in providers.items():
            if key in enum_map:
                configs[enum_map[key]] = dict(cfg)
        cls._PROVIDER_CONFIGS_CACHE = configs
        return configs

    @property
    def PROVIDER_CONFIGS(self) -> dict:
        """动态获取提供商配置（兼容类属性访问方式）。"""
        return self._build_provider_configs()

    # 场景->模型映射（使用2026年6月最新模型）
    SCENE_MODEL_MAP = {
        "cad_drawing": {  # CAD绘图操作 - 使用快速响应模型
            LLMProvider.DEEPSEEK: "deepseek-v4-flash",
            LLMProvider.DOUBAO: "doubao-seed-2-1-turbo-260628",
            LLMProvider.QWEN: "qwen3.7-flash",
            LLMProvider.GLM: "glm-4-flash",
            LLMProvider.MOONSHOT: "kimi-k2.6",
            LLMProvider.ERNIE: "ernie-speed-8k",
            LLMProvider.OLLAMA: "qwen3:14b",
        },
        "design_calc": {  # 设计计算 - 使用推理能力强的模型
            LLMProvider.DEEPSEEK: "deepseek-v4-pro",
            LLMProvider.DOUBAO: "doubao-seed-2-1-pro-260628",
            LLMProvider.QWEN: "qwen3.7-max",
            LLMProvider.GLM: "glm-5.2",
            LLMProvider.MOONSHOT: "kimi-k2.7-code",
            LLMProvider.ERNIE: "ernie-5.0-pro",
            LLMProvider.OLLAMA: "deepseek-r1:32b",
        },
        "code_gen": {  # 代码生成 - 使用编程专精模型
            LLMProvider.DEEPSEEK: "deepseek-v4-pro",
            LLMProvider.DOUBAO: "doubao-seed-2-1-pro-260628",
            LLMProvider.QWEN: "qwen3.7-max",
            LLMProvider.GLM: "glm-5.2",
            LLMProvider.MOONSHOT: "kimi-k2.7-code",
            LLMProvider.ERNIE: "ernie-5.0-pro",
            LLMProvider.OLLAMA: "deepseek-r1:32b",
        },
        "image_to_design": {  # 图片转设计 - 使用多模态模型
            LLMProvider.DOUBAO: "doubao-seed-2-1-pro-260628",
            LLMProvider.QWEN: "qwen3.7-plus",
            LLMProvider.GLM: "glm-5.1",
            LLMProvider.MOONSHOT: "kimi-k2.6",
            LLMProvider.ERNIE: "ernie-5.0-pro",
        },
        "general": {  # 通用对话 - 平衡速度与质量
            LLMProvider.DEEPSEEK: "deepseek-v4-flash",
            LLMProvider.DOUBAO: "doubao-seed-2-1-turbo-260628",
            LLMProvider.QWEN: "qwen3.7-plus",
            LLMProvider.GLM: "glm-4-flash",
            LLMProvider.MOONSHOT: "kimi-k2.6",
            LLMProvider.ERNIE: "ernie-5.0-lite",
            LLMProvider.OLLAMA: "qwen3:14b",
        },
    }

    def __init__(self):
        self._provider = LLMProvider.DEEPSEEK
        self._model = None
        self._api_key = None
        self._base_url = None
        self._temperature = 0.7
        self._max_tokens = 4096
        self._config = None

    # ========================================================================
    # 配置管理
    # ========================================================================

    def configure(self, provider: LLMProvider = None,
                  api_key: str = None, model: str = None,
                  temperature: float = None, max_tokens: int = None,
                  base_url: str = None):
        """配置LLM参数"""
        if provider is not None:
            self._provider = provider
        if api_key is not None:
            self._api_key = api_key
        if model is not None:
            self._model = model
        if temperature is not None:
            self._temperature = temperature
        if max_tokens is not None:
            self._max_tokens = max_tokens
        if base_url is not None:
            self._base_url = base_url

    def load_from_config(self, config: dict):
        """从配置字典加载"""
        self._config = config
        provider_name = config.get("ai_provider", "deepseek")
        try:
            self._provider = LLMProvider(provider_name)
        except ValueError:
            self._provider = LLMProvider.DEEPSEEK

        key_map = {
            LLMProvider.DEEPSEEK: "deepseek_api_key",
            LLMProvider.DOUBAO: "doubao_api_key",
            LLMProvider.QWEN: "qwen_api_key",
            LLMProvider.GLM: "glm_api_key",
            LLMProvider.MOONSHOT: "moonshot_api_key",
            LLMProvider.ERNIE: "ernie_api_key",
            LLMProvider.OLLAMA: "",
        }
        key_name = key_map.get(self._provider, "deepseek_api_key")
        self._api_key = config.get(key_name, "") if key_name else ""
        self._model = config.get("ai_model", None)
        self._temperature = config.get("ai_temperature", 0.7)
        self._max_tokens = config.get("ai_max_tokens", 4096)

    def get_provider_config(self, provider: LLMProvider = None) -> dict:
        """获取提供商配置"""
        provider = provider or self._provider
        config = self.PROVIDER_CONFIGS.get(provider, {}).copy()
        if self._base_url:
            config["base_url"] = self._base_url
        if self._model:
            config["default_model"] = self._model
        return config

    def get_model_for_scene(self, scene: str) -> str:
        """根据场景自动匹配最优模型

        Args:
            scene: 场景名称 (cad_drawing, design_calc, code_gen, image_to_design, general)

        Returns:
            str: 模型名称
        """
        scene_map = self.SCENE_MODEL_MAP.get(scene, self.SCENE_MODEL_MAP["general"])
        return scene_map.get(self._provider, self.get_current_model())

    def get_current_model(self) -> str:
        """获取当前模型"""
        if self._model:
            return self._model
        config = self.PROVIDER_CONFIGS.get(self._provider, {})
        return config.get("default_model", "deepseek-v4-flash")

    def get_base_url(self) -> str:
        """获取Base URL"""
        if self._base_url:
            return self._base_url
        config = self.PROVIDER_CONFIGS.get(self._provider, {})
        return config.get("base_url", "https://api.deepseek.com/v1")

    # ========================================================================
    # 统一调用接口
    # ========================================================================

    def chat(self, messages: list, scene: str = "general",
             stream: bool = False, **kwargs) -> dict:
        """统一聊天接口

        Args:
            messages: 消息列表 [{"role": "user", "content": "..."}, ...]
            scene: 场景名称
            stream: 是否流式输出
            **kwargs: 额外参数

        Returns:
            dict: {"success": True/False, "content": "...", "usage": {...}}
        """
        model = kwargs.get("model") or self.get_model_for_scene(scene)
        temperature = kwargs.get("temperature", self._temperature)
        max_tokens = kwargs.get("max_tokens", self._max_tokens)
        base_url = self.get_base_url()

        if not self._api_key and self._provider != LLMProvider.OLLAMA:
            return {
                "success": False,
                "error": "API密钥未配置，请在AI设置中配置API密钥",
                "provider": self._provider.value,
            }

        try:
            import requests

            headers = {
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self._api_key}",
            }

            payload = {
                "model": model,
                "messages": messages,
                "temperature": temperature,
                "max_tokens": max_tokens,
                "stream": stream,
            }

            response = requests.post(
                f"{base_url}/chat/completions",
                headers=headers,
                json=payload,
                timeout=60,
            )

            if response.status_code == 200:
                data = response.json()
                choice = data["choices"][0]
                return {
                    "success": True,
                    "content": choice["message"]["content"],
                    "model": data.get("model", model),
                    "usage": data.get("usage", {}),
                    "provider": self._provider.value,
                }
            else:
                return {
                    "success": False,
                    "error": f"API请求失败 ({response.status_code}): {response.text[:200]}",
                    "provider": self._provider.value,
                }

        except ImportError:
            return {
                "success": False,
                "error": "requests库未安装，请执行: pip install requests",
                "provider": self._provider.value,
            }
        except requests.Timeout:
            logger.warning("AI 对话超时（60s）")
            return {
                "success": False,
                "error": "AI 对话超时（60 秒），请检查网络后重试",
                "provider": self._provider.value,
            }
        except requests.ConnectionError as e:
            logger.warning(f"AI 服务连接失败: {e}")
            return {
                "success": False,
                "error": "无法连接 AI 服务，请检查网络或 API 地址配置",
                "provider": self._provider.value,
            }
        except Exception as e:
            logger.exception("AI 对话失败")
            return {
                "success": False,
                "error": f"AI 对话失败（{type(e).__name__}），请稍后重试",
                "provider": self._provider.value,
            }

    def chat_stream(self, messages: list, scene: str = "general",
                    callback: Callable = None, **kwargs) -> dict:
        """流式聊天接口

        Args:
            messages: 消息列表
            scene: 场景名称
            callback: 回调函数 callback(chunk_text)
            **kwargs: 额外参数

        Returns:
            dict: {"success": True/False, "full_content": "..."}
        """
        model = kwargs.get("model") or self.get_model_for_scene(scene)
        temperature = kwargs.get("temperature", self._temperature)
        max_tokens = kwargs.get("max_tokens", self._max_tokens)
        base_url = self.get_base_url()

        if not self._api_key and self._provider != LLMProvider.OLLAMA:
            return {"success": False, "error": "API密钥未配置"}

        try:
            import requests

            headers = {
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self._api_key}",
            }

            payload = {
                "model": model,
                "messages": messages,
                "temperature": temperature,
                "max_tokens": max_tokens,
                "stream": True,
            }

            response = requests.post(
                f"{base_url}/chat/completions",
                headers=headers,
                json=payload,
                stream=True,
                timeout=120,
            )

            full_content = ""
            for line in response.iter_lines():
                if not line:
                    continue
                line = line.decode("utf-8")
                if line.startswith("data: "):
                    data_str = line[6:]
                    if data_str == "[DONE]":
                        break
                    try:
                        data = json.loads(data_str)
                        delta = data["choices"][0].get("delta", {})
                        content = delta.get("content", "")
                        if content:
                            full_content += content
                            if callback:
                                callback(content)
                    except json.JSONDecodeError:
                        continue

            return {
                "success": True,
                "full_content": full_content,
                "model": model,
                "provider": self._provider.value,
            }

        except Exception:
            logger.exception("AI 对话失败")
            return {"success": False, "error": "AI 对话失败，请稍后重试"}

    # ========================================================================
    # 功能调用
    # ========================================================================

    def call_with_function(self, messages: list, functions: list,
                           scene: str = "general", **kwargs) -> dict:
        """带函数调用的聊天

        Args:
            messages: 消息列表
            functions: 函数定义列表
            scene: 场景
            **kwargs: 额外参数

        Returns:
            dict: {"success": True/False, "content": "...", "function_call": {...}}
        """
        model = kwargs.get("model") or self.get_model_for_scene(scene)
        base_url = self.get_base_url()

        if not self._api_key and self._provider != LLMProvider.OLLAMA:
            return {"success": False, "error": "API密钥未配置"}

        try:
            import requests

            headers = {
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self._api_key}",
            }

            payload = {
                "model": model,
                "messages": messages,
                "functions": functions,
                "function_call": "auto",
                "temperature": kwargs.get("temperature", self._temperature),
                "max_tokens": kwargs.get("max_tokens", self._max_tokens),
            }

            response = requests.post(
                f"{base_url}/chat/completions",
                headers=headers,
                json=payload,
                timeout=60,
            )

            if response.status_code == 200:
                data = response.json()
                choice = data["choices"][0]
                result = {
                    "success": True,
                    "model": data.get("model", model),
                    "provider": self._provider.value,
                }

                if "function_call" in choice["message"]:
                    result["function_call"] = choice["message"]["function_call"]
                else:
                    result["content"] = choice["message"]["content"]

                return result
            else:
                return {
                    "success": False,
                    "error": f"API请求失败: {response.status_code}",
                }

        except Exception:
            logger.exception("AI 对话失败")
            return {"success": False, "error": "AI 对话失败，请稍后重试"}

    # ========================================================================
    # 提供商信息
    # ========================================================================

    def get_available_providers(self) -> list:
        """获取所有可用提供商"""
        providers = []
        for provider in LLMProvider:
            config = self.PROVIDER_CONFIGS.get(provider, {})
            providers.append({
                "id": provider.value,
                "name": config.get("name", provider.value),
                "models": config.get("models", []),
                "default_model": config.get("default_model", ""),
                "supports_vision": config.get("supports_vision", False),
                "supports_streaming": config.get("supports_streaming", True),
            })
        return providers

    def get_current_provider_info(self) -> dict:
        """获取当前提供商信息"""
        config = self.get_provider_config()
        return {
            "provider": self._provider.value,
            "name": config.get("name", ""),
            "model": self.get_current_model(),
            "base_url": self.get_base_url(),
            "temperature": self._temperature,
            "max_tokens": self._max_tokens,
            "has_api_key": bool(self._api_key),
        }

    def validate_connection(self) -> dict:
        """验证连接"""
        if not self._api_key and self._provider != LLMProvider.OLLAMA:
            return {"success": False, "error": "API密钥未配置"}

        result = self.chat(
            messages=[{"role": "user", "content": "你好，请回复'连接正常'"}],
            max_tokens=10,
            temperature=0.1,
        )
        return result

    def switch_provider(self, provider: LLMProvider, api_key: str = None):
        """切换提供商"""
        self._provider = provider
        if api_key:
            self._api_key = api_key
        self._model = None  # 重置模型，使用默认


# 单例
_llm_adapter = None


def get_llm_adapter() -> LLMAdapter:
    global _llm_adapter
    if _llm_adapter is None:
        _llm_adapter = LLMAdapter()
    return _llm_adapter
