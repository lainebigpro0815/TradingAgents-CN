"""
贝叶斯投资分析 API 路由

端点覆盖 Serenity 方法论4步:
1. POST /prior/calculate — 先验概率计算
2. POST /thesis — 基于不完全信息创建投资论文（下注）
3. POST /thesis/{id}/evidence — 提交证据触发贝叶斯更新
4. GET /portfolio/allocation — 动态组合轮动
"""

from fastapi import APIRouter, HTTPException, Depends, Query
from typing import Optional, Dict, Any
import logging

from app.routers.auth_db import get_current_user
from app.services.bayesian_service import get_bayesian_service
from app.services.sector_analyzer import SectorAnalyzer
from app.services.auto_evidence import AutoEvidenceCollector
from app.services.bayesian_engine import BayesianEngine, EvidencePiece, InvestmentThesisSnapshot
from app.services.fund_mapper import recommend_funds
from datetime import datetime, timezone
from app.models.bayesian import (
    CreateThesisRequest, SubmitEvidenceRequest, CreateBottleneckRequest,
    CalculatePriorRequest, ThesisStatus,
)

router = APIRouter()
logger = logging.getLogger("webapi")


def _ok(data: Any, message: str = "success") -> Dict[str, Any]:
    return {"success": True, "data": data, "message": message}


# ═══════════════════════════════════════════════════════════════
# 瓶颈管理
# ═══════════════════════════════════════════════════════════════

@router.post("/bottleneck")
async def create_bottleneck(req: CreateBottleneckRequest, user: dict = Depends(get_current_user)):
    try:
        svc = get_bayesian_service()
        result = await svc.create_bottleneck(req)
        return _ok(result.model_dump(by_alias=True), "瓶颈已创建")
    except Exception as e:
        logger.error(f"创建瓶颈失败: {e}", exc_info=True)
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/bottlenecks")
async def list_bottlenecks(
    type: Optional[str] = Query(None, alias="type"),
    page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100),
    user: dict = Depends(get_current_user),
):
    try:
        svc = get_bayesian_service()
        items = await svc.list_bottlenecks(bottleneck_type=type, page=page, page_size=page_size)
        return _ok([r.model_dump(by_alias=True) for r in items])
    except Exception as e:
        logger.error(f"列出瓶颈失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/bottleneck/{bottleneck_id}")
async def get_bottleneck(bottleneck_id: str, user: dict = Depends(get_current_user)):
    try:
        svc = get_bayesian_service()
        result = await svc.get_bottleneck(bottleneck_id)
        if not result:
            raise HTTPException(status_code=404, detail="瓶颈不存在")
        return _ok(result.model_dump(by_alias=True))
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取瓶颈失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


# ═══════════════════════════════════════════════════════════════
# 投资论文 (Serenity 第2步: 不完全信息下注)
# ═══════════════════════════════════════════════════════════════════

@router.post("/thesis")
async def create_thesis(req: CreateThesisRequest, user: dict = Depends(get_current_user)):
    """基于瓶颈先验创建投资论文 — 用真金白银定价认知差"""
    try:
        svc = get_bayesian_service()
        result = await svc.create_thesis(user["id"], req)
        return _ok(result.model_dump(by_alias=True), "投资论文已创建")
    except Exception as e:
        logger.error(f"创建论文失败: {e}", exc_info=True)
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/thesis/{thesis_id}")
async def get_thesis(thesis_id: str, user: dict = Depends(get_current_user)):
    try:
        svc = get_bayesian_service()
        result = await svc.get_thesis(thesis_id)
        if not result:
            raise HTTPException(status_code=404, detail="论文不存在")
        return _ok(result.model_dump(by_alias=True))
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取论文失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/theses")
async def list_theses(
    status: Optional[str] = Query(None),
    stock_symbol: Optional[str] = Query(None),
    page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100),
    user: dict = Depends(get_current_user),
):
    try:
        svc = get_bayesian_service()
        items = await svc.list_theses(user["id"], status=status, stock_symbol=stock_symbol,
                                       page=page, page_size=page_size)
        return _ok([r.model_dump(by_alias=True) for r in items])
    except Exception as e:
        logger.error(f"列出论文失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/thesis/{thesis_id}")
async def close_thesis(
    thesis_id: str,
    status: str = Query("closed_loss"),
    user: dict = Depends(get_current_user),
):
    try:
        if status not in ("closed_won", "closed_loss"):
            raise HTTPException(status_code=400, detail="状态必须为 closed_won 或 closed_loss")
        svc = get_bayesian_service()
        ok = await svc.close_thesis(thesis_id, ThesisStatus(status))
        if not ok:
            raise HTTPException(status_code=404, detail="论文不存在")
        return _ok(None, "论文已关闭")
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"关闭论文失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


# ═══════════════════════════════════════════════════════════════
# 证据提交 (Serenity 第3步: 信念更新)
# ═══════════════════════════════════════════════════════════════════

@router.post("/thesis/{thesis_id}/evidence")
async def submit_evidence(thesis_id: str, req: SubmitEvidenceRequest, user: dict = Depends(get_current_user)):
    """提交证据 → 贝叶斯更新 → P(H|E) → 加仓/持有/减仓/止损"""
    try:
        svc = get_bayesian_service()
        result = await svc.submit_evidence(thesis_id, req)
        return _ok(result.model_dump(), f"后验已更新，建议: {result.recommendation}")
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"提交证据失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/thesis/{thesis_id}/history")
async def get_thesis_history(thesis_id: str, user: dict = Depends(get_current_user)):
    """获取贝叶斯更新完整审计追踪"""
    try:
        svc = get_bayesian_service()
        thesis = await svc.get_thesis(thesis_id)
        if not thesis:
            raise HTTPException(status_code=404, detail="论文不存在")
        return _ok({
            "thesis_id": thesis_id,
            "prior_probability": thesis.prior_probability,
            "current_posterior": thesis.current_posterior,
            "evidence_count": len(thesis.evidence_history),
            "updates": [e.model_dump() for e in thesis.bayesian_log],
            "evidence": [e.model_dump() for e in thesis.evidence_history],
        })
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取历史失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


# ═══════════════════════════════════════════════════════════════
# 先验计算 (Serenity 第1步: 构建先验)
# ═══════════════════════════════════════════════════════════════════

@router.post("/prior/calculate")
async def calculate_prior(req: CalculatePriorRequest, user: dict = Depends(get_current_user)):
    """从 BOM / 供应链 / 论文 计算先验概率 P(H)"""
    try:
        svc = get_bayesian_service()
        result = await svc.calculate_prior(req)
        return _ok(result.model_dump())
    except Exception as e:
        logger.error(f"先验计算失败: {e}", exc_info=True)
        raise HTTPException(status_code=400, detail=str(e))


# ═══════════════════════════════════════════════════════════════
# 组合管理 (Serenity 第4步: 动态轮动)
# ═══════════════════════════════════════════════════════════════════

@router.get("/portfolio/allocation")
async def get_portfolio_allocation(user: dict = Depends(get_current_user)):
    """获取基于后验概率排名的动态组合配置"""
    try:
        svc = get_bayesian_service()
        result = await svc.get_portfolio_allocation(user["id"])
        return _ok(result.model_dump(by_alias=True))
    except Exception as e:
        logger.error(f"获取组合配置失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/portfolio/rebalance")
async def rebalance_portfolio(user: dict = Depends(get_current_user)):
    """触发再平衡 — 资金流向最高后验概率机会"""
    try:
        svc = get_bayesian_service()
        snapshot = await svc.get_portfolio_allocation(user["id"])
        needs = any(a.rebalance_needed for a in snapshot.allocations)
        return _ok({
            "needs_rebalance": needs,
            "allocations": [a.model_dump() for a in snapshot.allocations],
            "recommendations": snapshot.rebalance_recommendations,
        })
    except Exception as e:
        logger.error(f"再平衡分析失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/thesis/{thesis_id}/comparison")
async def compare_thesis(thesis_id: str, user: dict = Depends(get_current_user)):
    """与其他活跃论文比较相对排名"""
    try:
        svc = get_bayesian_service()
        thesis = await svc.get_thesis(thesis_id)
        if not thesis:
            raise HTTPException(status_code=404, detail="论文不存在")

        all_theses = await svc.list_theses(user["id"], status="active", page=1, page_size=100)
        snapshot = await svc.get_portfolio_allocation(user["id"])

        current_rank = None
        for a in snapshot.allocations:
            if a.thesis_id == thesis_id:
                current_rank = a.ranking
                break

        return _ok({
            "thesis": thesis.model_dump(by_alias=True),
            "ranking": current_rank,
            "total_active": len(all_theses),
            "top_allocation": snapshot.allocations[0].model_dump() if snapshot.allocations else None,
        })
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"比较论文失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


# ═══════════════════════════════════════════════════════════════
# 结构层 — 交易规则第四层
# ═══════════════════════════════════════════════════════════════

@router.get("/structure-layer")
async def get_structure_layer(
    sector: str = "半导体",
    user: dict = Depends(get_current_user),
):
    """
    结构层分析 — 识别产业链瓶颈，贝叶斯更新后验概率。

    返回：瓶颈列表 + 后验概率 + 决策建议 + 基金推荐
    """
    try:
        # 1. AI分析瓶颈
        si = await SectorAnalyzer.analyze_sector(sector)
        if not si.get("success"):
            raise HTTPException(status_code=500, detail=si.get("error", "分析失败"))

        bottlenecks = []
        for bn in si.get("bottlenecks", []):
            # 2. 收集证据
            ev_result = await AutoEvidenceCollector.collect_evidence(
                sector, bn["name"], bn.get("description", ""),
            )
            evidence_list = ev_result.get("evidence", [])

            # 3. 贝叶斯更新
            posterior = bn["prior_probability"]
            updates_data = []
            if evidence_list:
                thesis = InvestmentThesisSnapshot(
                    bn["name"], sector, bn["name"],
                    bn["prior_probability"], bn["prior_probability"],
                )
                engine_ev = [
                    EvidencePiece(
                        f"e{j}", e.get("type", "news"), e.get("direction", "bullish"),
                        e.get("strength", 0.7), e.get("source_reliability", 0.8),
                        e.get("description", ""), timestamp=datetime.now(timezone.utc),
                    )
                    for j, e in enumerate(evidence_list)
                ]
                updates = BayesianEngine.sequential_update(thesis, engine_ev)
                posterior = updates[-1].new_posterior if updates else bn["prior_probability"]
                updates_data = [{
                    "from": u.old_posterior, "to": u.new_posterior,
                    "direction": u.direction, "magnitude": u.update_magnitude,
                } for u in updates]

            # 4. 决策
            trend = "neutral"
            if updates_data:
                deltas = [u["to"] - u["from"] for u in updates_data]
                avg_delta = sum(deltas) / len(deltas)
                trend = "strengthened" if avg_delta > 0.01 else ("weakened" if avg_delta < -0.01 else "neutral")

            decision = BayesianEngine.generate_decision_v2(
                posterior=posterior, prior=bn["prior_probability"],
                evidence_count=len(evidence_list), trend_direction=trend,
            )
            kelly = BayesianEngine.kelly_criterion(posterior, 0.5)

            # 5. 基金推荐
            funds = recommend_funds(sector, bn["name"], max_results=3)

            bottlenecks.append({
                "name": bn["name"],
                "type": bn.get("type", ""),
                "description": bn.get("description", ""),
                "related_companies": bn.get("related_companies", []),
                "trigger_events": bn.get("trigger_events", []),
                "prior_probability": bn["prior_probability"],
                "posterior": posterior,
                "evidence": evidence_list,
                "updates": updates_data,
                "decision": {
                    "action": decision["action"],
                    "hold_days": decision["hold_days"],
                    "rationale": decision["rationale"],
                    "next_action": decision["next_action"],
                    "kelly_fraction": kelly,
                    "confidence_width": decision["confidence_width"],
                },
                "funds": funds,
            })

        bottlenecks.sort(key=lambda b: b["posterior"], reverse=True)

        return _ok({
            "sector": sector,
            "supply_chain": si.get("supply_chain", ""),
            "overall_assessment": si.get("overall_assessment", ""),
            "combined_prior": BayesianEngine.combine_priors(
                [(b["prior_probability"], 0.5) for b in bottlenecks]
            ),
            "bottlenecks": bottlenecks,
            "analyzed_at": datetime.now(timezone.utc).isoformat(),
        })

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"结构层分析失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))
