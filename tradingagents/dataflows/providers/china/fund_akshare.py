"""AKShare 基金数据提供器"""
import asyncio
import logging
from datetime import datetime
from typing import Optional, Dict, Any, List

logger = logging.getLogger(__name__)


class FundAKShareProvider:
    """封装 AKShare 基金接口"""

    def __init__(self, cache_manager: Optional["FundCacheManager"] = None):
        self.cache = cache_manager

    async def _call_ak(self, func_name: str, *args, **kwargs):
        """在 asyncio executor 中调用同步 AKShare 函数"""
        import akshare as ak
        loop = asyncio.get_event_loop()
        func = getattr(ak, func_name)
        return await loop.run_in_executor(None, lambda: func(*args, **kwargs))

    async def get_fund_nav(self, code: str) -> Dict[str, Any]:
        """获取基金净值历史走势"""
        cache_key = f"fund_nav_{code}"
        if self.cache and (cached := await self.cache.get(cache_key)):
            return cached
        try:
            df = await self._call_ak("fund_open_fund_info_em", symbol=code, indicator="单位净值走势")
            navs = []
            for _, row in df.iterrows():
                navs.append({
                    "date": str(row.iloc[0]),
                    "unit_nav": float(row.iloc[1]) if row.iloc[1] else 0,
                    "accumulated_nav": float(row.iloc[2]) if row.iloc[2] else 0,
                    "daily_return": float(row.iloc[3]) if len(row) > 3 and row.iloc[3] else None,
                })
            result = {"code": code, "navs": navs, "count": len(navs)}
            if self.cache:
                await self.cache.set(cache_key, result, "nav")
            return result
        except Exception as e:
            logger.error(f"获取基金净值失败 {code}: {e}")
            return {"code": code, "navs": [], "error": str(e)}

    async def get_fund_holdings(self, code: str, year: str = "") -> List[Dict[str, Any]]:
        """获取基金前十大重仓股"""
        if not year:
            year = str(datetime.now().year)
        cache_key = f"fund_holdings_{code}_{year}"
        if self.cache and (cached := await self.cache.get(cache_key)):
            return cached
        try:
            df = await self._call_ak("fund_portfolio_hold_detail_em", symbol=code, date=year)
            holdings = []
            for _, row in df.iterrows():
                holdings.append({
                    "stock_code": str(row.iloc[0]),
                    "stock_name": str(row.iloc[1]) if len(row) > 1 else "",
                    "ratio": float(row.iloc[2]) if len(row) > 2 and row.iloc[2] else 0,
                })
            if self.cache:
                await self.cache.set(cache_key, holdings, "holdings")
            return holdings
        except Exception as e:
            logger.error(f"获取基金持仓失败 {code}: {e}")
            return []

    async def get_fund_info(self, code: str) -> Dict[str, Any]:
        """获取基金基本信息"""
        cache_key = f"fund_info_{code}"
        if self.cache and (cached := await self.cache.get(cache_key)):
            return cached
        try:
            df = await self._call_ak("fund_individual_basic_info_xq", symbol=code)
            row = df.iloc[0] if len(df) > 0 else None
            result = {
                "code": code,
                "name": str(row.iloc[1]) if row is not None and len(row) > 1 else code,
                "fund_type": str(row.iloc[2]) if row is not None and len(row) > 2 else "",
                "scale": float(row.iloc[3]) if row is not None and len(row) > 3 and row.iloc[3] else None,
                "establish_date": str(row.iloc[4]) if row is not None and len(row) > 4 else None,
                "company": str(row.iloc[5]) if row is not None and len(row) > 5 else None,
            }
            if self.cache:
                await self.cache.set(cache_key, result, "info")
            return result
        except Exception as e:
            logger.error(f"获取基金信息失败 {code}: {e}")
            return {"code": code, "error": str(e)}

    async def get_fund_manager(self, code: str) -> Dict[str, Any]:
        """获取基金经理信息"""
        cache_key = f"fund_manager_{code}"
        if self.cache and (cached := await self.cache.get(cache_key)):
            return cached
        try:
            df = await self._call_ak("fund_manager", fund=code)
            if df is not None and len(df) > 0:
                row = df.iloc[0]
                result = {
                    "name": str(row.get("姓名", "")),
                    "fund_code": code,
                    "experience": str(row.get("任职时间", "")) if "任职时间" in df.columns else None,
                    "managed_funds": int(row.get("在管基金数量", 0)) if "在管基金数量" in df.columns else 0,
                    "total_scale": float(row.get("在管基金规模", 0)) if "在管基金规模" in df.columns else None,
                }
            else:
                result = {"name": "", "fund_code": code}
            if self.cache:
                await self.cache.set(cache_key, result, "manager")
            return result
        except Exception as e:
            logger.error(f"获取基金经理失败 {code}: {e}")
            return {"name": "", "fund_code": code, "error": str(e)}

    async def screen_funds_4433(self) -> List[Dict[str, Any]]:
        """4433法则筛选"""
        cache_key = "fund_screening_4433"
        if self.cache and (cached := await self.cache.get(cache_key)):
            return cached
        try:
            df = await self._call_ak("fund_rating_4433")
            funds = []
            for _, row in df.iterrows():
                funds.append({
                    "code": str(row.get("基金代码", "")),
                    "name": str(row.get("基金简称", "")),
                    "fund_type": str(row.get("基金类型", "")),
                    "return_3m": float(row.get("近3月", 0)) if row.get("近3月") else None,
                    "return_1y": float(row.get("近1年", 0)) if row.get("近1年") else None,
                    "return_3y": float(row.get("近3年", 0)) if row.get("近3年") else None,
                    "sharpe": float(row.get("夏普比率", 0)) if row.get("夏普比率") else None,
                    "max_drawdown": float(row.get("最大回撤", 0)) if row.get("最大回撤") else None,
                })
            if self.cache:
                await self.cache.set(cache_key, funds, "screening")
            return funds
        except Exception as e:
            logger.error(f"4433筛选失败: {e}")
            return []

    async def get_fund_ranking(self, category: str = "全部") -> List[Dict[str, Any]]:
        """获取同类排名"""
        cache_key = f"fund_ranking_{category}"
        if self.cache and (cached := await self.cache.get(cache_key)):
            return cached
        try:
            df = await self._call_ak("fund_open_fund_rank_em", symbol=category)
            rankings = []
            for _, row in df.iterrows():
                rankings.append({
                    "code": str(row.iloc[0]),
                    "name": str(row.iloc[1]) if len(row) > 1 else "",
                    "return_1w": float(row.iloc[2]) if len(row) > 2 and row.iloc[2] else None,
                    "return_1m": float(row.iloc[3]) if len(row) > 3 and row.iloc[3] else None,
                    "return_3m": float(row.iloc[4]) if len(row) > 4 and row.iloc[4] else None,
                    "return_1y": float(row.iloc[5]) if len(row) > 5 and row.iloc[5] else None,
                })
            if self.cache:
                await self.cache.set(cache_key, rankings, "ranking")
            return rankings
        except Exception as e:
            logger.error(f"获取排名失败: {e}")
            return []

    async def get_fund_news(self, code: str) -> List[Dict[str, Any]]:
        """获取基金新闻"""
        cache_key = f"fund_news_{code}"
        if self.cache and (cached := await self.cache.get(cache_key)):
            return cached
        try:
            df = await self._call_ak("fund_news_em", fund=code)
            news = []
            if df is not None and len(df) > 0:
                rows_to_process = df.head(20)
                cols = df.columns.tolist()
                title_col = cols[0] if len(cols) > 0 else None
                time_col = cols[1] if len(cols) > 1 else None
                for _, row in rows_to_process.iterrows():
                    news.append({
                        "title": str(row[title_col]) if title_col else "",
                        "date": str(row[time_col]) if time_col else "",
                    })
            if self.cache:
                await self.cache.set(cache_key, news, "news")
            return news
        except Exception as e:
            logger.error(f"获取基金新闻失败 {code}: {e}")
            return []

    async def get_etf_info(self, code: str) -> Dict[str, Any]:
        """获取ETF实时行情"""
        cache_key = f"etf_spot_{code}"
        if self.cache and (cached := await self.cache.get(cache_key)):
            return cached
        try:
            df = await self._call_ak("fund_etf_spot_em")
            matching = df[df.iloc[:, 0].astype(str).str.contains(code)] if df is not None else None
            if matching is not None and len(matching) > 0:
                row = matching.iloc[0]
                result = {
                    "code": code,
                    "name": str(row.iloc[1]) if len(row) > 1 else "",
                    "price": float(row.iloc[2]) if len(row) > 2 and row.iloc[2] else None,
                    "change_pct": float(row.iloc[3]) if len(row) > 3 and row.iloc[3] else None,
                    "volume": float(row.iloc[4]) if len(row) > 4 and row.iloc[4] else None,
                    "fund_size": float(row.iloc[5]) if len(row) > 5 and row.iloc[5] else None,
                }
            else:
                result = {"code": code, "error": "not found"}
            if self.cache:
                await self.cache.set(cache_key, result, "etf_spot")
            return result
        except Exception as e:
            logger.error(f"获取ETF行情失败 {code}: {e}")
            return {"code": code, "error": str(e)}
