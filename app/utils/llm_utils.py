"""DeepSeek LLM 调用和 JSON 解析共享工具"""
import json
import logging
import os
from typing import Any, Dict

from openai import OpenAI

logger = logging.getLogger(__name__)


def _get_deepseek_client() -> OpenAI | None:
    api_key = os.getenv("DEEPSEEK_API_KEY")
    base_url = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com")
    if not api_key:
        return None
    return OpenAI(api_key=api_key, base_url=base_url)


def deepseek_enabled() -> bool:
    return os.getenv("DEEPSEEK_ENABLED", "false").lower() == "true" and bool(os.getenv("DEEPSEEK_API_KEY"))


async def call_deepseek_json(
    prompt: str,
    *,
    temperature: float = 0.3,
    max_tokens: int = 2000,
    model: str = "deepseek-chat",
) -> Dict[str, Any]:
    """调用 DeepSeek 并解析 JSON 响应。

    返回解析后的 dict；若成功则包含 "enabled": True，
    失败时返回 {"enabled": True, "error": "..."} 或 {"enabled": False, ...}。
    """
    import asyncio

    client = _get_deepseek_client()
    if not client:
        return {"enabled": False, "error": "DeepSeek客户端未配置"}

    try:
        loop = asyncio.get_event_loop()
        response = await loop.run_in_executor(
            None,
            lambda: client.chat.completions.create(
                model=model,
                messages=[{"role": "user", "content": prompt}],
                temperature=temperature,
                max_tokens=max_tokens,
            ),
        )

        content = response.choices[0].message.content
        if content is None:
            logger.error("DeepSeek返回空响应")
            return {"enabled": True, "error": "LLM返回空响应"}

        if "```json" in content:
            content = content.split("```json")[1].split("```")[0]
        elif "```" in content:
            content = content.split("```")[1].split("```")[0]

        result = json.loads(content.strip())
        result["enabled"] = True
        return result

    except json.JSONDecodeError as e:
        logger.error(f"DeepSeek JSON解析失败: {e}")
        return {"enabled": True, "error": "分析结果解析失败"}
    except Exception as e:
        logger.error(f"DeepSeek调用失败: {e}")
        return {"enabled": True, "error": str(e)}
