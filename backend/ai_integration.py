"""
AI集成模块
提供AI提示词管理、会话管理和上下文构建功能

v2.0：提示词统一由 config.ai_prompts 提供，本模块仅负责会话/上下文/请求装配。
      PromptManager 保留旧接口（get_prompt/build_prompt/add_prompt/get_all_prompt_types）
      以兼容现有调用方，内部代理到 config.ai_prompts。
"""

import json
import time
from datetime import datetime
from typing import Optional, Callable

try:
    import httpx
except ImportError:  # pragma: no cover
    httpx = None

from core.logger import logger

# 统一提示词来源（文档 §4.2 推荐）
from config.ai_prompts import (
    SYSTEM_PROMPT,
    SCENARIOS,
    build_messages,
    get_scenario,
    list_scenarios,
)

# 主流 LLM 提供商默认 API 地址（OpenAI 兼容接口）
# Sprint 4 任务 2：改为从 core.config_manager 统一数据源派生，消除硬编码重复
try:
    from core.config_manager import get_llm_providers as _get_llm_providers
    PROVIDER_BASE_URLS: dict[str, str] = {
        k: v.get("base_url", "") for k, v in _get_llm_providers().items()
    }
except Exception as _e:  # 兜底：config_manager 不可用时回退到内联配置，保证模块可独立加载
    logger.warning(f"[AIIntegration] 从 config_manager 加载 LLM_PROVIDERS 失败，回退内联配置: {_e}")
    PROVIDER_BASE_URLS = {
        "deepseek": "https://api.deepseek.com/v1",
        "doubao": "https://ark.cn-beijing.volces.com/api/v3",
        "qwen": "https://dashscope.aliyuncs.com/compatible-mode/v1",
        "glm": "https://open.bigmodel.cn/api/paas/v4",
        "moonshot": "https://api.moonshot.cn/v1",
        "ernie": "https://qianfan.baidubce.com/v2",
        "ollama": "http://localhost:11434/v1",
    }


class PromptManager:
    """AI提示词模板管理器（v2.0 统一来源：config.ai_prompts）

    旧接口保留：
        - get_prompt(prompt_type) -> dict {"system","context","format"}
        - build_prompt(prompt_type, params) -> list[dict] messages
        - add_prompt(name, system, context, fmt) 运行时自定义
        - get_all_prompt_types() -> list[str]

    新接口：
        - get_scenarios() -> list[dict] 场景元数据
        - get_scenario_meta(key) -> dict | None
    """

    def __init__(self):
        # 运行时自定义提示词（优先级高于 config 内置）
        self._custom_prompts: dict[str, dict] = {}
        # 缓存 config 内置 key 列表
        self._builtin_keys: list[str] = [s["key"] for s in SCENARIOS]

    def get_prompt(self, prompt_type: str) -> dict:
        """获取提示词模板（兼容旧接口，返回 {system, context, format} 三段）。

        优先级：运行时自定义 > config 内置 > 通用 qa。
        """
        # 1. 运行时自定义
        if prompt_type in self._custom_prompts:
            return self._custom_prompts[prompt_type]
        # 2. config 内置
        scenario = get_scenario(prompt_type)
        if scenario is not None:
            template_name = scenario.get("template")
            # 取模板正文（不含系统提示词）
            if template_name:
                from config.ai_prompts import _TEMPLATES
                context_body = _TEMPLATES.get(template_name, "")
            else:
                context_body = "用户问题：{params}"
            return {
                "system": SYSTEM_PROMPT,
                "context": context_body,
                "format": "请按上述框架结构化输出。",
            }
        # 3. 兜底 qa（兼容旧调用）
        return {
            "system": SYSTEM_PROMPT,
            "context": "用户问题：{params}",
            "format": "请给出专业、准确的技术解答。",
        }

    def build_prompt(self, prompt_type: str, params: dict) -> list:
        """构建完整的提示词消息列表（兼容旧接口）。

        返回 [{"role":"system",...}, {"role":"user",...}]。
        """
        # 1. 运行时自定义：走旧逻辑
        if prompt_type in self._custom_prompts:
            tpl = self._custom_prompts[prompt_type]
            context = tpl["context"].format(
                params=json.dumps(params, ensure_ascii=False, indent=2)
            )
            return [
                {"role": "system", "content": tpl["system"]},
                {"role": "user", "content": context + "\n\n" + tpl["format"]},
            ]
        # 2. config 内置：走统一 build_messages
        # 若 params 是字典，作为模板占位符；同时序列化作为用户输入
        user_input = json.dumps(params, ensure_ascii=False, indent=2) if params else ""
        return build_messages(prompt_type, user_input=user_input, **(params or {}))

    def add_prompt(self, name: str, system: str, context: str, fmt: str):
        """添加自定义提示词（运行时覆盖 config 内置同名 key）"""
        self._custom_prompts[name] = {
            "system": system,
            "context": context,
            "format": fmt,
        }

    def get_all_prompt_types(self) -> list:
        """列出所有可用提示词 key（内置 + 自定义，去重保序）。"""
        seen = list(self._builtin_keys)
        for k in self._custom_prompts:
            if k not in seen:
                seen.append(k)
        return seen

    # ---------- 新接口：场景元数据 ----------

    def get_scenarios(self) -> list[dict]:
        """返回所有场景元数据（供 UI 渲染场景选择器/提示词库）。"""
        return list_scenarios()

    def get_scenario_meta(self, key: str) -> dict | None:
        """按 key 查询场景元数据。"""
        return get_scenario(key)


class SessionManager:
    """AI对话会话管理器"""

    def __init__(self):
        self._sessions = {}

    def create_session(self, session_id: str = None, title: str = "新对话") -> str:
        if session_id is None:
            session_id = f"ai_{int(time.time() * 1000)}"
        self._sessions[session_id] = {
            "id": session_id,
            "title": title,
            "messages": [],
            "created_at": datetime.now().isoformat(),
            "updated_at": datetime.now().isoformat()
        }
        return session_id

    def add_message(self, session_id: str, role: str, content: str):
        if session_id not in self._sessions:
            self.create_session(session_id)
        self._sessions[session_id]["messages"].append({
            "role": role,
            "content": content,
            "timestamp": datetime.now().isoformat()
        })
        self._sessions[session_id]["updated_at"] = datetime.now().isoformat()

    def get_history(self, session_id: str, limit: int = 50) -> list:
        if session_id not in self._sessions:
            return []
        return self._sessions[session_id]["messages"][-limit:]

    def delete_session(self, session_id: str):
        self._sessions.pop(session_id, None)

    def get_all_sessions(self) -> list:
        return sorted(
            [{"id": s["id"], "title": s["title"], "updated_at": s["updated_at"]}
             for s in self._sessions.values()],
            key=lambda x: x["updated_at"],
            reverse=True
        )


class ContextBuilder:
    """AI上下文构建器"""

    def __init__(self):
        self._context = {}

    def add_calculation_context(self, calc_type: str, results: dict):
        """添加计算上下文"""
        self._context["calculation"] = {
            "type": calc_type,
            "results": results
        }

    def add_material_context(self, material: dict):
        """添加材料上下文"""
        self._context["material"] = material

    def add_project_context(self, project: dict):
        """添加项目上下文"""
        self._context["project"] = project

    def add_design_context(self, design_params: dict):
        """添加设计上下文"""
        self._context["design"] = design_params

    def build(self) -> str:
        """构建上下文字符串"""
        parts = []
        if "calculation" in self._context:
            calc = self._context["calculation"]
            parts.append(f"当前计算类型：{calc['type']}")
            parts.append(f"计算结果：{json.dumps(calc['results'], ensure_ascii=False)}")
        if "material" in self._context:
            mat = self._context["material"]
            parts.append(f"当前材料：{mat.get('name', 'Unknown')}")
        if "project" in self._context:
            proj = self._context["project"]
            parts.append(f"当前项目：{proj.get('name', 'Unknown')}")
        if "design" in self._context:
            parts.append(f"设计参数：{json.dumps(self._context['design'], ensure_ascii=False)}")
        return "\n".join(parts)

    def clear(self):
        self._context.clear()


class AIIntegration:
    """AI集成统一入口"""

    def __init__(self):
        self.prompt_manager = PromptManager()
        self.session_manager = SessionManager()
        self.context_builder = ContextBuilder()
        self._config_manager = None  # 懒加载，供 LLM 调用读取配置

    def prepare_chat(self, prompt_type: str, params: dict,
                     session_id: str = None) -> dict:
        """准备聊天请求"""
        messages = self.prompt_manager.build_prompt(prompt_type, params)
        context = self.context_builder.build()

        if context:
            messages[0]["content"] += "\n\n背景信息：\n" + context

        if session_id:
            history = self.session_manager.get_history(session_id)
            messages = history + messages

        return {
            "session_id": session_id,
            "messages": messages,
            "prompt_type": prompt_type
        }

    def record_response(self, session_id: str, user_message: str,
                        assistant_message: str):
        """记录对话"""
        if not session_id:
            session_id = self.session_manager.create_session()
        self.session_manager.add_message(session_id, "user", user_message)
        self.session_manager.add_message(session_id, "assistant", assistant_message)
        return session_id

    # ------------------------------------------------------------------
    # v2.0 新增：场景元数据接口（供 AIService.get_prompts / UI 调用）
    # ------------------------------------------------------------------
    def get_prompts(self) -> list[dict]:
        """返回所有场景元数据（兼容 AIService.get_prompts 调用契约）。

        每项结构：{key, name, desc, icon, group, template, quick_questions}
        """
        return self.prompt_manager.get_scenarios()

    def get_prompt_types(self) -> list[str]:
        """返回所有可用提示词 key。"""
        return self.prompt_manager.get_all_prompt_types()

    def get_scenario(self, key: str) -> dict | None:
        """按 key 查询场景元数据。"""
        return self.prompt_manager.get_scenario_meta(key)

    def get_quick_questions(self, key: str) -> list[str]:
        """获取指定场景的快捷问题列表。未命中返回空列表。"""
        meta = self.prompt_manager.get_scenario_meta(key)
        if meta is None:
            return []
        return list(meta.get("quick_questions", []))

    # ------------------------------------------------------------------
    # v2.0 新增：真实 LLM 调用（OpenAI 兼容接口）
    # ------------------------------------------------------------------
    def _get_config_manager(self):
        """懒加载 ConfigManager（避免循环导入）。"""
        if self._config_manager is None:
            try:
                from core.config_manager import ConfigManager
                self._config_manager = ConfigManager()
            except Exception:
                logger.exception("[AIIntegration] 加载 ConfigManager 失败")
        return self._config_manager

    def _get_llm_config(self) -> dict:
        """读取 LLM 配置（兼容新旧字段名）。"""
        cm = self._get_config_manager()
        if cm is None:
            return {}
        provider = cm.get("ai_provider", "deepseek") or "deepseek"
        # 新字段优先，旧字段兜底
        api_key = cm.get("ai_api_key", "") or ""
        if not api_key:
            api_key = cm.get(f"{provider}_api_key", "") or ""
        api_url = cm.get("ai_api_url", "") or ""
        if not api_url:
            api_url = PROVIDER_BASE_URLS.get(provider, "")
        model = cm.get("ai_model", "") or ""
        if not model:
            model = cm.get(f"{provider}_model", "") or ""
        try:
            temperature = float(cm.get("ai_temperature", 0.7) or 0.7)
        except (TypeError, ValueError):
            temperature = 0.7
        try:
            max_tokens = int(cm.get("ai_max_tokens", 2048) or 2048)
        except (TypeError, ValueError):
            max_tokens = 2048
        return {
            "provider": provider,
            "api_key": api_key,
            "api_url": api_url,
            "model": model,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }

    def _build_chat_messages(self, message: str, context: dict | None) -> list[dict]:
        """根据 scenario_key 构建完整 messages（system + user）。"""
        context = context or {}
        scenario_key = context.get("scenario_key", "general_chat")
        # 附加上下文（计算结果/材料/项目/设计参数）
        extra_ctx = []
        for k in ("calc_results", "material", "project", "design_params"):
            v = context.get(k)
            if v:
                extra_ctx.append(f"{k}: {v}")
        user_input = message
        if extra_ctx:
            user_input = message + "\n\n【当前上下文】\n" + "\n".join(extra_ctx)
        try:
            return build_messages(scenario_key, user_input)
        except Exception:
            return [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_input},
            ]

    def chat(self, message: str, context: dict | None = None) -> str:
        """同步调用 LLM，返回完整回答。

        未配置 API Key / 模型时抛 ValueError；网络或接口错误抛 RuntimeError，
        由 AIService.chat 捕获并返回错误提示，避免静默回退到模板预览。
        """
        if httpx is None:
            raise RuntimeError("httpx 未安装，无法调用 LLM")
        cfg = self._get_llm_config()
        if not cfg.get("api_key"):
            raise ValueError("未配置 API 密钥，请在「AI 设置」页配置后重试")
        if not cfg.get("model"):
            raise ValueError("未配置模型名称，请在「AI 设置」页配置后重试")

        messages = self._build_chat_messages(message, context)
        url = cfg["api_url"].rstrip("/") + "/chat/completions"
        headers = {
            "Authorization": f"Bearer {cfg['api_key']}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": cfg["model"],
            "messages": messages,
            "temperature": cfg["temperature"],
            "max_tokens": cfg["max_tokens"],
            "stream": False,
        }
        try:
            with httpx.Client(timeout=60.0) as client:
                resp = client.post(url, headers=headers, json=payload)
                resp.raise_for_status()
                data = resp.json()
                content = (
                    data.get("choices", [{}])[0]
                    .get("message", {})
                    .get("content", "")
                )
                return content or ""
        except httpx.HTTPStatusError as e:
            err = f"LLM HTTP {e.response.status_code}: {e.response.text[:300]}"
            logger.error(f"[AIIntegration] {err}")
            raise RuntimeError(err)
        except Exception:
            logger.exception("[AIIntegration] 调用 LLM 失败")
            raise

    def chat_stream(self, message: str, context: dict | None = None):
        """流式调用 LLM（生成器，逐块 yield 文本）。

        配置缺失时 yield 错误提示字符串；调用失败时 yield 错误信息。
        """
        if httpx is None:
            yield "httpx 未安装，无法调用 LLM"
            return
        cfg = self._get_llm_config()
        if not cfg.get("api_key"):
            yield "未配置 API 密钥，请在「AI 设置」页配置后重试"
            return
        if not cfg.get("model"):
            yield "未配置模型名称，请在「AI 设置」页配置后重试"
            return

        messages = self._build_chat_messages(message, context)
        url = cfg["api_url"].rstrip("/") + "/chat/completions"
        headers = {
            "Authorization": f"Bearer {cfg['api_key']}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": cfg["model"],
            "messages": messages,
            "temperature": cfg["temperature"],
            "max_tokens": cfg["max_tokens"],
            "stream": True,
        }
        try:
            with httpx.Client(timeout=120.0) as client:
                with client.stream("POST", url, headers=headers, json=payload) as resp:
                    resp.raise_for_status()
                    for line in resp.iter_lines():
                        if not line:
                            continue
                        if line.startswith("data: "):
                            line = line[6:]
                        if line.strip() == "[DONE]":
                            break
                        try:
                            chunk = json.loads(line)
                            delta = (
                                chunk.get("choices", [{}])[0]
                                .get("delta", {})
                                .get("content", "")
                            )
                            if delta:
                                yield delta
                        except (json.JSONDecodeError, IndexError, KeyError):
                            continue
        except Exception:
            logger.exception("[AIIntegration] 流式调用失败")
            yield "\n[流式调用失败，请稍后重试]"