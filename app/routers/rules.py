"""交易规则API路由"""
from fastapi import APIRouter, Depends
from pydantic import BaseModel
from typing import Optional, List
import logging

from app.routers.auth_db import get_current_user
from app.core.database import get_mongo_db as get_db
from app.core.response import ok, fail
from app.services.rule_engine import RuleEngine
from app.services.fund_service import FundService
from app.services.portfolio_service import PortfolioService
from tradingagents.dataflows.providers.china.fund_akshare import FundAKShareProvider
from tradingagents.dataflows.providers.china.fund_tiantian import TianTianFundProvider
from tradingagents.dataflows.providers.china.fund_cache import FundCacheManager

router = APIRouter(prefix="/api/rules", tags=["交易规则"])
logger = logging.getLogger("webapi")


def get_rule_engine(db=Depends(get_db)) -> RuleEngine:
    return RuleEngine(db)


class CreateRuleReq(BaseModel):
    name: str
    rule_type: str = "risk"
    description: str = ""
    conditions: List[dict] = []
    action: str = "减仓"
    priority: int = 0


class UpdateRuleReq(BaseModel):
    name: Optional[str] = None
    rule_type: Optional[str] = None
    description: Optional[str] = None
    conditions: Optional[List[dict]] = None
    action: Optional[str] = None
    priority: Optional[int] = None


@router.get("")
async def list_rules(
    user: dict = Depends(get_current_user),
    engine: RuleEngine = Depends(get_rule_engine),
):
    rules = await engine.list_rules(user["id"])
    return ok(rules)


@router.post("")
async def create_rule(
    req: CreateRuleReq,
    user: dict = Depends(get_current_user),
    engine: RuleEngine = Depends(get_rule_engine),
):
    rule = await engine.create_rule(user["id"], req.model_dump())
    return ok(rule)


@router.put("/{rule_id}")
async def update_rule(
    rule_id: str,
    req: UpdateRuleReq,
    user: dict = Depends(get_current_user),
    engine: RuleEngine = Depends(get_rule_engine),
):
    success = await engine.update_rule(user["id"], rule_id, req.model_dump(exclude_none=True))
    if not success:
        return fail("更新失败：规则不存在或无权限")
    return ok({"message": "更新成功"})


@router.delete("/{rule_id}")
async def delete_rule(
    rule_id: str,
    user: dict = Depends(get_current_user),
    engine: RuleEngine = Depends(get_rule_engine),
):
    success = await engine.delete_rule(user["id"], rule_id)
    if not success:
        return fail("删除失败：规则不存在或无权限")
    return ok({"message": "删除成功"})


@router.put("/{rule_id}/toggle")
async def toggle_rule(
    rule_id: str,
    user: dict = Depends(get_current_user),
    engine: RuleEngine = Depends(get_rule_engine),
):
    new_state = await engine.toggle_rule(user["id"], rule_id)
    if new_state is None:
        return fail("规则不存在或无权限")
    return ok({"enabled": new_state})


@router.post("/check")
async def check_rules(
    user: dict = Depends(get_current_user),
    engine: RuleEngine = Depends(get_rule_engine),
    db=Depends(get_db),
):
    cache = FundCacheManager(db)
    fund_service = FundService(
        akshare=FundAKShareProvider(cache),
        tiantian=TianTianFundProvider(cache)
    )
    portfolio_service = PortfolioService(db, fund_service, engine)
    items = await portfolio_service.list_items(user["id"])
    penetration = await portfolio_service.get_penetration(user["id"])
    results = await engine.check_all(user["id"], items, penetration)
    triggered = [r for r in results if r.get("triggered")]
    violations = [
        {
            "rule_name": r["rule_name"],
            "reason": r.get("detail", ""),
            "severity": "high" if r.get("action") == "清仓" else "medium",
        }
        for r in triggered
    ]
    return ok({
        "passed": len(triggered) == 0,
        "violations": violations,
        "summary": f"检查 {len(results)} 条规则，{len(triggered)} 条触发" if triggered else "所有规则通过",
    })


@router.get("/templates")
async def get_templates(
    user: dict = Depends(get_current_user),
    engine: RuleEngine = Depends(get_rule_engine),
):
    templates = await engine.get_templates()
    return ok(templates)


class UpdateParamsReq(BaseModel):
    params: dict


@router.get("/params")
async def get_params(
    user: dict = Depends(get_current_user),
    engine: RuleEngine = Depends(get_rule_engine),
):
    result = await engine.get_params(user["id"])
    return ok(result)


@router.put("/params")
async def update_params(
    req: UpdateParamsReq,
    user: dict = Depends(get_current_user),
    engine: RuleEngine = Depends(get_rule_engine),
):
    result = await engine.save_params(user["id"], req.params)
    return ok(result)
