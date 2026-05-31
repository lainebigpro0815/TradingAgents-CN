"""
贝叶斯投资分析引擎 — 纯Python数学模块

实现 Serenity 投资方法论的贝叶斯框架：
1. 先验概率构建（BOM / 供应链 / 学术论文）
2. 贝叶斯更新（证据驱动的信念更新）
3. 数值稳定层（log-odds 内部表示）
4. 组合管理层（凯利准则 + 后验比较）

本模块不依赖LLM、数据库或任何I/O — 纯粹的确定性数学函数。
"""

import math
from dataclasses import dataclass, field
from typing import Optional, Tuple, List, Dict
from datetime import datetime, timezone


# ═══════════════════════════════════════════════════════════════
# 不可变数据结构
# ═══════════════════════════════════════════════════════════════

@dataclass(frozen=True)
class BOMComponent:
    """BOM 组件"""
    name: str
    material: str
    is_single_source: bool
    criticality_score: float           # 0-1, 越高越关键
    substitution_difficulty: float     # 0-1, 越高越难替代
    lead_time_days: int
    annual_cost: float


@dataclass(frozen=True)
class SupplyChainNode:
    """供应链节点"""
    name: str
    tier: int                          # 1=直接供应商, 2=二级, 3=三级
    criticality_score: float           # 0-1
    substitution_difficulty: float     # 0-1
    geopolitical_risk: float           # 0-1
    concentration_risk: float          # 0-1, 供应商集中度


@dataclass(frozen=True)
class SupplyChainGraph:
    """供应链图"""
    nodes: Dict[str, SupplyChainNode] = field(default_factory=dict)
    overall_resilience_score: float = 0.5


@dataclass(frozen=True)
class BOMAnalysis:
    """BOM 分析结果"""
    product_name: str
    components: Tuple[BOMComponent, ...]
    single_source_count: int = 0
    avg_criticality: float = 0.0


@dataclass(frozen=True)
class EvidencePiece:
    """证据片段（不可变）"""
    evidence_id: str
    evidence_type: str                 # patent / long_term_contract / yield_rate / management_quality / ...
    direction: str                     # "bullish" or "bearish"
    strength: float                    # 0-1, 证据本身的强度
    source_reliability: float          # 0-1, 来源可靠性
    description: str = ""
    timestamp: Optional[datetime] = None


@dataclass(frozen=True)
class BayesianUpdateResult:
    """贝叶斯更新结果（不可变）"""
    old_posterior: float
    new_posterior: float
    likelihood: float                  # P(E|H)
    marginal_likelihood: float         # P(E)
    update_magnitude: float            # abs(new - old)
    direction: str                     # "strengthened" / "weakened"
    log_odds_change: float
    evidence_id: str = ""


@dataclass(frozen=True)
class InvestmentThesisSnapshot:
    """投资论文快照（用于引擎计算，不可变）"""
    thesis_id: str
    stock_symbol: str
    stock_name: str
    prior_probability: float           # 初始先验
    current_posterior: float           # 当前后验
    evidence_count: int = 0
    bullish_count: int = 0
    bearish_count: int = 0


@dataclass(frozen=True)
class PortfolioAllocation:
    """组合配置建议（不可变）"""
    thesis_id: str
    stock_symbol: str
    posterior_probability: float
    kelly_fraction: float
    suggested_allocation_pct: float
    ranking: int


# ═══════════════════════════════════════════════════════════════
# 贝叶斯引擎
# ═══════════════════════════════════════════════════════════════

class BayesianEngine:
    """
    贝叶斯投资分析引擎。

    所有方法均为纯函数 — 输入 -> 输出，无副作用，无状态。
    内部使用 log-odds 表示以确保链式更新的数值稳定性。
    """

    # ── 数值稳定层 ──────────────────────────────────────────

    @staticmethod
    def probability_to_log_odds(p: float) -> float:
        """
        概率 -> log-odds 转换: log_odds = ln(p / (1-p))
        使用 Clamping 防止 log(0) 或除零。
        """
        p = BayesianEngine._clamp_probability(p)
        return math.log(p / (1.0 - p))

    @staticmethod
    def log_odds_to_probability(log_odds: float) -> float:
        """
        log-odds -> 概率转换: p = 1 / (1 + exp(-log_odds))
        """
        if log_odds > 100:
            return 1.0 - 1e-10
        if log_odds < -100:
            return 1e-10
        return 1.0 / (1.0 + math.exp(-log_odds))

    @staticmethod
    def _clamp_probability(p: float) -> float:
        """将概率夹在 [epsilon, 1-epsilon] 范围内，防止吸收态。"""
        epsilon = 1e-10
        return max(epsilon, min(1.0 - epsilon, p))

    # ── 先验构建层 ──────────────────────────────────────────

    @staticmethod
    def calculate_prior_from_bom(bom: BOMAnalysis) -> float:
        """
        从 BOM 表计算先验概率。

        算法: prior = 1 - Π(1 - criticality_i * single_source_factor_i)
        每个关键单一来源组件都是潜在的瓶颈点。
        """
        if not bom.components:
            return 0.1

        safety_product = 1.0
        for comp in bom.components:
            single_source_factor = 1.0 if comp.is_single_source else 0.3
            bottleneck_risk = comp.criticality_score * single_source_factor
            bottleneck_risk *= (0.5 + 0.5 * comp.substitution_difficulty)
            safety_product *= (1.0 - bottleneck_risk)

        raw_prior = 1.0 - safety_product
        base_rate = 0.15
        evidence_strength = min(bom.single_source_count / max(len(bom.components), 1), 1.0)
        blended = base_rate * (1.0 - evidence_strength) + raw_prior * evidence_strength
        return BayesianEngine._clamp_probability(blended)

    @staticmethod
    def calculate_prior_from_supply_chain(graph: SupplyChainGraph) -> float:
        """
        从供应链图计算先验概率。

        加权平均各节点的瓶颈风险，tier 1 节点权重最高。
        """
        if not graph.nodes:
            return 0.1

        total_weight = 0.0
        weighted_risk = 0.0

        for node in graph.nodes.values():
            tier_weight = {1: 1.0, 2: 0.7, 3: 0.4}.get(node.tier, 0.3)
            node_risk = (
                node.criticality_score
                * (1.0 - (1.0 - node.substitution_difficulty) * 0.7)
                * max(node.geopolitical_risk, 0.1)
                * max(node.concentration_risk, 0.1)
            )
            weighted_risk += node_risk * tier_weight
            total_weight += tier_weight

        if total_weight == 0:
            return 0.1

        raw_prior = weighted_risk / total_weight
        adjusted = raw_prior * (1.0 - graph.overall_resilience_score * 0.5)
        return BayesianEngine._clamp_probability(adjusted)

    @staticmethod
    def calculate_prior_from_papers(
        papers: List[Dict],
    ) -> float:
        """
        从学术论文/研究报告计算先验概率。

        papers: [{"trl": 1-9, "credibility": 0-1, "bottleneck_relevance": 0-1}, ...]
        TRL 1-3 → 0.05-0.15, TRL 4-6 → 0.15-0.40, TRL 7-9 → 0.40-0.80
        """
        if not papers:
            return 0.1

        scores = []
        weights = []
        for p in papers:
            trl = p.get("trl", 5)
            credibility = p.get("credibility", 0.5)
            relevance = p.get("bottleneck_relevance", 0.5)

            if trl <= 3:
                base = 0.05 + (trl - 1) * 0.05
            elif trl <= 6:
                base = 0.15 + (trl - 4) * 0.083
            else:
                base = 0.40 + (trl - 7) * 0.20

            weight = credibility * relevance
            scores.append(base * weight)
            weights.append(weight)

        total_weight = sum(weights)
        if total_weight == 0:
            return 0.1

        weighted_score = sum(scores) / total_weight
        return BayesianEngine._clamp_probability(weighted_score)

    @staticmethod
    def combine_priors(priors_with_weights: List[Tuple[float, float]]) -> float:
        """
        加权组合多个来源的先验概率。

        在 log-odds 空间进行加权平均，比直接加权概率更稳健。
        priors_with_weights: [(prior, credibility_weight), ...]
        """
        if not priors_with_weights:
            return 0.1

        total_log_odds = 0.0
        total_weight = 0.0

        for prior, weight in priors_with_weights:
            if weight <= 0:
                continue
            lo = BayesianEngine.probability_to_log_odds(prior)
            total_log_odds += lo * weight
            total_weight += weight

        if total_weight == 0:
            return 0.1

        avg_log_odds = total_log_odds / total_weight
        return BayesianEngine.log_odds_to_probability(avg_log_odds)

    # ── 贝叶斯更新层 ────────────────────────────────────────

    @staticmethod
    def calculate_likelihood(evidence: EvidencePiece, days_since: float = 0) -> float:
        """
        计算似然度 P(E|H)。

        bullish: P(E|H) = strength * reliability
        bearish: P(E|H) = (1 - strength) * reliability
        时间衰减: exp(-0.01 * days_since)
        """
        if evidence.source_reliability <= 0:
            return 0.5

        if evidence.direction == "bullish":
            raw_likelihood = evidence.strength * evidence.source_reliability
        else:
            raw_likelihood = (1.0 - evidence.strength) * evidence.source_reliability

        if days_since > 0:
            decay = math.exp(-0.01 * days_since)
            raw_likelihood *= decay

        return BayesianEngine._clamp_probability(raw_likelihood)

    @staticmethod
    def calculate_marginal_likelihood(
        likelihood_given_h: float,
        prior: float,
        false_positive_rate: float = 0.3,
    ) -> float:
        """
        计算边际似然度 P(E)。

        P(E) = P(E|H) * P(H) + P(E|¬H) * P(¬H)
        P(E|¬H) 用假阳性率估算（默认0.3）。
        """
        likelihood_given_not_h = false_positive_rate
        marginal = (
            likelihood_given_h * prior
            + likelihood_given_not_h * (1.0 - prior)
        )
        return max(marginal, 1e-10)

    @staticmethod
    def bayes_update(
        prior: float,
        likelihood: float,
        marginal: Optional[float] = None,
    ) -> BayesianUpdateResult:
        """
        核心贝叶斯定理: P(H|E) = P(E|H) * P(H) / P(E)

        在 log-odds 空间执行以确保数值稳定性。
        返回完整的更新结果（变化幅度和方向）。
        """
        prior = BayesianEngine._clamp_probability(prior)
        likelihood = BayesianEngine._clamp_probability(likelihood)

        if marginal is None:
            marginal = BayesianEngine.calculate_marginal_likelihood(likelihood, prior)

        log_odds_prior = BayesianEngine.probability_to_log_odds(prior)
        likelihood_ratio = likelihood / max(1.0 - likelihood, 1e-10)
        log_odds_change = math.log(max(likelihood_ratio, 1e-10))
        log_odds_posterior = log_odds_prior + log_odds_change

        new_posterior = BayesianEngine.log_odds_to_probability(log_odds_posterior)
        new_posterior = BayesianEngine._clamp_probability(new_posterior)

        return BayesianUpdateResult(
            old_posterior=prior,
            new_posterior=new_posterior,
            likelihood=likelihood,
            marginal_likelihood=marginal,
            update_magnitude=abs(new_posterior - prior),
            direction="strengthened" if new_posterior > prior else "weakened",
            log_odds_change=log_odds_change,
        )

    @staticmethod
    def sequential_update(
        thesis: InvestmentThesisSnapshot,
        new_evidence: List[EvidencePiece],
    ) -> List[BayesianUpdateResult]:
        """
        序贯贝叶斯更新 — 按时间顺序逐条处理新证据。

        每条证据更新后，后验概率成为下一条的先验。
        对应 Serenity 方法论的第3步：在持有中持续收集证据并更新信念。
        返回完整的审计追踪。
        """
        current_posterior = thesis.current_posterior
        results = []

        sorted_evidence = sorted(
            new_evidence,
            key=lambda e: e.timestamp or datetime.min.replace(tzinfo=timezone.utc)
        )

        for evidence in sorted_evidence:
            days_since = 0.0
            if evidence.timestamp:
                delta = datetime.now(timezone.utc) - evidence.timestamp
                days_since = max(0.0, delta.total_seconds() / 86400.0)

            likelihood = BayesianEngine.calculate_likelihood(evidence, days_since)
            marginal = BayesianEngine.calculate_marginal_likelihood(
                likelihood, current_posterior
            )

            result = BayesianEngine.bayes_update(
                prior=current_posterior,
                likelihood=likelihood,
                marginal=marginal,
            )

            result_with_id = BayesianUpdateResult(
                old_posterior=result.old_posterior,
                new_posterior=result.new_posterior,
                likelihood=result.likelihood,
                marginal_likelihood=result.marginal_likelihood,
                update_magnitude=result.update_magnitude,
                direction=result.direction,
                log_odds_change=result.log_odds_change,
                evidence_id=evidence.evidence_id,
            )
            results.append(result_with_id)
            current_posterior = result.new_posterior

        return results

    # ── 置信区间层 ────────────────────────────────────────────

    @staticmethod
    def calculate_confidence_interval(
        alpha: float,
        beta_param: float,
        confidence_level: float = 0.95,
    ) -> Tuple[float, float]:
        """
        Beta 分布置信区间（正态近似）。

        Beta(α, β) 是二项似然的自然共轭先验。
        返回 (lower_bound, upper_bound)。
        """
        total = alpha + beta_param
        if total == 0:
            return (0.0, 1.0)

        mean = alpha / total
        variance = (alpha * beta_param) / (total * total * (total + 1))
        std = math.sqrt(max(variance, 1e-12))

        z_scores = {0.90: 1.645, 0.95: 1.96, 0.99: 2.576}
        z = z_scores.get(confidence_level, 1.96)

        lower = mean - z * std
        upper = mean + z * std

        return (
            BayesianEngine._clamp_probability(lower),
            BayesianEngine._clamp_probability(upper),
        )

    @staticmethod
    def estimate_beta_params(
        thesis: InvestmentThesisSnapshot,
        effective_sample_size: int = 10,
    ) -> Tuple[float, float]:
        """
        从投资论文估算 Beta 分布参数。
        α = posterior * n + 1, β = (1-posterior) * n + 1
        """
        p = thesis.current_posterior
        n = max(effective_sample_size, thesis.evidence_count)
        alpha = p * n + 1.0
        beta_param = (1.0 - p) * n + 1.0
        return (alpha, beta_param)

    # ── 组合管理层 ────────────────────────────────────────────

    @staticmethod
    def kelly_criterion(
        posterior: float,
        market_implied_prob: float,
        max_kelly: float = 0.25,
    ) -> float:
        """
        凯利准则仓位计算: f* = (b * p - q) / b

        b = (1 / market_implied_prob) - 1  (赔率)
        p = posterior (我们对赢的确信度)
        q = 1 - p

        使用半凯利 (half-Kelly) 降低波动，上限 max_kelly。
        """
        posterior = BayesianEngine._clamp_probability(posterior)
        market_implied_prob = BayesianEngine._clamp_probability(market_implied_prob)

        if market_implied_prob <= 0 or market_implied_prob >= 1:
            return 0.0

        b = (1.0 / market_implied_prob) - 1.0
        if b <= 0:
            return 0.0

        q = 1.0 - posterior
        kelly = (b * posterior - q) / b

        if kelly <= 0:
            return 0.0

        half_kelly = kelly * 0.5
        return min(half_kelly, max_kelly)

    @staticmethod
    def compare_posteriors(
        theses: List[InvestmentThesisSnapshot],
        market_implied_probs: Optional[Dict[str, float]] = None,
    ) -> List[PortfolioAllocation]:
        """
        比较多个投资论文的后验概率并生成配置建议。

        对应 Serenity 方法论的第4步：动态组合轮动。
        资金流向后验概率最高的机会。
        """
        if market_implied_probs is None:
            market_implied_probs = {}

        sorted_theses = sorted(
            theses, key=lambda t: t.current_posterior, reverse=True
        )

        allocations = []
        for rank, thesis in enumerate(sorted_theses, start=1):
            mip = market_implied_probs.get(thesis.thesis_id, 0.5)
            kelly = BayesianEngine.kelly_criterion(
                posterior=thesis.current_posterior,
                market_implied_prob=mip,
            )

            allocations.append(PortfolioAllocation(
                thesis_id=thesis.thesis_id,
                stock_symbol=thesis.stock_symbol,
                posterior_probability=thesis.current_posterior,
                kelly_fraction=kelly,
                suggested_allocation_pct=kelly * 100.0,
                ranking=rank,
            ))

        return allocations

    @staticmethod
    def expected_value(
        posterior: float,
        upside_pct: float,
        downside_pct: float,
    ) -> float:
        """期望值计算: EV = p * upside - (1-p) * |downside|"""
        posterior = BayesianEngine._clamp_probability(posterior)
        return posterior * upside_pct - (1.0 - posterior) * abs(downside_pct)

    @staticmethod
    def bayes_factor(likelihood_h1: float, likelihood_h0: float) -> float:
        """
        贝叶斯因子: BF = P(E|H1) / P(E|H0)

        BF > 1: 证据支持 H1; BF < 1: 证据支持 H0
        """
        if likelihood_h0 <= 0:
            return float('inf') if likelihood_h1 > 0 else 1.0
        return likelihood_h1 / likelihood_h0

    @staticmethod
    def interpret_bayes_factor(bf: float) -> str:
        """解读贝叶斯因子（Jeffreys 尺度）"""
        if bf <= 1:
            return "证据不支持该假设"
        elif bf < 3:
            return "微弱证据"
        elif bf < 10:
            return "中等证据"
        elif bf < 30:
            return "强证据"
        elif bf < 100:
            return "非常强证据"
        else:
            return "决定性证据"

    @staticmethod
    def generate_decision(
        posterior: float,
        stop_loss_threshold: float = 0.20,
        conviction_threshold: float = 0.70,
    ) -> Dict:
        """旧版兼容接口（默认3条证据避免触发证据不足降级）"""
        return BayesianEngine.generate_decision_v2(
            posterior=posterior, prior=posterior, evidence_count=3,
            stop_loss_threshold=stop_loss_threshold,
            conviction_threshold=conviction_threshold,
        )

    @staticmethod
    def generate_decision_v2(
        posterior: float,
        prior: float,
        evidence_count: int = 0,
        trend_direction: str = "neutral",
        stop_loss_threshold: float = 0.20,
        conviction_threshold: float = 0.70,
    ) -> Dict:
        """
        增强版决策 — 7级粒度 + 持有周期。

        决策矩阵:
        >= 80% → strong_buy（重仓,持3个月复查）
        65-80% → buy（建仓,持2个月复查）
        55-65% → accumulate（小仓试探,每月复查）
        45-55% → watch（不入仓,收集证据,2周复查）
        35-45% → lighten（减仓1/3,1个月复查）
        20-35% → exit_half（减半仓,立即收集证据）
        < 20%  → stop_loss（清仓）

        趋势调节: 上升+1级,下降-1级
        证据量: <3条往中性方向+1级谨慎
        """
        if posterior >= 0.80:
            action, hold_days = "strong_buy", 90
            rationale = f"瓶颈强验证(P={posterior:.0%}),建议重仓,持3个月复查"
        elif posterior >= 0.65:
            action, hold_days = "buy", 60
            rationale = f"瓶颈较好支撑(P={posterior:.0%}),建议建仓,持2个月复查"
        elif posterior >= 0.55:
            action, hold_days = "accumulate", 30
            rationale = f"瓶颈初步支撑(P={posterior:.0%}),小仓试探,每月复查"
        elif posterior >= 0.45:
            action, hold_days = "watch", 14
            rationale = f"证据不足(P={posterior:.0%}),暂不入仓,专注收集证据,2周复查"
        elif posterior >= 0.35:
            action, hold_days = "lighten", 30
            rationale = f"瓶颈偏弱(P={posterior:.0%}),减仓1/3,1个月后再评估"
        elif posterior >= 0.20:
            action, hold_days = "exit_half", 7
            rationale = f"瓶颈明显弱化(P={posterior:.0%}),减半仓,收集反面证据"
        else:
            action, hold_days = "stop_loss", 0
            rationale = f"瓶颈基本证伪(P={posterior:.0%}),清仓止损"

        # 趋势调节
        if trend_direction == "strengthened" and posterior < 0.80:
            upgrade = {"watch": "accumulate", "accumulate": "buy", "lighten": "watch",
                        "exit_half": "lighten", "stop_loss": "exit_half"}
            if action in upgrade:
                action = upgrade[action]
                hold_days = max(hold_days - 7, 7)
                rationale += "; 证据持续强化,上调一级"
        elif trend_direction == "weakened" and posterior > 0.20:
            downgrade = {"strong_buy": "buy", "buy": "accumulate", "accumulate": "watch",
                          "watch": "lighten", "lighten": "exit_half"}
            if action in downgrade:
                action = downgrade[action]
                hold_days = min(hold_days + 14, 90)
                rationale += "; 证据持续弱化,下调一级"

        # 证据太少→谨慎
        if evidence_count < 3 and action in ("strong_buy", "buy"):
            action = "accumulate" if action == "buy" else "buy"
            hold_days = 30
            rationale += "; 证据不足(<3条),暂缓重仓"

        n = max(evidence_count + 3, 5)
        ci = BayesianEngine.calculate_confidence_interval(
            posterior * n + 1, (1 - posterior) * n + 1)

        next_actions = {
            "strong_buy": f"持{hold_days}天复查,后验<65%减仓",
            "buy": f"持{hold_days}天复查,关注竞争格局变化",
            "accumulate": f"每{hold_days}天小额加仓,积极收集证据",
            "watch": f"{hold_days}天内收集≥3条新证据,区分信号噪音",
            "lighten": f"减仓后{hold_days}天关注反转证据",
            "exit_half": f"减半仓后立即收集≥5条证据,{hold_days}天决定",
            "stop_loss": "清仓后移入观察列表,关注新证据",
        }

        return {
            "action": action, "posterior": posterior, "prior": prior,
            "confidence_band": ci, "confidence_width": ci[1] - ci[0],
            "evidence_count": evidence_count, "hold_days": hold_days,
            "rationale": rationale, "next_action": next_actions.get(action, ""),
        }
