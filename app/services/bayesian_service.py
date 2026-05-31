"""
贝叶斯投资分析服务 — 桥接 API → BayesianEngine + MongoDB
"""

import logging
from datetime import datetime, timezone
from typing import Optional, List, Dict, Any

from app.core.database import get_mongo_db
from app.core.bayesian_config import bayesian_config
from app.services.bayesian_engine import (
    BayesianEngine,
    BOMComponent,
    BOMAnalysis,
    SupplyChainNode,
    SupplyChainGraph,
    EvidencePiece as EngineEvidence,
    InvestmentThesisSnapshot,
)
from app.models.bayesian import (
    BottleneckModel,
    InvestmentThesisModel,
    EvidencePieceModel,
    BayesianLogEntry,
    PortfolioAllocationModel,
    BayesianPortfolioSnapshot,
    EvidenceSubmissionResult,
    PriorCalculationResult,
    CreateThesisRequest,
    SubmitEvidenceRequest,
    CreateBottleneckRequest,
    CalculatePriorRequest,
    ThesisStatus,
)

logger = logging.getLogger("bayesian")


class BayesianAnalysisService:
    """贝叶斯投资分析服务（单例模式，遵循项目惯例）"""

    def __init__(self):
        self._db = None

    async def _get_db(self):
        if self._db is None:
            self._db = get_mongo_db()
        return self._db

    # ── 瓶颈 CRUD ────────────────────────────────────────────

    async def create_bottleneck(self, req: CreateBottleneckRequest) -> BottleneckModel:
        bottleneck = BottleneckModel(
            name=req.name,
            bottleneck_type=req.bottleneck_type,
            description=req.description,
            stock_symbols=req.stock_symbols,
            supply_chain_nodes=req.supply_chain_nodes,
            bom_components=req.bom_components,
            academic_papers=req.academic_papers,
        )
        # 自动计算先验
        from app.models.bayesian import BOMAnalysisModel, SupplyChainGraphModel
        prior_req = CalculatePriorRequest(
            bottleneck_id=bottleneck.bottleneck_id,
            bom_data=BOMAnalysisModel(
                product_name=req.name,
                components=req.bom_components,
                single_source_count=sum(1 for c in req.bom_components if c.is_single_source),
                avg_criticality=sum(c.criticality_score for c in req.bom_components) / max(len(req.bom_components), 1),
            ) if req.bom_components else None,
            supply_chain_data=SupplyChainGraphModel(
                nodes=req.supply_chain_nodes,
            ) if req.supply_chain_nodes else None,
            papers_data=req.academic_papers if req.academic_papers else None,
        )
        prior_result = await self.calculate_prior(prior_req)
        bottleneck.prior_probability = prior_result.combined_prior
        bottleneck.confidence_interval = prior_result.confidence_interval

        db = await self._get_db()
        await db.bayesian_bottlenecks.insert_one(bottleneck.model_dump(by_alias=True))
        logger.info(f"瓶颈已创建: {bottleneck.name} (prior={bottleneck.prior_probability:.3f})")
        return bottleneck

    async def get_bottleneck(self, bottleneck_id: str) -> Optional[BottleneckModel]:
        db = await self._get_db()
        doc = await db.bayesian_bottlenecks.find_one({"bottleneck_id": bottleneck_id})
        return BottleneckModel(**doc) if doc else None

    async def list_bottlenecks(
        self, bottleneck_type: Optional[str] = None, page: int = 1, page_size: int = 20
    ) -> List[BottleneckModel]:
        db = await self._get_db()
        query: Dict[str, Any] = {}
        if bottleneck_type:
            query["bottleneck_type"] = bottleneck_type
        cursor = db.bayesian_bottlenecks.find(query).skip((page - 1) * page_size).limit(page_size)
        return [BottleneckModel(**doc) async for doc in cursor]

    # ── 论文 CRUD ────────────────────────────────────────────

    async def create_thesis(self, user_id: str, req: CreateThesisRequest) -> InvestmentThesisModel:
        from bson import ObjectId

        bottleneck = await self.get_bottleneck(req.bottleneck_id)
        prior = req.prior_override if req.prior_override is not None else (
            bottleneck.prior_probability if bottleneck else bayesian_config.default_prior
        )
        ci = bottleneck.confidence_interval if bottleneck else None

        thesis = InvestmentThesisModel(
            user_id=ObjectId(user_id),
            stock_symbol=req.stock_symbol,
            stock_name=req.stock_name,
            bottleneck_id=req.bottleneck_id,
            bottleneck_name=bottleneck.name if bottleneck else "",
            prior_probability=prior,
            current_posterior=prior,
            confidence_interval=ci,
            position_size_pct=req.position_size_pct,
            tags=req.tags,
        )

        db = await self._get_db()
        await db.bayesian_theses.insert_one(thesis.model_dump(by_alias=True))
        logger.info(f"论文已创建: {thesis.thesis_id} ({req.stock_symbol})")
        return thesis

    async def get_thesis(self, thesis_id: str) -> Optional[InvestmentThesisModel]:
        db = await self._get_db()
        doc = await db.bayesian_theses.find_one({"thesis_id": thesis_id})
        return InvestmentThesisModel(**doc) if doc else None

    async def list_theses(
        self, user_id: str, status: Optional[str] = None,
        stock_symbol: Optional[str] = None, page: int = 1, page_size: int = 20
    ) -> List[InvestmentThesisModel]:
        from bson import ObjectId
        db = await self._get_db()
        query: Dict[str, Any] = {"user_id": ObjectId(user_id)}
        if status:
            query["status"] = status
        if stock_symbol:
            query["stock_symbol"] = stock_symbol
        cursor = db.bayesian_theses.find(query).skip((page - 1) * page_size).limit(page_size).sort("created_at", -1)
        return [InvestmentThesisModel(**doc) async for doc in cursor]

    async def close_thesis(self, thesis_id: str, status: ThesisStatus) -> bool:
        db = await self._get_db()
        result = await db.bayesian_theses.update_one(
            {"thesis_id": thesis_id},
            {"$set": {"status": status.value, "closed_at": datetime.now(timezone.utc),
                       "updated_at": datetime.now(timezone.utc)}},
        )
        return result.modified_count > 0

    # ── 证据提交 + 贝叶斯更新 ──────────────────────────────────

    async def submit_evidence(self, thesis_id: str, req: SubmitEvidenceRequest) -> EvidenceSubmissionResult:
        thesis = await self.get_thesis(thesis_id)
        if not thesis:
            raise ValueError(f"论文不存在: {thesis_id}")
        if thesis.status != ThesisStatus.ACTIVE:
            raise ValueError(f"论文已关闭: {thesis.status}")

        evidence = EvidencePieceModel(
            evidence_type=req.evidence_type, direction=req.direction,
            strength=req.strength, source_reliability=req.source_reliability,
            description=req.description, source_url=req.source_url,
            related_bottleneck_ids=[thesis.bottleneck_id],
        )

        engine_evidence = EngineEvidence(
            evidence_id=evidence.evidence_id,
            evidence_type=evidence.evidence_type.value,
            direction=evidence.direction.value,
            strength=evidence.strength,
            source_reliability=evidence.source_reliability,
            description=evidence.description,
            timestamp=evidence.timestamp,
        )

        snapshot = InvestmentThesisSnapshot(
            thesis_id=thesis.thesis_id, stock_symbol=thesis.stock_symbol,
            stock_name=thesis.stock_name, prior_probability=thesis.prior_probability,
            current_posterior=thesis.current_posterior,
            evidence_count=len(thesis.evidence_history) + 1,
            bullish_count=sum(1 for e in thesis.evidence_history if e.direction.value == "bullish"),
            bearish_count=sum(1 for e in thesis.evidence_history if e.direction.value == "bearish"),
        )

        results = BayesianEngine.sequential_update(snapshot, [engine_evidence])
        if not results:
            raise RuntimeError("贝叶斯更新失败")
        update_result = results[0]
        new_posterior = update_result.new_posterior

        log_entry = BayesianLogEntry(
            evidence_id=evidence.evidence_id, old_posterior=thesis.current_posterior,
            new_posterior=new_posterior, likelihood=update_result.likelihood,
            marginal_likelihood=update_result.marginal_likelihood,
            update_magnitude=update_result.update_magnitude,
            direction=update_result.direction,
        )

        decision = BayesianEngine.generate_decision(
            posterior=new_posterior,
            stop_loss_threshold=thesis.stop_loss_threshold,
            conviction_threshold=thesis.conviction_threshold,
        )

        db = await self._get_db()
        await db.bayesian_theses.update_one(
            {"thesis_id": thesis_id},
            {"$set": {"current_posterior": new_posterior,
                       "confidence_interval": list(decision["confidence_band"]),
                       "updated_at": datetime.now(timezone.utc)},
             "$push": {"evidence_history": evidence.model_dump(),
                        "bayesian_log": log_entry.model_dump()}},
        )

        logger.info(f"证据已提交: thesis={thesis_id}, posterior {thesis.current_posterior:.3f} → {new_posterior:.3f}")
        return EvidenceSubmissionResult(
            update=log_entry, new_posterior=new_posterior,
            recommendation=decision["action"], thesis_id=thesis_id,
        )

    # ── 先验计算 ────────────────────────────────────────────

    async def calculate_prior(self, req: CalculatePriorRequest) -> PriorCalculationResult:
        priors_with_weights = []
        parts = []
        bom_prior = sc_prior = papers_prior = None

        if req.use_bom and req.bom_data:
            bom = BOMAnalysis(
                product_name=req.bom_data.product_name,
                components=tuple(
                    BOMComponent(c.name, c.material or "", c.is_single_source,
                                 c.criticality_score, c.substitution_difficulty,
                                 c.lead_time_days, c.annual_cost)
                    for c in req.bom_data.components
                ),
                single_source_count=req.bom_data.single_source_count,
                avg_criticality=req.bom_data.avg_criticality,
            )
            bom_prior = BayesianEngine.calculate_prior_from_bom(bom)
            priors_with_weights.append((bom_prior, 0.8))
            parts.append("BOM")

        if req.use_supply_chain and req.supply_chain_data:
            nodes = {
                n.name: SupplyChainNode(n.name, n.tier, n.criticality_score,
                                        n.substitution_difficulty, n.geopolitical_risk, n.concentration_risk)
                for n in req.supply_chain_data.nodes
            }
            graph = SupplyChainGraph(nodes=nodes, overall_resilience_score=req.supply_chain_data.overall_resilience_score)
            sc_prior = BayesianEngine.calculate_prior_from_supply_chain(graph)
            priors_with_weights.append((sc_prior, 0.7))
            parts.append("供应链")

        if req.use_papers and req.papers_data:
            papers = [{"trl": p.trl, "credibility": p.credibility, "bottleneck_relevance": p.bottleneck_relevance}
                      for p in req.papers_data]
            papers_prior = BayesianEngine.calculate_prior_from_papers(papers)
            priors_with_weights.append((papers_prior, 0.6))
            parts.append("论文")

        if req.bottleneck_id:
            bottleneck = await self.get_bottleneck(req.bottleneck_id)
            if bottleneck:
                priors_with_weights.append((bottleneck.prior_probability, 0.5))

        combined = BayesianEngine.combine_priors(priors_with_weights) if priors_with_weights else bayesian_config.default_prior
        n = max(len(priors_with_weights), 3)
        alpha, beta_param = combined * n * 3 + 1, (1 - combined) * n * 3 + 1
        ci = BayesianEngine.calculate_confidence_interval(alpha, beta_param)

        return PriorCalculationResult(
            bottleneck_id=req.bottleneck_id, combined_prior=combined,
            bom_prior=bom_prior, supply_chain_prior=sc_prior, papers_prior=papers_prior,
            confidence_interval=ci,
            methodology=" + ".join(parts) if parts else "默认先验",
        )

    # ── 组合管理 ────────────────────────────────────────────

    async def get_portfolio_allocation(self, user_id: str) -> BayesianPortfolioSnapshot:
        from bson import ObjectId
        theses = await self.list_theses(user_id, status="active", page=1, page_size=100)
        if not theses:
            return BayesianPortfolioSnapshot(user_id=ObjectId(user_id), allocations=[])

        snapshots = [
            InvestmentThesisSnapshot(
                thesis_id=t.thesis_id, stock_symbol=t.stock_symbol, stock_name=t.stock_name,
                prior_probability=t.prior_probability, current_posterior=t.current_posterior,
                evidence_count=len(t.evidence_history),
                bullish_count=sum(1 for e in t.evidence_history if e.direction.value == "bullish"),
                bearish_count=sum(1 for e in t.evidence_history if e.direction.value == "bearish"),
            )
            for t in theses
        ]

        allocs_raw = BayesianEngine.compare_posteriors(snapshots)
        allocations = []
        for a in allocs_raw:
            thesis = next(t for t in theses if t.thesis_id == a.thesis_id)
            allocations.append(PortfolioAllocationModel(
                thesis_id=a.thesis_id, stock_symbol=a.stock_symbol, stock_name=thesis.stock_name,
                posterior_probability=a.posterior_probability, kelly_fraction=a.kelly_fraction,
                suggested_allocation_pct=a.suggested_allocation_pct,
                current_allocation_pct=thesis.position_size_pct * 100,
                rebalance_needed=abs(a.suggested_allocation_pct - thesis.position_size_pct * 100) > 5.0,
                ranking=a.ranking,
            ))

        return BayesianPortfolioSnapshot(
            user_id=ObjectId(user_id), allocations=allocations,
            total_capital=1000000.0,
            rebalance_recommendations=[
                f"{a.stock_symbol}: 建议{a.suggested_allocation_pct:.1f}% vs 当前{a.current_allocation_pct:.1f}%"
                for a in allocations if a.rebalance_needed
            ],
        )

    # ── 辅助 ────────────────────────────────────────────────

    @staticmethod
    def _bom_components_to_analysis(components):
        return BOMAnalysis(
            product_name="手动输入",
            components=tuple(
                BOMComponent(c.name, c.material or "", c.is_single_source,
                             c.criticality_score, c.substitution_difficulty,
                             c.lead_time_days, c.annual_cost)
                for c in components
            ),
            single_source_count=sum(1 for c in components if c.is_single_source),
            avg_criticality=sum(c.criticality_score for c in components) / max(len(components), 1),
        )

    @staticmethod
    def _nodes_to_graph(nodes):
        return SupplyChainGraph(
            nodes={
                n.name: SupplyChainNode(n.name, n.tier, n.criticality_score,
                                        n.substitution_difficulty, n.geopolitical_risk, n.concentration_risk)
                for n in nodes
            },
        )


# 单例
_bayesian_service: Optional[BayesianAnalysisService] = None


def get_bayesian_service() -> BayesianAnalysisService:
    global _bayesian_service
    if _bayesian_service is None:
        _bayesian_service = BayesianAnalysisService()
    return _bayesian_service
