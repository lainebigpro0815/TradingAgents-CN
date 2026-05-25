"""基金数据API路由"""
from typing import Optional
from fastapi import APIRouter, Depends, Query
import logging

from app.routers.auth_db import get_current_user
from app.core.database import get_mongo_db as get_db
from app.core.response import ok, fail
from tradingagents.dataflows.providers.china.fund_akshare import FundAKShareProvider
from tradingagents.dataflows.providers.china.fund_tiantian import TianTianFundProvider
from tradingagents.dataflows.providers.china.fund_cache import FundCacheManager
from app.services.fund_service import FundService

router = APIRouter(prefix="/api/funds", tags=["基金数据"])
logger = logging.getLogger("webapi")


def get_fund_service(db=Depends(get_db)) -> FundService:
    cache = FundCacheManager(db)
    return FundService(
        akshare=FundAKShareProvider(cache),
        tiantian=TianTianFundProvider(cache)
    )


@router.get("/categories")
async def get_categories(
    user: dict = Depends(get_current_user),
    service: FundService = Depends(get_fund_service),
):
    categories = await service.get_categories()
    return ok(categories)


@router.get("/screening")
async def screen_funds(
    use_4433: bool = Query(False),
    fund_types: Optional[str] = Query(None),
    sectors: Optional[str] = Query(None),
    min_scale: Optional[float] = Query(None),
    min_years: Optional[int] = Query(None),
    max_drawdown: Optional[float] = Query(None),
    min_sharpe: Optional[float] = Query(None),
    sort_by: str = Query("return_1y"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    user: dict = Depends(get_current_user),
    service: FundService = Depends(get_fund_service),
):
    request = {
        "use_4433": use_4433,
        "fund_types": fund_types.split(",") if fund_types and fund_types.strip() else [],
        "sectors": sectors.split(",") if sectors and sectors.strip() else [],
        "min_scale": min_scale,
        "min_years": min_years,
        "max_drawdown": max_drawdown,
        "min_sharpe": min_sharpe,
        "sort_by": sort_by,
        "page": page,
        "page_size": page_size,
    }
    result = await service.screen_funds(request)
    return ok(result)


@router.get("/sectors")
async def get_sectors(
    user: dict = Depends(get_current_user),
    service: FundService = Depends(get_fund_service),
):
    """获取所有赛道分类列表（从当前基金数据动态提取）"""
    funds = await service.akshare.get_fund_list()
    sectors = sorted(set(f.get("sector", "其他") for f in funds if f.get("sector")))
    return ok(sectors)


# NOTE: /{code} 必须注册在 /categories 和 /screening 之后，否则会匹配这些路径
@router.get("/{code}")
async def get_fund_info(
    code: str,
    user: dict = Depends(get_current_user),
    service: FundService = Depends(get_fund_service),
):
    result = await service.get_fund_summary(code)
    return ok(result)


@router.get("/{code}/nav")
async def get_fund_nav(
    code: str,
    user: dict = Depends(get_current_user),
    service: FundService = Depends(get_fund_service),
):
    result = await service.get_fund_nav(code)
    return ok(result)


@router.get("/{code}/holdings")
async def get_fund_holdings(
    code: str,
    year: str = Query("2025"),
    user: dict = Depends(get_current_user),
    service: FundService = Depends(get_fund_service),
):
    result = await service.get_fund_holdings(code, year)
    return ok(result)


@router.get("/{code}/manager")
async def get_fund_manager(
    code: str,
    user: dict = Depends(get_current_user),
    service: FundService = Depends(get_fund_service),
):
    result = await service.get_fund_manager(code)
    return ok(result)


@router.get("/{code}/news-sentiment")
async def get_news_sentiment(
    code: str,
    user: dict = Depends(get_current_user),
    service: FundService = Depends(get_fund_service),
):
    """获取基金资讯多空判断（DeepSeek大模型驱动）"""
    result = await service.analyze_news_sentiment(code)
    return ok(result)


@router.get("/{code}/holdings-analysis")
async def get_holdings_analysis(
    code: str,
    user: dict = Depends(get_current_user),
    service: FundService = Depends(get_fund_service),
):
    """多智能体基金持仓分析（DeepSeek模拟多agent辩论）"""
    result = await service.analyze_holdings_multi_agent(code)
    return ok(result)


