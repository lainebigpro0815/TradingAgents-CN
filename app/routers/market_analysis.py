"""市场分析 API 路由 — AI 驱动的战略层 & 战术层分析"""
import logging
from fastapi import APIRouter, Depends
from app.routers.auth_db import get_current_user
from app.core.database import get_mongo_db as get_db
from app.core.response import ok, fail
from app.services.market_analysis_service import MarketAnalysisService
from app.services.rule_engine import RuleEngine

router = APIRouter(prefix="/api/market-analysis", tags=["市场分析"])
logger = logging.getLogger("webapi")


def get_rule_engine(db=Depends(get_db)) -> RuleEngine:
    return RuleEngine(db)


def get_analysis_service(db=Depends(get_db), rule_engine: RuleEngine = Depends(get_rule_engine)):
    from app.services.fund_service import FundService
    from tradingagents.dataflows.providers.china.fund_akshare import FundAKShareProvider
    from tradingagents.dataflows.providers.china.fund_tiantian import TianTianFundProvider
    from tradingagents.dataflows.providers.china.fund_cache import FundCacheManager

    cache = FundCacheManager(db)
    fund_service = FundService(
        akshare=FundAKShareProvider(cache),
        tiantian=TianTianFundProvider(cache)
    )
    return MarketAnalysisService(db, rule_engine, fund_service)


@router.get("/status")
async def get_status():
    """检查 DeepSeek 是否可用"""
    from app.utils.llm_utils import deepseek_enabled
    return ok({"deepseek_available": deepseek_enabled()})


@router.get("/strategy")
async def get_strategy(
    user: dict = Depends(get_current_user),
    service: MarketAnalysisService = Depends(get_analysis_service),
):
    """获取缓存的战略层分析"""
    cached = await service.get_cached_analysis(user["id"], "strategy")
    if cached:
        return ok(cached["data"])
    return ok(None)


@router.get("/tactics")
async def get_tactics(
    user: dict = Depends(get_current_user),
    service: MarketAnalysisService = Depends(get_analysis_service),
):
    """获取缓存的战术层分析"""
    cached = await service.get_cached_analysis(user["id"], "tactics")
    if cached:
        return ok(cached["data"])
    return ok(None)


@router.post("/analyze")
async def trigger_analysis(
    user: dict = Depends(get_current_user),
    service: MarketAnalysisService = Depends(get_analysis_service),
):
    """触发AI深度分析（战略+战术并行）"""
    try:
        result = await service.analyze_all(user["id"])
        return ok(result)
    except Exception as e:
        logger.error(f"AI分析失败: {e}")
        return fail(str(e))
