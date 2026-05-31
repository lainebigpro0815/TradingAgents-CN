"""
板块瓶颈自动发现 — LLM驱动的贝叶斯先验构建

利用 DeepSeek 分析任意行业板块的供应链瓶颈并输出先验概率。
"""

import json
import logging
from app.utils.llm_utils import call_deepseek_json, deepseek_enabled

logger = logging.getLogger(__name__)

PROMPT = """你是一位顶级产业分析师。用贝叶斯思维分析板块瓶颈。

板块: {sector_name}

分析要求:
1. 拆解产业链（上游→中游→下游）
2. 识别"必经之路"瓶颈节点（技术/产能/地缘/政策/人才）
3. 对每个瓶颈给出先验概率P(H)（0-1，12个月内成为关键瓶颈的概率）和置信度

严格返回JSON（不要其他文字）:
{{
  "sector_name": "{sector_name}",
  "supply_chain": "产业链简述（100字）",
  "bottlenecks": [
    {{
      "name": "瓶颈名",
      "type": "technology|supply_chain|regulatory|capacity|geopolitical|talent",
      "description": "为何是瓶颈（50字）",
      "prior_probability": 0.0到1.0,
      "confidence": 0.0到1.0,
      "related_companies": ["公司1", "公司2"],
      "trigger_events": ["触发事件1"]
    }}
  ],
  "overall_assessment": "整体风险评估（50字）"
}}

注意: prior_probability要客观，多数瓶颈应在0.2-0.6之间，只有真正稀缺不可替代的才给0.7以上。"""


class SectorAnalyzer:
    """板块瓶颈自动发现器"""

    @staticmethod
    async def analyze_sector(sector_name: str) -> dict:
        """分析板块，返回结构化瓶颈列表"""
        if not deepseek_enabled():
            return {"success": False, "error": "DeepSeek未启用，请在.env中设置 DEEPSEEK_ENABLED=true"}

        try:
            result = await call_deepseek_json(
                PROMPT.format(sector_name=sector_name),
                temperature=0.4, max_tokens=4000,
            )
            if not result.get("enabled", True):
                return {"success": False, "error": result.get("error", "LLM调用失败")}

            bottlenecks = result.get("bottlenecks", [])
            if not bottlenecks:
                return {"success": False, "error": "LLM未识别出瓶颈"}

            for bn in bottlenecks:
                bn["prior_probability"] = max(0.05, min(0.95, float(bn.get("prior_probability", 0.3))))
                bn["confidence"] = max(0.1, min(1.0, float(bn.get("confidence", 0.5))))
                valid_types = {"technology", "supply_chain", "regulatory", "capacity", "geopolitical", "talent"}
                if bn.get("type") not in valid_types:
                    bn["type"] = "technology"

            result["success"] = True
            return result

        except json.JSONDecodeError as e:
            return {"success": False, "error": f"JSON解析失败: {e}"}
        except Exception as e:
            logger.error(f"板块分析失败: {e}", exc_info=True)
            return {"success": False, "error": str(e)}
