"""持仓管理API路由"""
from fastapi import APIRouter, Depends
from pydantic import BaseModel
import logging

from app.routers.auth_db import get_current_user
from app.core.database import get_mongo_db as get_db
from app.core.response import ok, fail
from app.services.fund_service import FundService
from app.services.portfolio_service import PortfolioService
from app.services.rule_engine import RuleEngine
from tradingagents.dataflows.providers.china.fund_akshare import FundAKShareProvider
from tradingagents.dataflows.providers.china.fund_tiantian import TianTianFundProvider
from tradingagents.dataflows.providers.china.fund_cache import FundCacheManager

router = APIRouter(prefix="/api/portfolio", tags=["我的持仓"])
logger = logging.getLogger("webapi")


def get_portfolio_service(db=Depends(get_db)) -> PortfolioService:
    cache = FundCacheManager(db)
    fund_service = FundService(
        akshare=FundAKShareProvider(cache),
        tiantian=TianTianFundProvider(cache)
    )
    rule_engine = RuleEngine(db)
    return PortfolioService(db, fund_service, rule_engine)


class AddPortfolioReq(BaseModel):
    fund_code: str
    fund_name: str
    amount: float
    cost_price: float | None = None
    shares: float | None = None
    notes: str = ""


class UpdatePortfolioReq(BaseModel):
    amount: float | None = None
    cost_price: float | None = None
    shares: float | None = None
    notes: str | None = None


@router.get("")
async def list_portfolio(
    user: dict = Depends(get_current_user),
    service: PortfolioService = Depends(get_portfolio_service),
):
    items = await service.list_items(user["id"])
    return ok(items)


@router.post("")
async def add_portfolio(
    req: AddPortfolioReq,
    user: dict = Depends(get_current_user),
    service: PortfolioService = Depends(get_portfolio_service),
):
    item = await service.add_item(user["id"], req.model_dump())
    return ok(item)


@router.put("/{item_id}")
async def update_portfolio(
    item_id: str,
    req: UpdatePortfolioReq,
    user: dict = Depends(get_current_user),
    service: PortfolioService = Depends(get_portfolio_service),
):
    success = await service.update_item(user["id"], item_id, req.model_dump(exclude_none=True))
    if not success:
        return fail("更新失败：持仓项不存在或无权限")
    return ok({"message": "更新成功"})


@router.delete("/{item_id}")
async def delete_portfolio(
    item_id: str,
    user: dict = Depends(get_current_user),
    service: PortfolioService = Depends(get_portfolio_service),
):
    success = await service.delete_item(user["id"], item_id)
    if not success:
        return fail("删除失败：持仓项不存在或无权限")
    return ok({"message": "删除成功"})


@router.get("/nav")
async def get_portfolio_nav(
    user: dict = Depends(get_current_user),
    service: PortfolioService = Depends(get_portfolio_service),
):
    """获取持仓基金最新净值、市值和盈亏"""
    result = await service.get_portfolio_nav(user["id"])
    return ok(result)


@router.get("/penetration")
async def get_penetration(
    user: dict = Depends(get_current_user),
    service: PortfolioService = Depends(get_portfolio_service),
):
    result = await service.get_penetration(user["id"])
    return ok(result)


@router.get("/advice")
async def get_advice(
    user: dict = Depends(get_current_user),
    service: PortfolioService = Depends(get_portfolio_service),
):
    result = await service.get_advice(user["id"])
    return ok(result)


@router.get("/multi-agent-analysis")
async def get_multi_agent_analysis(
    user: dict = Depends(get_current_user),
    service: PortfolioService = Depends(get_portfolio_service),
):
    """多智能体辩论分析整个投资组合"""
    result = await service.analyze_portfolio_multi_agent(user["id"])
    return ok(result)


@router.get("/news-analysis")
async def get_news_analysis(
    user: dict = Depends(get_current_user),
    service: PortfolioService = Depends(get_portfolio_service),
):
    """获取持仓相关资讯并进行多空分析"""
    result = await service.analyze_portfolio_news(user["id"])
    return ok(result)


class ActReq(BaseModel):
    fund_id: str
    action: str
    reason: str


@router.post("/evaluate-rules")
async def evaluate_rules(
    user: dict = Depends(get_current_user),
    service: PortfolioService = Depends(get_portfolio_service),
):
    """根据用户交易参数评估持仓，返回操作建议"""
    result = await service.evaluate_rules(user["id"])
    return ok(result)


@router.post("/act")
async def act_on_suggestion(
    req: ActReq,
    user: dict = Depends(get_current_user),
    service: PortfolioService = Depends(get_portfolio_service),
):
    """执行用户确认的操作"""
    result = await service.execute_action(user["id"], req.fund_id, req.action, req.reason)
    return ok(result)


@router.get("/multi-agent-news-analysis")
async def get_multi_agent_news_analysis(
    user: dict = Depends(get_current_user),
    service: PortfolioService = Depends(get_portfolio_service),
):
    """新闻驱动的多智能体辩论分析 — 获取最新资讯后让各角色结合新闻数据做判断"""
    result = await service.analyze_portfolio_multi_agent_with_news(user["id"])
    return ok(result)
