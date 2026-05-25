"""AKShare 基金数据提供器"""
import asyncio
import logging
import math
from datetime import datetime
from typing import Optional, Dict, Any, List

from tradingagents.dataflows.providers.china.fund_sector import classify_fund_sector

logger = logging.getLogger(__name__)


def _safe_float(val, default=None):
    """安全转换浮点数，过滤 NaN/Inf"""
    if val is None:
        return default
    try:
        f = float(val)
        if math.isnan(f) or math.isinf(f):
            return default
        return f
    except (ValueError, TypeError):
        return default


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
            df = await self._call_ak("fund_portfolio_hold_em", symbol=code, date=year)
            holdings = []
            for _, row in df.iterrows():
                holdings.append({
                    "stock_code": str(row.iloc[1]),
                    "stock_name": str(row.iloc[2]) if len(row) > 2 else "",
                    "ratio": float(row.iloc[3]) if len(row) > 3 and row.iloc[3] else 0,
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

    async def get_fund_list(self) -> List[Dict[str, Any]]:
        """获取全部基金列表（合并排行数据 + 评级/类型/经理/公司数据）"""
        cache_key = "fund_list_all"
        if self.cache and (cached := await self.cache.get(cache_key)):
            return cached
        try:
            # 并行获取两个数据源
            import asyncio as _asyncio
            loop = _asyncio.get_event_loop()
            rank_future = loop.run_in_executor(None, lambda: __import__("akshare").fund_open_fund_rank_em(symbol="全部"))
            rating_future = loop.run_in_executor(None, lambda: __import__("akshare").fund_rating_all())
            df, rating_df = await _asyncio.gather(rank_future, rating_future)
        except Exception as e:
            logger.error(f"获取基金列表失败: {e}")
            return []

        try:
            # 构建评级索引：code → {type, manager, company, ratings}
            rating_index: Dict[str, Dict] = {}
            for _, row in rating_df.iterrows():
                code = str(row.get("代码", ""))
                if code:
                    rating_index[code] = {
                        "fund_type": str(row.get("类型", "")),
                        "manager": str(row.get("基金经理", "")),
                        "company": str(row.get("基金公司", "")),
                        "rating_stars": _safe_float(row.get("5星评级家数"), 0),
                        "rating_shanghai": _safe_float(row.get("上海证券")),
                        "rating_merchants": _safe_float(row.get("招商证券")),
                        "rating_jian": _safe_float(row.get("济安金信")),
                        "rating_morningstar": _safe_float(row.get("晨星评级")),
                    }

            funds = []
            for _, row in df.iterrows():
                code = str(row.get("基金代码", ""))
                extra = rating_index.get(code, {})
                fund_name = str(row.get("基金简称", ""))
                fund_type = extra.get("fund_type", "")
                sector = classify_fund_sector(fund_name, fund_type)
                funds.append({
                    "code": code,
                    "name": fund_name,
                    "fund_type": fund_type,
                    "sector": sector,
                    "manager": extra.get("manager", ""),
                    "company": extra.get("company", ""),
                    "date": str(row.get("日期", "")),
                    "nav": _safe_float(row.get("单位净值")),
                    "acc_nav": _safe_float(row.get("累计净值")),
                    "daily_return": _safe_float(row.get("日增长率")),
                    "return_1w": _safe_float(row.get("近1周")),
                    "return_1m": _safe_float(row.get("近1月")),
                    "return_3m": _safe_float(row.get("近3月")),
                    "return_6m": _safe_float(row.get("近6月")),
                    "return_1y": _safe_float(row.get("近1年")),
                    "return_2y": _safe_float(row.get("近2年")),
                    "return_3y": _safe_float(row.get("近3年")),
                    "return_ytd": _safe_float(row.get("今年来")),
                    "return_since_inception": _safe_float(row.get("成立来")),
                    "fee": str(row.get("手续费", "")),
                    "scale": None,
                    "years": None,
                    "max_drawdown": None,
                    "sharpe": None,
                    "rating_stars": extra.get("rating_stars"),
                    "rating_shanghai": extra.get("rating_shanghai"),
                    "rating_merchants": extra.get("rating_merchants"),
                    "rating_jian": extra.get("rating_jian"),
                    "rating_morningstar": extra.get("rating_morningstar"),
                })
            if self.cache:
                await self.cache.set(cache_key, funds, "screening")
            return funds
        except Exception as e:
            logger.error(f"处理基金列表数据失败: {e}")
            return []

    async def screen_funds_4433(self) -> List[Dict[str, Any]]:
        """4433法则筛选（基于全量基金列表）"""
        return await self.get_fund_list()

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
        """获取股票/基金相关新闻"""
        cache_key = f"stock_news_{code}"
        if self.cache and (cached := await self.cache.get(cache_key)):
            return cached
        try:
            import pandas as pd
            old_infer = pd.options.future.infer_string
            pd.options.future.infer_string = False
            try:
                df = await self._call_ak("stock_news_em", symbol=code)
            finally:
                pd.options.future.infer_string = old_infer
            news = []
            if df is not None and len(df) > 0:
                for _, row in df.head(20).iterrows():
                    news.append({
                        "title": str(row.iloc[1]) if len(row) > 1 else "",
                        "content": str(row.iloc[2])[:200] if len(row) > 2 else "",
                        "date": str(row.iloc[3]) if len(row) > 3 else "",
                        "source": str(row.iloc[4]) if len(row) > 4 else "",
                        "url": str(row.iloc[5]) if len(row) > 5 else "",
                    })
            if self.cache:
                await self.cache.set(cache_key, news, "news")
            return news
        except Exception as e:
            logger.error(f"获取新闻失败 {code}: {e}")
            return []

    async def get_stock_news_batch(self, stock_codes: List[str]) -> Dict[str, List[Dict[str, Any]]]:
        """批量获取多只股票的新闻（最多10只以避免请求过多）"""
        result = {}
        codes_to_query = stock_codes[:10]
        if len(stock_codes) > 10:
            logger.warning(f"新闻批量查询仅处理前10只（共请求{len(stock_codes)}只），已截断")
        for code in codes_to_query:
            news = await self.get_fund_news(code)
            if news:
                result[code] = news
        return result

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

    async def get_fund_estimated_nav(self, code: str) -> Dict[str, Any]:
        """获取基金当日估算净值（天天基金 fundgz API）"""
        import re, json
        try:
            import aiohttp
        except ImportError:
            import requests as _req
            url = f"http://fundgz.1234567.com.cn/js/{code}.js"
            resp = _req.get(url, timeout=5)
            text = resp.text
        else:
            url = f"http://fundgz.1234567.com.cn/js/{code}.js"
            async with aiohttp.ClientSession() as session:
                async with session.get(url, timeout=aiohttp.ClientTimeout(total=5)) as resp:
                    text = await resp.text()
        match = re.search(r"jsonpgz\((.*?)\)", text)
        if not match:
            return {}
        data = json.loads(match.group(1))
        return {
            "fund_code": data.get("fundcode", code),
            "fund_name": data.get("name", ""),
            "estimated_nav": _safe_float(data.get("gsz")),
            "estimated_change_pct": _safe_float(data.get("gszzl")),
            "published_nav": _safe_float(data.get("dwjz")),
            "nav_date": data.get("jzrq", ""),
            "estimate_time": data.get("gztime", ""),
        }
