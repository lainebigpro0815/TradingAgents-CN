"""基金相关数据模型"""
from typing import Optional, List
from pydantic import BaseModel, Field


class FundBasicInfo(BaseModel):
    """基金基本信息"""
    code: str = Field(..., description="基金代码")
    name: str = Field(..., description="基金名称")
    fund_type: str = Field(default="", description="基金类型: 股票型/混合型/债券型/指数型/ETF等")
    scale: Optional[float] = Field(default=None, description="基金规模(亿元)")
    establish_date: Optional[str] = Field(default=None, description="成立日期")
    company: Optional[str] = Field(default=None, description="基金公司")
    benchmark: Optional[str] = Field(default=None, description="业绩基准")
    fee_rate: Optional[float] = Field(default=None, description="管理费率(%)")


class FundNav(BaseModel):
    """基金净值数据"""
    code: str
    date: str
    unit_nav: float = Field(..., description="单位净值")
    accumulated_nav: float = Field(..., description="累计净值")
    daily_return: Optional[float] = Field(default=None, description="日收益率(%)")


class FundHolding(BaseModel):
    """基金持仓"""
    code: str
    report_date: str = Field(..., description="报告期")
    stock_code: str = Field(..., description="持仓股票代码")
    stock_name: str = Field(default="", description="持仓股票名称")
    ratio: float = Field(..., description="占净值比(%)")
    shares: Optional[float] = Field(default=None, description="持股数(万股)")
    market_value: Optional[float] = Field(default=None, description="持仓市值(亿元)")


class FundManager(BaseModel):
    """基金经理信息"""
    name: str
    fund_code: str
    experience: Optional[str] = Field(default=None, description="从业年限")
    managed_funds: int = Field(default=0, description="在管基金数")
    total_scale: Optional[float] = Field(default=None, description="管理总规模(亿元)")
    avg_return: Optional[float] = Field(default=None, description="年化回报(%)")


class FundSummary(BaseModel):
    """基金综合分析摘要"""
    code: str
    name: str
    fund_type: str
    nav: Optional[FundNav] = None
    info: Optional[FundBasicInfo] = None
    holdings: List[FundHolding] = Field(default_factory=list)
    manager: Optional[FundManager] = None
    rating_4433: Optional[bool] = Field(default=None, description="是否满足4433法则")
    ranking_percentile: Optional[float] = Field(default=None, description="同类排名百分位")


class FundScreeningRequest(BaseModel):
    """基金筛选请求"""
    use_4433: bool = Field(default=False, description="是否使用4433法则")
    fund_types: List[str] = Field(default_factory=list, description="基金类型筛选")
    min_scale: Optional[float] = Field(default=None, description="最小规模(亿元)")
    min_years: Optional[int] = Field(default=None, description="最低成立年限")
    max_drawdown: Optional[float] = Field(default=None, description="最大回撤上限(%)")
    min_sharpe: Optional[float] = Field(default=None, description="最低夏普比率")
    sort_by: str = Field(default="return_1y", description="排序字段")
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=20, ge=1, le=100)


class FundScreeningResponse(BaseModel):
    """基金筛选响应"""
    funds: List[FundSummary] = Field(default_factory=list)
    total: int = 0
    page: int = 1
    page_size: int = 20
