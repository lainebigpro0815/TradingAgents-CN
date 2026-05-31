"""
贝叶斯投资分析 — Pydantic V2 领域模型

实现 Serenity 投资方法论的完整数据模型层:
- 瓶颈 (Bottleneck) — 供应链/产业中的"霍尔木兹海峡"
- 投资论文 (InvestmentThesis) — 先验→后验→证据→日志
- 证据 (EvidencePiece) — 贝叶斯更新的输入
- 组合配置 (PortfolioAllocation) — 动态轮动建议
"""

from datetime import datetime
from typing import Optional, List, Tuple
from enum import Enum

from pydantic import BaseModel, Field, ConfigDict, field_serializer
from bson import ObjectId

from app.models.user import PyObjectId
from app.utils.timezone import now_tz


# ═══════════════════════════════════════════════════════════════
# 枚举
# ═══════════════════════════════════════════════════════════════

class BottleneckType(str, Enum):
    SUPPLY_CHAIN = "supply_chain"
    TECHNOLOGY = "technology"
    REGULATORY = "regulatory"
    CAPACITY = "capacity"
    GEOPOLITICAL = "geopolitical"
    TALENT = "talent"
    PATENT = "patent"


class EvidenceType(str, Enum):
    PATENT = "patent"
    LONG_TERM_CONTRACT = "long_term_contract"
    YIELD_RATE = "yield_rate"
    MANAGEMENT_QUALITY = "management_quality"
    ACADEMIC_PAPER = "academic_paper"
    BOM_ANALYSIS = "bom_analysis"
    CAPACITY_EXPANSION = "capacity_expansion"
    REGULATORY_FILING = "regulatory_filing"
    CUSTOMER_WIN = "customer_win"
    COMPETITIVE_MOAT = "competitive_moat"
    INDUSTRY_NEWS = "industry_news"
    FINANCIAL_REPORT = "financial_report"
    INSIDER_TRANSACTION = "insider_transaction"


class EvidenceDirection(str, Enum):
    BULLISH = "bullish"
    BEARISH = "bearish"


class ThesisStatus(str, Enum):
    ACTIVE = "active"
    PAUSED = "paused"
    CLOSED_WON = "closed_won"
    CLOSED_LOSS = "closed_loss"


# ═══════════════════════════════════════════════════════════════
# 供应链/BOM 模型
# ═══════════════════════════════════════════════════════════════

class SupplyChainNodeModel(BaseModel):
    """供应链节点 — BOM表拆解后的供应商/技术节点"""
    name: str = Field(..., description="节点名称")
    tier: int = Field(default=1, ge=1, le=3, description="1=直接供应商 2=二级 3=三级")
    criticality_score: float = Field(default=0.5, ge=0.0, le=1.0)
    substitution_difficulty: float = Field(default=0.5, ge=0.0, le=1.0)
    geopolitical_risk: float = Field(default=0.3, ge=0.0, le=1.0)
    concentration_risk: float = Field(default=0.3, ge=0.0, le=1.0)
    country: Optional[str] = None
    model_config = ConfigDict(extra="allow")


class BOMComponentModel(BaseModel):
    """BOM物料 — 产品物料清单中的单个组件"""
    name: str = Field(..., description="组件名称")
    material: Optional[str] = None
    is_single_source: bool = False
    criticality_score: float = Field(default=0.5, ge=0.0, le=1.0)
    substitution_difficulty: float = Field(default=0.5, ge=0.0, le=1.0)
    lead_time_days: int = Field(default=30, ge=0)
    annual_cost: float = Field(default=0.0, ge=0.0)
    supplier_count: int = Field(default=1, ge=0)
    model_config = ConfigDict(extra="allow")


class BOMAnalysisModel(BaseModel):
    """BOM分析结果"""
    product_name: str
    components: List[BOMComponentModel] = Field(default_factory=list)
    single_source_count: int = 0
    avg_criticality: float = 0.0
    notes: Optional[str] = None
    model_config = ConfigDict(extra="allow")


class SupplyChainGraphModel(BaseModel):
    """供应链图"""
    bottleneck_id: Optional[str] = None
    nodes: List[SupplyChainNodeModel] = Field(default_factory=list)
    overall_resilience_score: float = Field(default=0.5, ge=0.0, le=1.0)
    disruption_history: Optional[str] = None
    model_config = ConfigDict(extra="allow")


class AcademicPaperModel(BaseModel):
    """学术论文/研报"""
    title: str
    trl: int = Field(default=5, ge=1, le=9, description="技术就绪度 1-9")
    credibility: float = Field(default=0.5, ge=0.0, le=1.0)
    bottleneck_relevance: float = Field(default=0.5, ge=0.0, le=1.0)
    key_findings: Optional[str] = None
    url: Optional[str] = None
    model_config = ConfigDict(extra="allow")


# ═══════════════════════════════════════════════════════════════
# 核心贝叶斯模型
# ═══════════════════════════════════════════════════════════════

class EvidencePieceModel(BaseModel):
    """证据片段 — 触发贝叶斯更新的最小信息单元（仅追加，不修改）"""
    evidence_id: str = Field(default_factory=lambda: str(ObjectId()))
    evidence_type: EvidenceType
    direction: EvidenceDirection
    strength: float = Field(default=0.7, ge=0.0, le=1.0)
    source_reliability: float = Field(default=0.8, ge=0.0, le=1.0)
    description: str = ""
    source_url: Optional[str] = None
    related_bottleneck_ids: List[str] = Field(default_factory=list)
    timestamp: datetime = Field(default_factory=now_tz)
    model_config = ConfigDict(extra="allow")


class BayesianLogEntry(BaseModel):
    """贝叶斯更新日志 — 完整审计追踪（仅追加，不修改）"""
    evidence_id: str
    old_posterior: float
    new_posterior: float
    likelihood: float
    marginal_likelihood: float
    update_magnitude: float
    direction: str  # "strengthened" / "weakened"
    timestamp: datetime = Field(default_factory=now_tz)
    model_config = ConfigDict(extra="allow")


class BottleneckModel(BaseModel):
    """瓶颈 — 产业"霍尔木兹海峡"节点"""
    id: Optional[PyObjectId] = Field(default_factory=PyObjectId, alias="_id")
    bottleneck_id: str = Field(default_factory=lambda: str(ObjectId()))
    name: str
    bottleneck_type: BottleneckType
    description: str = ""
    stock_symbols: List[str] = Field(default_factory=list)
    prior_probability: float = Field(default=0.3, ge=0.0, le=1.0)
    confidence_interval: Optional[Tuple[float, float]] = None
    supply_chain_nodes: List[SupplyChainNodeModel] = Field(default_factory=list)
    bom_components: List[BOMComponentModel] = Field(default_factory=list)
    academic_papers: List[AcademicPaperModel] = Field(default_factory=list)
    discovery_date: datetime = Field(default_factory=now_tz)
    created_at: datetime = Field(default_factory=now_tz)
    updated_at: datetime = Field(default_factory=now_tz)
    model_config = ConfigDict(populate_by_name=True, arbitrary_types_allowed=True, extra="allow")

    @field_serializer('id')
    def serialize_id(self, id: Optional[PyObjectId], _info) -> Optional[str]:
        return str(id) if id is not None else None


class InvestmentThesisModel(BaseModel):
    """
    投资论文 — 贝叶斯框架核心载体

    生命周期: 先验P(H) → 收集证据E → 更新后验P(H|E) → 决策 → 关闭
    所有字段变更通过创建新对象实现（不可变模式）。
    """
    id: Optional[PyObjectId] = Field(default_factory=PyObjectId, alias="_id")
    thesis_id: str = Field(default_factory=lambda: str(ObjectId()))
    user_id: PyObjectId
    stock_symbol: str
    stock_name: str = ""
    bottleneck_id: str
    bottleneck_name: str = ""
    # 贝叶斯核心
    prior_probability: float = Field(default=0.3, ge=0.0, le=1.0)
    current_posterior: float = Field(default=0.3, ge=0.0, le=1.0)
    confidence_interval: Optional[Tuple[float, float]] = None
    # 仅追加的审计追踪
    evidence_history: List[EvidencePieceModel] = Field(default_factory=list)
    bayesian_log: List[BayesianLogEntry] = Field(default_factory=list)
    # 仓位管理
    position_size_pct: float = Field(default=0.0, ge=0.0, le=1.0)
    entry_price: Optional[float] = None
    stop_loss_threshold: float = Field(default=0.20)
    conviction_threshold: float = Field(default=0.70)
    # 状态
    status: ThesisStatus = ThesisStatus.ACTIVE
    kelly_fraction: float = Field(default=0.0, ge=0.0, le=1.0)
    # 时间
    created_at: datetime = Field(default_factory=now_tz)
    updated_at: datetime = Field(default_factory=now_tz)
    closed_at: Optional[datetime] = None
    tags: List[str] = Field(default_factory=list)

    model_config = ConfigDict(populate_by_name=True, arbitrary_types_allowed=True, extra="allow")

    @field_serializer('id')
    def serialize_id(self, id: Optional[PyObjectId], _info) -> Optional[str]:
        return str(id) if id is not None else None

    @field_serializer('user_id')
    def serialize_user_id(self, uid: PyObjectId, _info) -> str:
        return str(uid)


class PortfolioAllocationModel(BaseModel):
    """组合配置建议"""
    thesis_id: str
    stock_symbol: str
    stock_name: str = ""
    posterior_probability: float
    kelly_fraction: float = 0.0
    suggested_allocation_pct: float = 0.0
    current_allocation_pct: float = 0.0
    rebalance_needed: bool = False
    ranking: int = 0
    expected_return: float = 0.0
    model_config = ConfigDict(extra="allow")


class BayesianPortfolioSnapshot(BaseModel):
    """贝叶斯组合快照"""
    user_id: PyObjectId
    allocations: List[PortfolioAllocationModel] = Field(default_factory=list)
    total_capital: float = 0.0
    timestamp: datetime = Field(default_factory=now_tz)
    rebalance_recommendations: List[str] = Field(default_factory=list)
    summary: Optional[str] = None
    model_config = ConfigDict(arbitrary_types_allowed=True, extra="allow")

    @field_serializer('user_id')
    def serialize_user_id(self, uid: PyObjectId, _info) -> str:
        return str(uid)


# ═══════════════════════════════════════════════════════════════
# API 请求/响应
# ═══════════════════════════════════════════════════════════════

class CreateThesisRequest(BaseModel):
    stock_symbol: str
    stock_name: str = ""
    bottleneck_id: str
    prior_override: Optional[float] = Field(None, ge=0.0, le=1.0)
    position_size_pct: float = Field(default=0.05, ge=0.0, le=1.0)
    tags: List[str] = Field(default_factory=list)


class SubmitEvidenceRequest(BaseModel):
    evidence_type: EvidenceType
    direction: EvidenceDirection
    strength: float = Field(default=0.7, ge=0.0, le=1.0)
    source_reliability: float = Field(default=0.8, ge=0.0, le=1.0)
    description: str = ""
    source_url: Optional[str] = None


class CreateBottleneckRequest(BaseModel):
    name: str
    bottleneck_type: BottleneckType
    description: str = ""
    stock_symbols: List[str] = Field(default_factory=list)
    supply_chain_nodes: List[SupplyChainNodeModel] = Field(default_factory=list)
    bom_components: List[BOMComponentModel] = Field(default_factory=list)
    academic_papers: List[AcademicPaperModel] = Field(default_factory=list)


class CalculatePriorRequest(BaseModel):
    bottleneck_id: Optional[str] = None
    use_bom: bool = True
    use_supply_chain: bool = True
    use_papers: bool = True
    bom_data: Optional[BOMAnalysisModel] = None
    supply_chain_data: Optional[SupplyChainGraphModel] = None
    papers_data: Optional[List[AcademicPaperModel]] = None


class PriorCalculationResult(BaseModel):
    bottleneck_id: Optional[str] = None
    combined_prior: float
    bom_prior: Optional[float] = None
    supply_chain_prior: Optional[float] = None
    papers_prior: Optional[float] = None
    confidence_interval: Tuple[float, float]
    methodology: str = ""


class EvidenceSubmissionResult(BaseModel):
    update: BayesianLogEntry
    new_posterior: float
    recommendation: str  # increase_position/hold/reduce_position/stop_loss
    thesis_id: str


class ThesisListQuery(BaseModel):
    status: Optional[ThesisStatus] = None
    stock_symbol: Optional[str] = None
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=20, ge=1, le=100)
