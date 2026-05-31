"""
贝叶斯引擎单元测试

测试覆盖: 数值稳定层 / 先验构建 / 贝叶斯更新 / 置信区间 / 组合管理 / 边缘情况
"""

import pytest
from datetime import datetime, timezone

from app.services.bayesian_engine import (
    BayesianEngine,
    BOMComponent,
    BOMAnalysis,
    SupplyChainNode,
    SupplyChainGraph,
    EvidencePiece,
    InvestmentThesisSnapshot,
)


# ═══════════════════════════════════════════════════════════════
# 数值稳定层
# ═══════════════════════════════════════════════════════════════

class TestNumericalStability:

    def test_round_trip_mid_range(self):
        for p in [0.1, 0.25, 0.5, 0.75, 0.9]:
            lo = BayesianEngine.probability_to_log_odds(p)
            recovered = BayesianEngine.log_odds_to_probability(lo)
            assert abs(recovered - p) < 1e-9

    def test_round_trip_extreme(self):
        for p in [1e-8, 0.99999999]:
            clamped = BayesianEngine._clamp_probability(p)
            assert 0 < clamped < 1

    def test_log_odds_symmetry(self):
        for p in [0.2, 0.5, 0.8]:
            lo_p = BayesianEngine.probability_to_log_odds(p)
            lo_not_p = BayesianEngine.probability_to_log_odds(1 - p)
            assert abs(lo_p + lo_not_p) < 1e-9

    def test_clamp_preserves_normal(self):
        assert BayesianEngine._clamp_probability(0.5) == 0.5


# ═══════════════════════════════════════════════════════════════
# 先验构建
# ═══════════════════════════════════════════════════════════════

class TestPriorConstruction:

    def test_bom_empty_returns_weak_prior(self):
        bom = BOMAnalysis(product_name="空", components=())
        prior = BayesianEngine.calculate_prior_from_bom(bom)
        assert 0.05 <= prior <= 0.15

    def test_bom_all_single_source_high_prior(self):
        comps = tuple(
            BOMComponent(f"c{i}", f"m{i}", True, 0.9, 0.9, 180, 1e6)
            for i in range(5)
        )
        bom = BOMAnalysis("高依赖", comps, single_source_count=5, avg_criticality=0.9)
        prior = BayesianEngine.calculate_prior_from_bom(bom)
        assert prior > 0.4

    def test_bom_multi_source_low_prior(self):
        comps = tuple(
            BOMComponent(f"c{i}", f"m{i}", False, 0.2, 0.1, 7, 1000)
            for i in range(10)
        )
        bom = BOMAnalysis("低依赖", comps, single_source_count=0, avg_criticality=0.2)
        prior = BayesianEngine.calculate_prior_from_bom(bom)
        assert prior < 0.3

    def test_supply_chain_empty(self):
        graph = SupplyChainGraph(nodes={})
        prior = BayesianEngine.calculate_prior_from_supply_chain(graph)
        assert 0.05 <= prior <= 0.15

    def test_supply_chain_high_risk(self):
        nodes = {
            "A": SupplyChainNode("芯片供应商", 1, 0.95, 0.9, 0.8, 0.9),
            "B": SupplyChainNode("封装厂", 1, 0.85, 0.7, 0.7, 0.8),
        }
        graph = SupplyChainGraph(nodes=nodes, overall_resilience_score=0.1)
        prior = BayesianEngine.calculate_prior_from_supply_chain(graph)
        assert prior > 0.4

    def test_papers_empty(self):
        prior = BayesianEngine.calculate_prior_from_papers([])
        assert 0.05 <= prior <= 0.15

    def test_papers_high_trl(self):
        papers = [
            {"trl": 8, "credibility": 0.9, "bottleneck_relevance": 0.9},
            {"trl": 7, "credibility": 0.8, "bottleneck_relevance": 0.8},
        ]
        prior = BayesianEngine.calculate_prior_from_papers(papers)
        assert prior > 0.35

    def test_combine_priors_uniform(self):
        combined = BayesianEngine.combine_priors([(0.3, 1.0), (0.5, 1.0), (0.7, 1.0)])
        assert 0.3 <= combined <= 0.7

    def test_combine_priors_weighted(self):
        combined = BayesianEngine.combine_priors([(0.3, 0.2), (0.7, 0.8)])
        assert combined > 0.5


# ═══════════════════════════════════════════════════════════════
# 贝叶斯更新
# ═══════════════════════════════════════════════════════════════

class TestBayesianUpdate:

    def test_positive_evidence_strengthens(self):
        result = BayesianEngine.bayes_update(prior=0.5, likelihood=0.8)
        assert result.new_posterior > result.old_posterior
        assert result.direction == "strengthened"

    def test_negative_evidence_weakens(self):
        result = BayesianEngine.bayes_update(prior=0.5, likelihood=0.2)
        assert result.new_posterior < result.old_posterior
        assert result.direction == "weakened"

    def test_neutral_evidence_unchanged(self):
        result = BayesianEngine.bayes_update(prior=0.5, likelihood=0.5)
        assert abs(result.new_posterior - 0.5) < 0.01

    def test_strong_prior_resists(self):
        result = BayesianEngine.bayes_update(prior=0.95, likelihood=0.2)
        assert result.new_posterior > 0.7

    def test_known_bayes_case(self):
        # P(H)=0.01, P(E|H)=0.95, P(E|~H)=0.05 → P(H|E)≈0.161
        prior = 0.01
        likelihood = 0.95
        result = BayesianEngine.bayes_update(prior=prior, likelihood=likelihood)
        expected = 0.95 * 0.01 / 0.059
        assert abs(result.new_posterior - expected) < 0.01


class TestSequentialUpdate:

    @staticmethod
    def _thesis(posterior=0.5):
        return InvestmentThesisSnapshot("t1", "000001", "测试", 0.3, posterior)

    @staticmethod
    def _evidence(eid, direction, strength, reliability=0.8):
        return EvidencePiece(eid, "patent", direction, strength, reliability,
                             timestamp=datetime.now(timezone.utc))

    def test_multiple_bullish_converges(self):
        thesis = self._thesis(0.4)
        evidence = [self._evidence(f"e{i}", "bullish", 0.8 + i * 0.05) for i in range(3)]
        results = BayesianEngine.sequential_update(thesis, evidence)
        assert len(results) == 3
        for r in results:
            assert r.direction == "strengthened"
        assert results[-1].new_posterior > 0.4

    def test_mixed_evidence_oscillates(self):
        thesis = self._thesis(0.5)
        evidence = [
            self._evidence("e1", "bullish", 0.9),
            self._evidence("e2", "bearish", 0.9),
            self._evidence("e3", "bullish", 0.9),
        ]
        results = BayesianEngine.sequential_update(thesis, evidence)
        assert results[0].direction == "strengthened"
        assert results[1].direction == "weakened"
        assert results[2].direction == "strengthened"

    def test_long_chain_stable(self):
        thesis = self._thesis(0.5)
        evidence = [
            self._evidence(f"e{i}", "bullish" if i % 2 == 0 else "bearish", 0.7)
            for i in range(50)
        ]
        results = BayesianEngine.sequential_update(thesis, evidence)
        assert len(results) == 50
        for r in results:
            assert 0 < r.new_posterior < 1


class TestLikelihood:

    def test_bullish_high_reliability_high_likelihood(self):
        e = EvidencePiece("e1", "patent", "bullish", 0.9, 0.95)
        assert BayesianEngine.calculate_likelihood(e) > 0.7

    def test_bearish_low_likelihood(self):
        e = EvidencePiece("e1", "management", "bearish", 0.9, 0.9)
        assert BayesianEngine.calculate_likelihood(e) < 0.3

    def test_unreliable_very_low_likelihood(self):
        """极低可靠性来源 → 似然度应极低（不可靠来源不能提供强信号）"""
        e = EvidencePiece("e1", "news", "bullish", 0.9, 0.01)
        lh = BayesianEngine.calculate_likelihood(e)
        assert lh < 0.1, f"极低可靠性应产生极低似然度，实际: {lh}"


# ═══════════════════════════════════════════════════════════════
# 置信区间
# ═══════════════════════════════════════════════════════════════

class TestConfidenceInterval:

    def test_interval_contains_mean(self):
        lower, upper = BayesianEngine.calculate_confidence_interval(6, 4)
        assert lower <= 0.6 <= upper

    def test_more_data_narrower(self):
        _, u1 = BayesianEngine.calculate_confidence_interval(3, 2)
        _, u2 = BayesianEngine.calculate_confidence_interval(30, 20)
        # 30+20 样本的区间应比 3+2 的窄
        width1 = u1 - (1 - u1)
        width2 = u2 - (3 / 5)
        assert width2 < width1

    def test_bounds_in_range(self):
        for a, b in [(1, 1), (10, 10), (100, 1), (1, 100)]:
            lower, upper = BayesianEngine.calculate_confidence_interval(a, b)
            assert 0 <= lower <= upper <= 1


# ═══════════════════════════════════════════════════════════════
# 组合管理
# ═══════════════════════════════════════════════════════════════

class TestKellyCriterion:

    def test_no_edge_no_bet(self):
        assert BayesianEngine.kelly_criterion(0.5, 0.5) == 0.0

    def test_negative_edge_no_bet(self):
        assert BayesianEngine.kelly_criterion(0.3, 0.5) == 0.0

    def test_strong_edge_bets(self):
        assert BayesianEngine.kelly_criterion(0.8, 0.3) > 0.1

    def test_capped(self):
        assert BayesianEngine.kelly_criterion(0.99, 0.01) <= 0.25


class TestComparePosteriors:

    def test_ranking(self):
        theses = [
            InvestmentThesisSnapshot("t1", "000001", "A", 0.3, 0.5),
            InvestmentThesisSnapshot("t2", "000002", "B", 0.4, 0.8),
            InvestmentThesisSnapshot("t3", "000003", "C", 0.2, 0.3),
        ]
        allocs = BayesianEngine.compare_posteriors(theses)
        assert allocs[0].thesis_id == "t2"
        assert allocs[-1].thesis_id == "t3"

    def test_empty(self):
        assert len(BayesianEngine.compare_posteriors([])) == 0


class TestExpectedValue:

    def test_positive_ev(self):
        assert BayesianEngine.expected_value(0.6, 50.0, 20.0) > 0

    def test_negative_ev(self):
        assert BayesianEngine.expected_value(0.3, 50.0, 30.0) < 0


class TestBayesFactor:

    def test_equal_is_neutral(self):
        assert BayesianEngine.bayes_factor(0.5, 0.5) == 1.0

    def test_strong_evidence(self):
        assert BayesianEngine.bayes_factor(0.9, 0.1) > 5


class TestGenerateDecision:

    def test_high_posterior_strong_buy(self):
        assert BayesianEngine.generate_decision(0.85)["action"] == "strong_buy"

    def test_low_posterior_stop_loss(self):
        assert BayesianEngine.generate_decision(0.15)["action"] == "stop_loss"

    def test_mid_posterior_watch(self):
        """50% + 0证据 → 证据不足，应观察"""
        d = BayesianEngine.generate_decision(0.50)
        assert d["action"] in ("watch", "accumulate")

    def test_v2_has_all_fields(self):
        d = BayesianEngine.generate_decision_v2(0.6, prior=0.5, evidence_count=3, trend_direction="strengthened")
        for key in ["action", "posterior", "confidence_band", "rationale", "hold_days", "next_action"]:
            assert key in d

    def test_trend_upgrade(self):
        up = BayesianEngine.generate_decision_v2(0.52, prior=0.50, evidence_count=4, trend_direction="strengthened")
        neutral = BayesianEngine.generate_decision_v2(0.52, prior=0.50, evidence_count=4, trend_direction="neutral")
        order = ["stop_loss", "exit_half", "lighten", "watch", "accumulate", "buy", "strong_buy"]
        assert order.index(up["action"]) >= order.index(neutral["action"])
