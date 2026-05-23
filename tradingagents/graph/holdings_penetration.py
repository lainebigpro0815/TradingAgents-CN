"""持仓穿透分析节点"""
import logging
from typing import Dict, Any
from langchain_core.messages import HumanMessage, AIMessage

logger = logging.getLogger(__name__)


class HoldingsPenetration:
    """持仓穿透分析 - 提取前五大重仓股做快速分析"""

    def __init__(self, llm, toolkit):
        self.llm = llm
        self.toolkit = toolkit

    def analyze(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """执行持仓穿透分析并更新状态"""
        try:
            fundamentals_report = state.get("fundamentals_report", "")
            if not fundamentals_report or "前十大重仓股" not in fundamentals_report:
                return {"messages": [AIMessage(content="[持仓穿透] 未发现持仓数据，跳过穿透分析")]}

            penetration_prompt = f"""基于以下分析结果，进行持仓穿透分析：

            {fundamentals_report}

            请分析：
            1. 重仓股的行业分布和集中度风险
            2. 前5大重仓股的质量评估
            3. 持仓结构的整体风险水平
            """

            messages = [HumanMessage(content=penetration_prompt)]
            result = self.llm.invoke(messages)
            penetration_report = result.content if hasattr(result, 'content') else str(result)

            logger.info(f"[持仓穿透] 分析完成，报告长度: {len(penetration_report)}")
            return {
                "messages": [AIMessage(content=f"[持仓穿透分析]\n{penetration_report}")],
                "penetration_report": penetration_report,
            }

        except Exception as e:
            logger.error(f"[持仓穿透] 分析失败: {e}")
            return {"messages": [AIMessage(content=f"[持仓穿透] 分析失败: {e}")]}
