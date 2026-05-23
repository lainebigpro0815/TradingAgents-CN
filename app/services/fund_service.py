"""基金数据服务"""
import logging
from typing import Dict, Any, List
from dataclasses import dataclass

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
        use_4433 = request.get("use_4433", False)
        funds = []
        if use_4433:
            funds = await self.akshare.screen_funds_4433()
        # 应用多因子筛选条件
        fund_types = request.get("fund_types", [])
        max_drawdown = request.get("max_drawdown")
        min_sharpe = request.get("min_sharpe")
        sort_by = request.get("sort_by", "return_1y")
        page = request.get("page", 1)
        page_size = request.get("page_size", 20)

        filtered = funds
        if fund_types and len(fund_types) > 0:
            filtered = [f for f in filtered if f.get("fund_type") in fund_types]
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
