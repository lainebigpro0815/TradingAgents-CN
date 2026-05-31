"""
贝叶斯分析框架配置 — 环境变量 + 默认值
"""

import os


class BayesianConfig:
    """贝叶斯引擎全局配置"""

    default_prior: float = float(os.getenv("BAYESIAN_DEFAULT_PRIOR", "0.5"))
    min_evidence_for_action: int = int(os.getenv("BAYESIAN_MIN_EVIDENCE_FOR_ACTION", "3"))
    stop_loss_threshold: float = float(os.getenv("BAYESIAN_STOP_LOSS_THRESHOLD", "0.20"))
    conviction_threshold: float = float(os.getenv("BAYESIAN_CONVICTION_THRESHOLD", "0.70"))
    kelly_fraction_cap: float = float(os.getenv("BAYESIAN_KELLY_CAP", "0.25"))
    evidence_staleness_days: int = int(os.getenv("BAYESIAN_EVIDENCE_STALENESS_DAYS", "90"))
    time_decay_lambda: float = float(os.getenv("BAYESIAN_TIME_DECAY_LAMBDA", "0.01"))
    confidence_level: float = float(os.getenv("BAYESIAN_CONFIDENCE_LEVEL", "0.95"))
    false_positive_rate: float = float(os.getenv("BAYESIAN_FALSE_POSITIVE_RATE", "0.3"))


bayesian_config = BayesianConfig()
