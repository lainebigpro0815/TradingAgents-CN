"""交易规则数据模型"""
from datetime import datetime
from enum import Enum
from typing import Optional, List
from pydantic import BaseModel, Field, ConfigDict
from app.utils.timezone import now_tz
from app.models.user import PyObjectId


class RuleType(str, Enum):
    RISK = "risk"           # 风控规则
    PORTFOLIO = "portfolio" # 组合规则
    REBALANCE = "rebalance" # 调仓规则
    OPPORTUNITY = "opportunity"  # 机会规则


class RuleCondition(BaseModel):
    """规则条件"""
    field: str = Field(..., description="条件字段: single_stock_exposure/fund_similarity/max_drawdown/underperform_benchmark/not_satisfy_4433")
    operator: str = Field(default="gt", description="操作符: gt/lt/gte/lte/eq")
    value: float = Field(..., description="阈值")


class TradingRule(BaseModel):
    """交易规则"""

    id: Optional[PyObjectId] = Field(default_factory=PyObjectId, alias="_id")
    user_id: PyObjectId
    name: str = Field(..., description="规则名称")
    rule_type: RuleType
    description: str = Field(default="", description="规则说明")
    conditions: List[RuleCondition] = Field(default_factory=list, description="触发条件列表")
    action: str = Field(default="减仓", description="建议操作: 持有/加仓/减仓/清仓")
    enabled: bool = Field(default=True, description="是否启用")
    priority: int = Field(default=0, description="优先级")
    created_at: datetime = Field(default_factory=now_tz)
    updated_at: datetime = Field(default_factory=now_tz)
    model_config = ConfigDict(populate_by_name=True, arbitrary_types_allowed=True)


class RuleCreate(BaseModel):
    """创建规则请求"""
    name: str
    rule_type: RuleType
    description: str = ""
    conditions: List[RuleCondition] = Field(default_factory=list)
    action: str = "减仓"
    priority: int = 0


class RuleUpdate(BaseModel):
    """更新规则请求"""
    name: Optional[str] = None
    rule_type: Optional[RuleType] = None
    description: Optional[str] = None
    conditions: Optional[List[RuleCondition]] = None
    action: Optional[str] = None
    priority: Optional[int] = None


class RuleCheckResult(BaseModel):
    """规则检视结果"""
    rule_id: str
    rule_name: str
    triggered: bool = False
    matched_funds: List[str] = Field(default_factory=list, description="触发的基金代码")
    detail: str = Field(default="", description="触发详情")
