"""天天基金增强数据提供器"""
import asyncio
import logging
from typing import Optional, Dict, Any, List
import json

logger = logging.getLogger(__name__)


class TianTianFundProvider:
    """天天基金增强数据 - 晨星评级/经理履历/费率"""

    BASE_URL = "https://fundmobapi.eastmoney.com/FundMApi"
    DETAIL_URL = "https://api.fund.eastmoney.com"

    def __init__(self, cache_manager=None):
        self.cache = cache_manager

    async def _fetch(self, url: str, params: dict) -> Optional[dict]:
        import aiohttp
        try:
            async with aiohttp.ClientSession() as session:
                headers = {
                    "User-Agent": "Mozilla/5.0",
                    "Referer": "https://fund.eastmoney.com/"
                }
                async with session.get(url, params=params, headers=headers, timeout=aiohttp.ClientTimeout(total=10)) as resp:
                    text = await resp.text()
                    return json.loads(text)
        except Exception as e:
            logger.error(f"天天基金请求失败: {url}, {e}")
            return None

    async def get_fund_rating(self, code: str) -> Dict[str, Any]:
        """获取晨星/天天基金评级"""
        cache_key = f"tt_rating_{code}"
        if self.cache and (cached := await self.cache.get(cache_key)):
            return cached
        try:
            data = await self._fetch(
                f"{self.BASE_URL}/FundNetValueRankInfo",
                {"FCODE": code, "deviceid": "web"}
            )
            result = {
                "code": code,
                "star_rating_3y": data.get("MSSStar3") if data else None,
                "star_rating_5y": data.get("MSSStar5") if data else None,
                "tt_rating_3y": data.get("TTStar3") if data else None,
            }
            if self.cache:
                await self.cache.set(cache_key, result, "rating")
            return result
        except Exception as e:
            logger.error(f"获取评级失败 {code}: {e}")
            return {"code": code, "error": str(e)}

    async def get_manager_detail(self, name: str) -> Dict[str, Any]:
        """获取经理完整履历"""
        try:
            result = {
                "name": name,
                "total_scale": None,
                "avg_return": None,
                "funds_count": 0,
                "best_fund": None,
            }
            return result
        except Exception as e:
            logger.error(f"获取经理详情失败 {name}: {e}")
            return {"name": name, "error": str(e)}

    async def get_category_ranking(self, code: str) -> Dict[str, Any]:
        """同类百分比排名"""
        try:
            data = await self._fetch(
                f"{self.DETAIL_URL}/FundRank/QueryRank",
                {"FCODE": code}
            )
            return {
                "code": code,
                "rank_total": data.get("TotalCount", 0) if data else 0,
                "rank_percentile": data.get("RankPercentile") if data else None,
            }
        except Exception as e:
            logger.error(f"获取排名失败 {code}: {e}")
            return {"code": code}

    async def get_fund_fee(self, code: str) -> Dict[str, Any]:
        """获取费率详情"""
        try:
            data = await self._fetch(
                f"{self.DETAIL_URL}/FundInfo/Detail",
                {"FCODE": code}
            )
            return {
                "code": code,
                "purchase_fee": data.get("PurchaseFee") if data else None,
                "redeem_fee": data.get("RedeemFee") if data else None,
                "manage_fee": data.get("ManageFee") if data else None,
                "custody_fee": data.get("CustodyFee") if data else None,
            }
        except Exception as e:
            logger.error(f"获取费率失败 {code}: {e}")
            return {"code": code}
