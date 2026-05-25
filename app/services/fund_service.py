"""基金数据服务"""
import logging
from typing import Dict, Any, List
from dataclasses import dataclass

from app.utils.llm_utils import call_deepseek_json, deepseek_enabled
from tradingagents.dataflows.providers.china.fund_akshare import FundAKShareProvider
from tradingagents.dataflows.providers.china.fund_tiantian import TianTianFundProvider

logger = logging.getLogger(__name__)


@dataclass
class FundService:
    """基金数据服务 - 封装缓存 + 多数据源"""

    akshare: FundAKShareProvider
    tiantian: TianTianFundProvider

    async def get_fund_info(self, code: str) -> Dict[str, Any]:
        return await self.akshare.get_fund_info(code)

    async def get_fund_nav(self, code: str) -> Dict[str, Any]:
        return await self.akshare.get_fund_nav(code)

    async def get_fund_estimated_nav(self, code: str) -> Dict[str, Any]:
        return await self.akshare.get_fund_estimated_nav(code)

    async def get_fund_holdings(self, code: str, year: str = "") -> List[Dict[str, Any]]:
        return await self.akshare.get_fund_holdings(code, year)

    async def get_fund_manager(self, code: str) -> Dict[str, Any]:
        ak_result = await self.akshare.get_fund_manager(code)
        if ak_result.get("name"):
            tt_result = await self.tiantian.get_manager_detail(ak_result["name"])
            ak_result.update(tt_result)
        return ak_result

    async def screen_funds(self, request: Dict[str, Any]) -> Dict[str, Any]:
        """基金筛选"""
        funds = await self.akshare.get_fund_list()
        # 应用多因子筛选条件
        fund_types = request.get("fund_types", [])
        sectors = request.get("sectors", [])
        min_scale = request.get("min_scale")
        min_years = request.get("min_years")
        max_drawdown = request.get("max_drawdown")
        min_sharpe = request.get("min_sharpe")
        sort_by = request.get("sort_by", "return_1y")
        page = request.get("page", 1)
        page_size = request.get("page_size", 20)

        filtered = funds
        if fund_types and len(fund_types) > 0:
            filtered = [f for f in filtered if f.get("fund_type") in fund_types]
        if sectors and len(sectors) > 0:
            filtered = [f for f in filtered if f.get("sector") in sectors]
        if min_scale is not None and min_scale != 0:
            filtered = [f for f in filtered if f.get("scale") is None or f["scale"] >= min_scale]
        if min_years is not None and min_years != 0:
            filtered = [f for f in filtered if f.get("years") is None or f["years"] >= min_years]
        if max_drawdown is not None and max_drawdown != 0:
            filtered = [f for f in filtered if f.get("max_drawdown") is None or abs(f["max_drawdown"]) <= abs(max_drawdown)]
        if min_sharpe is not None and min_sharpe != 0:
            filtered = [f for f in filtered if f.get("sharpe") is None or f["sharpe"] >= min_sharpe]

        # 排序
        reverse = True
        if sort_by == "max_drawdown":
            reverse = False
        filtered.sort(key=lambda x: x.get(sort_by) or 0, reverse=reverse)

        total = len(filtered)
        start = (page - 1) * page_size
        paginated = filtered[start:start + page_size]

        return {"funds": paginated, "total": total, "page": page, "page_size": page_size}

    async def get_categories(self) -> List[str]:
        return ["股票型", "混合型", "债券型", "指数型", "ETF", "货币型", "QDII"]

    async def analyze_news_sentiment(self, code: str) -> Dict[str, Any]:
        """基于基金赛道+资讯的大模型多空判断"""
        fund_info = await self.get_fund_info(code)
        fund_name = fund_info.get("name", code)
        fund_type = fund_info.get("fund_type", "")
        sector = fund_info.get("sector", "")

        if not deepseek_enabled():
            return {"enabled": False, "signal": "neutral", "message": "DeepSeek未启用"}

        prompt = f"""作为专业基金经理，分析这只基金的资讯面多空信号：

**基金信息：**
- 名称：{fund_name}
- 代码：{code}
- 类型：{fund_type}
- 赛道：{sector}

请基于当前市场环境和该赛道的最新动态，给出多空判断。返回JSON（只返回JSON，无其他文字）：
{{"signal":"bullish/neutral/bearish","confidence":0-100,"score":-100到+100的多空评分,"key_factors":["利好因素1","利好/利空因素2"],"sector_outlook":"赛道前景50字概述","action_suggestion":"操作建议50字","risk_warning":"风险提示50字"}}"""

        result = await call_deepseek_json(prompt, temperature=0.3, max_tokens=1000)
        if result.get("enabled") and "error" not in result:
            result["fund_code"] = code
            result["fund_name"] = fund_name
            result["sector"] = sector
        return result

    async def analyze_holdings_multi_agent(self, code: str) -> Dict[str, Any]:
        """多智能体基金持仓分析 - 模拟多agent辩论流程对持仓进行评估"""
        fund_info = await self.get_fund_info(code)
        fund_name = fund_info.get("name", code)
        holdings = await self.get_fund_holdings(code)

        if not deepseek_enabled():
            return {"enabled": False, "message": "DeepSeek未启用"}

        if not holdings:
            return {"enabled": True, "message": "暂无持仓数据", "holdings_count": 0}

        holdings_text = "\n".join([
            f"{i+1}. {h.get('stock_name', '')}({h.get('stock_code', '')}) 占比{h.get('ratio', 0):.2f}%"
            for i, h in enumerate(holdings[:10])
        ])

        prompt = f"""模拟专业多智能体投资委员会，对基金持仓进行多维度辩论分析：

**基金：** {fund_name}({code})
**前十大持仓：**
{holdings_text}

你需要模拟以下5个角色依次发表观点，最后给出综合判断：

1. **市场分析师**：分析持仓股票的宏观环境和行业趋势
2. **基本面分析师**：评估持仓公司的财务质量和估值水平
3. **技术分析师**：判断持仓股票的技术面走势
4. **风险分析师**：识别集中度风险、行业风险、流动性风险
5. **策略师**：综合以上观点，给出操作建议

返回JSON（只返回JSON，无其他文字）：
{{"agents":{{"market_analyst":"市场分析师观点100字","fundamental_analyst":"基本面分析师观点100字","technical_analyst":"技术面分析师观点100字","risk_analyst":"风险分析师观点100字","strategist":"策略师综合观点100字"}},"consensus":"bullish/neutral/bearish","confidence":0-100,"score":-100到+100,"strengths":["优势1","优势2"],"weaknesses":["劣势1","劣势2"],"recommendation":"综合投资建议150字","risk_level":"低/中/高"}}"""

        result = await call_deepseek_json(prompt, temperature=0.5, max_tokens=3000)
        if result.get("enabled") and "error" not in result:
            result["fund_code"] = code
            result["fund_name"] = fund_name
            result["holdings_count"] = len(holdings)
        return result

    async def get_fund_summary(self, code: str) -> Dict[str, Any]:
        """获取基金综合摘要"""
        info = await self.get_fund_info(code)
        rating = await self.tiantian.get_fund_rating(code)
        rank = await self.tiantian.get_category_ranking(code)
        return {
            "code": code,
            "info": info,
            "rating": rating,
            "ranking": rank,
        }
