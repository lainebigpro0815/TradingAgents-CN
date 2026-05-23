"""持仓管理数据模型"""
from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field, ConfigDict
from app.utils.timezone import now_tz
from app.models.user import PyObjectId


class PortfolioItem(BaseModel):
    """用户持仓项"""

    id: Optional[PyObjectId] = Field(default_factory=PyObjectId, alias="_id")
    user_id: PyObjectId
    fund_code: str = Field(..., description="基金代码")
    fund_name: str = Field(..., description="基金名称")
    amount: float = Field(..., gt=0, description="持有金额(元)")
    cost_price: Optional[float] = Field(None, description="成本净值")
    shares: Optional[float] = Field(None, description="持有份额")
    add_date: datetime = Field(default_factory=now_tz, description="添加日期")
    notes: str = Field(default="", description="备注")
    model_config = ConfigDict(populate_by_name=True, arbitrary_types_allowed=True)


class PortfolioCreate(BaseModel):
    """添加持仓请求"""
    fund_code: str
    fund_name: str
    amount: float = Field(..., gt=0)
    cost_price: Optional[float] = None
    shares: Optional[float] = None
    notes: str = ""


class PortfolioUpdate(BaseModel):
    """更新持仓请求"""
    amount: Optional[float] = Field(None, gt=0)
    cost_price: Optional[float] = None
    shares: Optional[float] = None
    notes: Optional[str] = None


class UnderlyingStock(BaseModel):
    """穿透后的底层股票"""
    stock_code: str
    stock_name: str
    total_weight: float = Field(..., description="穿透后总权重(%)")
    source_funds: List[str] = Field(default_factory=list, description="来源基金列表")
    industry: Optional[str] = None


class IndustryExposure(BaseModel):
    """行业分布"""
    industry: str
    weight: float = Field(..., description="行业占比(%)")


class PenetrationResult(BaseModel):
    """穿透分析结果"""
    total_value: float = Field(..., description="持仓总市值")
    underlying_stocks: List[UnderlyingStock] = Field(default_factory=list)
    industry_exposure: List[IndustryExposure] = Field(default_factory=list)
    fund_overlap: List[Dict[str, Any]] = Field(default_factory=list, description="基金相似度矩阵")
    concentration_risk: Optional[str] = Field(None, description="集中度风险提示")


class FundAdvice(BaseModel):
    """单基金操作建议"""
    fund_code: str
    fund_name: str
    action: str = Field(..., description="建议操作: 持有/加仓/减仓/清仓")
    confidence: float = Field(default=0.0, description="置信度 0-1")
    reasons: List[str] = Field(default_factory=list, description="建议理由")
    triggered_rules: List[str] = Field(default_factory=list, description="触发的规则ID列表")


class PortfolioAdviceResponse(BaseModel):
    """持仓建议响应"""
    items: List[FundAdvice] = Field(default_factory=list)
    overall_risk: str = Field(default="normal", description="整体风险: low/normal/high/critical")
    summary: str = Field(default="", description="总体建议摘要")
    generated_at: datetime = Field(default_factory=now_tz)
