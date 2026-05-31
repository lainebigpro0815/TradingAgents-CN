"""
证据自动收集器 — LLM搜索最新行业动态，生成结构化贝叶斯证据
"""

import json
import logging
from app.utils.llm_utils import call_deepseek_json, deepseek_enabled

logger = logging.getLogger(__name__)

PROMPT = """你是Serenity团队的证据分析师。针对投资假设收集最新证据。

假设: {sector_name}板块中，"{bottleneck_name}"是关键瓶颈: {bottleneck_desc}

⚠️ 严格限制：只采用2025年12月到2026年6月（近6个月）内发生的真实事件。早于2025年12月的事件一律排除。时效性不明确的证据不要用。

每条证据需包含:
1. 方向: bullish=强化了该节点是瓶颈; bearish=瓶颈正在被化解
2. 强度(0-1)和可靠性(0-1)

至少3条，最多8条。严格返回JSON:
{{
  "evidence": [
    {{
      "type": "industry_news|patent|long_term_contract|capacity_expansion|regulatory_filing|competitive_moat|financial_report",
      "direction": "bullish|bearish",
      "strength": 0.0到1.0,
      "source_reliability": 0.0到1.0,
      "description": "证据内容，必须包含具体时间（如'2026年3月'）"
    }}
  ]
}}

注意: 每条证据description必须包含时间点。基于真实信息，不编造。近6个月无相关证据时宁可少返回，不凑旧数据。"""


class AutoEvidenceCollector:
    """LLM驱动的证据自动收集器"""

    @staticmethod
    async def collect_evidence(
        sector_name: str,
        bottleneck_name: str,
        bottleneck_desc: str,
    ) -> dict:
        """收集针对某个瓶颈的最新证据"""
        if not deepseek_enabled():
            return {"success": False, "error": "DeepSeek未启用", "evidence": []}

        prompt = PROMPT.format(
            sector_name=sector_name,
            bottleneck_name=bottleneck_name,
            bottleneck_desc=bottleneck_desc,
        )

        try:
            result = await call_deepseek_json(prompt, temperature=0.6, max_tokens=3000)
            if not result.get("enabled", True):
                return {"success": False, "error": result.get("error", "LLM失败"), "evidence": []}

            evidence_list = result.get("evidence", [])
            if not evidence_list:
                return {"success": False, "error": "未找到相关证据", "evidence": []}

            for ev in evidence_list:
                ev["strength"] = max(0.1, min(1.0, float(ev.get("strength", 0.5))))
                ev["source_reliability"] = max(0.1, min(1.0, float(ev.get("source_reliability", 0.5))))
                if ev.get("direction") not in ("bullish", "bearish"):
                    ev["direction"] = "bullish"

            # 硬过滤：只保留近6个月的证据
            import re
            from datetime import datetime
            cutoff = datetime(2025, 12, 1)  # 2025年12月之后
            filtered = []
            rejected = 0
            for ev in evidence_list:
                desc = ev.get("description", "")
                # 提取年份和月份
                found = False
                for m in re.finditer(r'(20\d{2})\s*年\s*(\d{1,2})\s*月', desc):
                    y, mo = int(m.group(1)), int(m.group(2))
                    try:
                        d = datetime(y, mo, 1)
                        if d >= cutoff:
                            found = True
                        break
                    except ValueError:
                        continue
                # 也匹配 "2026Q1" "2025Q4" 等季度格式
                if not found:
                    for m in re.finditer(r'(20\d{2})\s*Q([1-4])', desc):
                        y, q = int(m.group(1)), int(m.group(2))
                        d = datetime(y, (q - 1) * 3 + 1, 1)
                        if d >= cutoff:
                            found = True
                        break
                if found:
                    filtered.append(ev)
                else:
                    rejected += 1

            logger.info(f"证据过滤: {len(evidence_list)}条中保留{len(filtered)}条(近6月), 剔除{rejected}条(过期/无日期)")

            if len(filtered) < 2:
                return {"success": False, "error": f"近6月有效证据不足(仅{len(filtered)}条，剔除{rejected}条过期数据)，建议等待更多行业动态", "evidence": filtered}

            return {"success": True, "evidence": filtered}

        except json.JSONDecodeError as e:
            return {"success": False, "error": f"JSON解析失败: {e}", "evidence": []}
        except Exception as e:
            logger.error(f"证据收集失败: {e}", exc_info=True)
            return {"success": False, "error": str(e), "evidence": []}
