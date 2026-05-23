# 基金分析功能扩展 - 实现计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 为 TradingAgents-CN 扩展基金分析能力，实现「筛选→分析→持仓围观→操作建议」完整闭环

**Architecture:** 在现有股票分析架构上增量扩展，不改动股票模块。数据层新增 FundAKShareProvider + TianTianFundProvider，Agent 管线通过工具注入区分股票/基金模式，前端新增 3 个页面（FundScreening / MyPortfolio / TradingRules），扩展 SingleAnalysis.vue 支持基金分析

**Tech Stack:** Python 3.12+ / FastAPI / LangGraph / AKShare / MongoDB / Vue 3 + Element Plus + TypeScript

---

## 文件结构设计

```
新增文件 (19):
  tradingagents/dataflows/providers/china/fund_akshare.py    # AKShare基金数据提供器
  tradingagents/dataflows/providers/china/fund_tiantian.py   # 天天基金数据提供器
  tradingagents/dataflows/providers/china/fund_cache.py      # MongoDB缓存管理器
  app/models/fund.py                                         # 基金数据模型
  app/models/portfolio.py                                    # 持仓数据模型
  app/models/rules.py                                        # 交易规则模型
  app/services/fund_service.py                               # 基金数据服务
  app/services/portfolio_service.py                          # 持仓管理+建议引擎
  app/services/rule_engine.py                                # 规则引擎
  app/routers/funds.py                                       # 基金API路由
  app/routers/portfolio.py                                   # 持仓API路由
  app/routers/rules.py                                       # 规则API路由
  tradingagents/graph/holdings_penetration.py                # 持仓穿透分析
  frontend/src/api/funds.ts                                  # 基金API客户端
  frontend/src/api/portfolio.ts                              # 持仓API客户端
  frontend/src/api/rules.ts                                  # 规则API客户端
  frontend/src/views/FundScreening.vue                       # 基金筛选页
  frontend/src/views/MyPortfolio.vue                         # 我的持仓页
  frontend/src/views/TradingRules.vue                        # 交易规则页

修改文件 (8):
  app/main.py                                                # 注册3个新路由
  tradingagents/agents/utils/agent_utils.py                   # Toolkit增加5个基金工具
  tradingagents/graph/trading_graph.py                        # 增加基金工具节点
  tradingagents/graph/setup.py                                # 增加market_type分支
  tradingagents/graph/propagation.py                          # 增加market_type到初始状态
  frontend/src/router/index.ts                                # 3组新路由
  frontend/src/types/analysis.ts                              # market_type增加"基金"
  frontend/src/views/Analysis/SingleAnalysis.vue              # 增加基金选项
```

---

### Task 1: 基金数据模型

**Files:**
- Create: `app/models/fund.py`
- Create: `app/models/portfolio.py`
- Create: `app/models/rules.py`

- [ ] **Step 1: 创建基金数据模型 `app/models/fund.py`**

```python
"""基金相关数据模型"""
from datetime import datetime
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
```

- [ ] **Step 2: 创建持仓数据模型 `app/models/portfolio.py`**

```python
"""持仓管理数据模型"""
from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field
from bson import ObjectId
from app.models.user import PyObjectId


class PortfolioItem(BaseModel):
    """用户持仓项"""
    id: Optional[PyObjectId] = Field(default_factory=PyObjectId, alias="_id")
    user_id: PyObjectId
    fund_code: str = Field(..., description="基金代码")
    fund_name: str = Field(..., description="基金名称")
    amount: float = Field(..., gt=0, description="持有金额(元)")
    cost_price: Optional[float] = Field(default=None, description="成本净值")
    shares: Optional[float] = Field(default=None, description="持有份额")
    add_date: datetime = Field(default_factory=datetime.utcnow, description="添加日期")
    notes: str = Field(default="", description="备注")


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
    amount: Optional[float] = Field(default=None, gt=0)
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
    concentration_risk: Optional[str] = Field(default=None, description="集中度风险提示")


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
    generated_at: datetime = Field(default_factory=datetime.utcnow)
```

- [ ] **Step 3: 创建规则数据模型 `app/models/rules.py`**

```python
"""交易规则数据模型"""
from datetime import datetime
from typing import Optional, List, Any
from pydantic import BaseModel, Field
from enum import Enum
from bson import ObjectId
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
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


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
```

- [ ] **Step 4: 提交**

```bash
git add app/models/fund.py app/models/portfolio.py app/models/rules.py
git commit -m "feat: add fund, portfolio, rules data models"
```

---

### Task 2: FundAKShareProvider 数据层

**Files:**
- Create: `tradingagents/dataflows/providers/china/fund_akshare.py`
- Create: `tradingagents/dataflows/providers/china/fund_cache.py`

- [ ] **Step 1: 创建 FundCacheManager**

```python
"""基金数据缓存管理器 - MongoDB TTL 缓存"""
from datetime import datetime
from typing import Optional, Any
import logging

logger = logging.getLogger(__name__)


class FundCacheManager:
    """MongoDB TTL 缓存管理器"""

    CACHE_COLLECTION = "fund_cache"
    TTL_MAP = {
        "nav": 3600,
        "holdings": 86400,
        "info": 86400,
        "manager": 86400,
        "rating": 604800,
        "ranking": 604800,
        "screening": 3600,
        "etf_spot": 300,
        "news": 1800,
    }

    def __init__(self, db):
        self.db = db
        self.collection = db[self.CACHE_COLLECTION]
        self._ensure_indexes()

    def _ensure_indexes(self):
        try:
            self.collection.create_index("cache_key", unique=True)
            self.collection.create_index("created_at", expireAfterSeconds=86400)
        except Exception:
            pass

    async def get(self, cache_key: str) -> Optional[dict]:
        doc = await self.collection.find_one({"cache_key": cache_key})
        if not doc:
            return None
        ttl = self.TTL_MAP.get(doc.get("data_type", ""), 3600)
        age = (datetime.utcnow() - doc["created_at"]).total_seconds()
        if age > ttl:
            return None
        return doc.get("data")

    async def set(self, cache_key: str, data: Any, data_type: str):
        await self.collection.update_one(
            {"cache_key": cache_key},
            {"$set": {
                "data": data,
                "data_type": data_type,
                "created_at": datetime.utcnow()
            }},
            upsert=True
        )

    async def invalidate(self, cache_key: str):
        await self.collection.delete_one({"cache_key": cache_key})
```

- [ ] **Step 2: 创建 FundAKShareProvider**

```python
"""AKShare 基金数据提供器"""
import asyncio
import logging
from typing import Optional, Dict, Any, List
from datetime import datetime

logger = logging.getLogger(__name__)


class FundAKShareProvider:
    """封装 AKShare 基金接口"""

    def __init__(self, cache_manager: Optional[FundCacheManager] = None):
        self.cache = cache_manager

    async def _call_ak(self, func_name: str, *args, **kwargs):
        """在 asyncio executor 中调用同步 AKShare 函数"""
        import akshare as ak
        loop = asyncio.get_event_loop()
        func = getattr(ak, func_name)
        return await loop.run_in_executor(None, lambda: func(*args, **kwargs))

    async def get_fund_nav(self, code: str) -> Dict[str, Any]:
        """获取基金净值历史走势"""
        cache_key = f"fund_nav_{code}"
        if self.cache and (cached := await self.cache.get(cache_key)):
            return cached
        try:
            df = await self._call_ak("fund_open_fund_info_em", symbol=code, indicator="单位净值走势")
            navs = []
            for _, row in df.iterrows():
                navs.append({
                    "date": str(row.iloc[0]),
                    "unit_nav": float(row.iloc[1]) if row.iloc[1] else 0,
                    "accumulated_nav": float(row.iloc[2]) if row.iloc[2] else 0,
                    "daily_return": float(row.iloc[3]) if len(row) > 3 and row.iloc[3] else None,
                })
            result = {"code": code, "navs": navs, "count": len(navs)}
            if self.cache:
                await self.cache.set(cache_key, result, "nav")
            return result
        except Exception as e:
            logger.error(f"获取基金净值失败 {code}: {e}")
            return {"code": code, "navs": [], "error": str(e)}

    async def get_fund_holdings(self, code: str, year: str = "2025") -> List[Dict[str, Any]]:
        """获取基金前十大重仓股"""
        cache_key = f"fund_holdings_{code}_{year}"
        if self.cache and (cached := await self.cache.get(cache_key)):
            return cached
        try:
            df = await self._call_ak("fund_portfolio_hold_detail_em", symbol=code, date=year)
            holdings = []
            for _, row in df.iterrows():
                holdings.append({
                    "stock_code": str(row.iloc[0]),
                    "stock_name": str(row.iloc[1]) if len(row) > 1 else "",
                    "ratio": float(row.iloc[2]) if len(row) > 2 and row.iloc[2] else 0,
                })
            if self.cache:
                await self.cache.set(cache_key, holdings, "holdings")
            return holdings
        except Exception as e:
            logger.error(f"获取基金持仓失败 {code}: {e}")
            return []

    async def get_fund_info(self, code: str) -> Dict[str, Any]:
        """获取基金基本信息"""
        cache_key = f"fund_info_{code}"
        if self.cache and (cached := await self.cache.get(cache_key)):
            return cached
        try:
            df = await self._call_ak("fund_individual_basic_info_xq", symbol=code)
            row = df.iloc[0] if len(df) > 0 else None
            result = {
                "code": code,
                "name": str(row.iloc[1]) if row is not None and len(row) > 1 else code,
                "fund_type": str(row.iloc[2]) if row is not None and len(row) > 2 else "",
                "scale": float(row.iloc[3]) if row is not None and len(row) > 3 and row.iloc[3] else None,
                "establish_date": str(row.iloc[4]) if row is not None and len(row) > 4 else None,
                "company": str(row.iloc[5]) if row is not None and len(row) > 5 else None,
            }
            if self.cache:
                await self.cache.set(cache_key, result, "info")
            return result
        except Exception as e:
            logger.error(f"获取基金信息失败 {code}: {e}")
            return {"code": code, "error": str(e)}

    async def get_fund_manager(self, code: str) -> Dict[str, Any]:
        """获取基金经理信息"""
        cache_key = f"fund_manager_{code}"
        if self.cache and (cached := await self.cache.get(cache_key)):
            return cached
        try:
            df = await self._call_ak("fund_manager", fund=code)
            if df is not None and len(df) > 0:
                row = df.iloc[0]
                result = {
                    "name": str(row.get("姓名", "")),
                    "fund_code": code,
                    "experience": str(row.get("任职时间", "")) if "任职时间" in df.columns else None,
                    "managed_funds": int(row.get("在管基金数量", 0)) if "在管基金数量" in df.columns else 0,
                    "total_scale": float(row.get("在管基金规模", 0)) if "在管基金规模" in df.columns else None,
                }
            else:
                result = {"name": "", "fund_code": code}
            if self.cache:
                await self.cache.set(cache_key, result, "manager")
            return result
        except Exception as e:
            logger.error(f"获取基金经理失败 {code}: {e}")
            return {"name": "", "fund_code": code, "error": str(e)}

    async def screen_funds_4433(self) -> List[Dict[str, Any]]:
        """4433法则筛选"""
        try:
            df = await self._call_ak("fund_rating_4433")
            funds = []
            for _, row in df.iterrows():
                funds.append({
                    "code": str(row.get("基金代码", "")),
                    "name": str(row.get("基金简称", "")),
                    "fund_type": str(row.get("基金类型", "")),
                    "return_3m": float(row.get("近3月", 0)) if row.get("近3月") else None,
                    "return_1y": float(row.get("近1年", 0)) if row.get("近1年") else None,
                    "return_3y": float(row.get("近3年", 0)) if row.get("近3年") else None,
                    "sharpe": float(row.get("夏普比率", 0)) if row.get("夏普比率") else None,
                    "max_drawdown": float(row.get("最大回撤", 0)) if row.get("最大回撤") else None,
                })
            return funds
        except Exception as e:
            logger.error(f"4433筛选失败: {e}")
            return []

    async def get_fund_ranking(self, category: str = "全部") -> List[Dict[str, Any]]:
        """获取同类排名"""
        try:
            df = await self._call_ak("fund_open_fund_rank_em", symbol=category)
            rankings = []
            for _, row in df.iterrows():
                rankings.append({
                    "code": str(row.iloc[0]),
                    "name": str(row.iloc[1]) if len(row) > 1 else "",
                    "return_1w": float(row.iloc[2]) if len(row) > 2 and row.iloc[2] else None,
                    "return_1m": float(row.iloc[3]) if len(row) > 3 and row.iloc[3] else None,
                    "return_3m": float(row.iloc[4]) if len(row) > 4 and row.iloc[4] else None,
                    "return_1y": float(row.iloc[5]) if len(row) > 5 and row.iloc[5] else None,
                })
            return rankings
        except Exception as e:
            logger.error(f"获取排名失败: {e}")
            return []

    async def get_fund_news(self, code: str) -> List[Dict[str, Any]]:
        """获取基金新闻"""
        try:
            df = await self._call_ak("fund_news_em", fund=code)
            news = []
            rows_to_process = df.head(20) if df is not None else []
            for _, row in enumerate(rows_to_process.itertuples()):
                news.append({
                    "title": str(getattr(row, 'Index', '')),
                    "date": str(getattr(row, 'Index', '')),
                })
            return news
        except Exception as e:
            logger.error(f"获取基金新闻失败 {code}: {e}")
            return []

    async def get_etf_info(self, code: str) -> Dict[str, Any]:
        """获取ETF实时行情"""
        cache_key = f"etf_spot_{code}"
        if self.cache and (cached := await self.cache.get(cache_key)):
            return cached
        try:
            df = await self._call_ak("fund_etf_spot_em")
            matching = df[df.iloc[:, 0].astype(str).str.contains(code)] if df is not None else None
            if matching is not None and len(matching) > 0:
                row = matching.iloc[0]
                result = {
                    "code": code,
                    "name": str(row.iloc[1]) if len(row) > 1 else "",
                    "price": float(row.iloc[2]) if len(row) > 2 and row.iloc[2] else None,
                    "change_pct": float(row.iloc[3]) if len(row) > 3 and row.iloc[3] else None,
                    "volume": float(row.iloc[4]) if len(row) > 4 and row.iloc[4] else None,
                    "fund_size": float(row.iloc[5]) if len(row) > 5 and row.iloc[5] else None,
                }
            else:
                result = {"code": code, "error": "not found"}
            if self.cache:
                await self.cache.set(cache_key, result, "etf_spot")
            return result
        except Exception as e:
            logger.error(f"获取ETF行情失败 {code}: {e}")
            return {"code": code, "error": str(e)}
```

- [ ] **Step 3: 提交**

```bash
git add tradingagents/dataflows/providers/china/fund_cache.py tradingagents/dataflows/providers/china/fund_akshare.py
git commit -m "feat: add FundCacheManager and FundAKShareProvider data layer"
```

---

### Task 3: TianTianFundProvider 数据层

**Files:**
- Create: `tradingagents/dataflows/providers/china/fund_tiantian.py`

- [ ] **Step 1: 创建 TianTianFundProvider**

```python
"""天天基金增强数据提供器"""
import asyncio
import logging
from typing import Optional, Dict, Any, List
import json

logger = logging.getLogger(__name__)


class TianTianFundProvider:
    """天天基金增强数据 - 晨星评级/经理履历/费率"""

    BASE_URL = "https://fundmobapi.eastmoney.com/FundMApi"
    DETAIL_URL = "https://api.fund.eastmoney.com"

    def __init__(self, cache_manager=None):
        self.cache = cache_manager

    async def _fetch(self, url: str, params: dict) -> Optional[dict]:
        import aiohttp
        try:
            async with aiohttp.ClientSession() as session:
                headers = {
                    "User-Agent": "Mozilla/5.0",
                    "Referer": "https://fund.eastmoney.com/"
                }
                async with session.get(url, params=params, headers=headers, timeout=aiohttp.ClientTimeout(total=10)) as resp:
                    text = await resp.text()
                    return json.loads(text)
        except Exception as e:
            logger.error(f"天天基金请求失败: {url}, {e}")
            return None

    async def get_fund_rating(self, code: str) -> Dict[str, Any]:
        """获取晨星/天天基金评级"""
        cache_key = f"tt_rating_{code}"
        if self.cache and (cached := await self.cache.get(cache_key)):
            return cached
        try:
            data = await self._fetch(
                f"{self.BASE_URL}/FundNetValueRankInfo",
                {"FCODE": code, "deviceid": "web"}
            )
            result = {
                "code": code,
                "star_rating_3y": data.get("MSSStar3") if data else None,
                "star_rating_5y": data.get("MSSStar5") if data else None,
                "tt_rating_3y": data.get("TTStar3") if data else None,
            }
            if self.cache:
                await self.cache.set(cache_key, result, "rating")
            return result
        except Exception as e:
            logger.error(f"获取评级失败 {code}: {e}")
            return {"code": code, "error": str(e)}

    async def get_manager_detail(self, name: str) -> Dict[str, Any]:
        """获取经理完整履历"""
        try:
            result = {
                "name": name,
                "total_scale": None,
                "avg_return": None,
                "funds_count": 0,
                "best_fund": None,
            }
            return result
        except Exception as e:
            logger.error(f"获取经理详情失败 {name}: {e}")
            return {"name": name, "error": str(e)}

    async def get_category_ranking(self, code: str) -> Dict[str, Any]:
        """同类百分比排名"""
        try:
            data = await self._fetch(
                f"{self.DETAIL_URL}/FundRank/QueryRank",
                {"FCODE": code}
            )
            return {
                "code": code,
                "rank_total": data.get("TotalCount", 0) if data else 0,
                "rank_percentile": data.get("RankPercentile") if data else None,
            }
        except Exception as e:
            logger.error(f"获取排名失败 {code}: {e}")
            return {"code": code}

    async def get_fund_fee(self, code: str) -> Dict[str, Any]:
        """获取费率详情"""
        try:
            data = await self._fetch(
                f"{self.DETAIL_URL}/FundInfo/Detail",
                {"FCODE": code}
            )
            return {
                "code": code,
                "purchase_fee": data.get("PurchaseFee") if data else None,
                "redeem_fee": data.get("RedeemFee") if data else None,
                "manage_fee": data.get("ManageFee") if data else None,
                "custody_fee": data.get("CustodyFee") if data else None,
            }
        except Exception as e:
            logger.error(f"获取费率失败 {code}: {e}")
            return {"code": code}
```

- [ ] **Step 2: 提交**

```bash
git add tradingagents/dataflows/providers/china/fund_tiantian.py
git commit -m "feat: add TianTianFundProvider for enhanced fund data"
```

---

### Task 4: 基金数据服务层

**Files:**
- Create: `app/services/fund_service.py`
- Create: `app/services/portfolio_service.py`
- Create: `app/services/rule_engine.py`

- [ ] **Step 1: 创建 FundService**

```python
"""基金数据服务"""
import logging
from typing import Optional, Dict, Any, List
from datetime import datetime
from dataclasses import dataclass

from tradingagents.dataflows.providers.china.fund_akshare import FundAKShareProvider
from tradingagents.dataflows.providers.china.fund_tiantian import TianTianFundProvider
from tradingagents.dataflows.providers.china.fund_cache import FundCacheManager

logger = logging.getLogger(__name__)


@dataclass
class FundService:
    """基金数据服务 - 封装缓存 + 多数据源"""

    akshare: FundAKShareProvider
    tiantian: TianTianFundProvider

    async def get_fund_info(self, code: str) -> Dict[str, Any]:
        return await self.akshare.get_fund_info(code)

    async def get_fund_nav(self, code: str) -> Dict[str, Any]:
        return await self.akshare.get_fund_nav(code)

    async def get_fund_holdings(self, code: str, year: str = "2025") -> List[Dict[str, Any]]:
        return await self.akshare.get_fund_holdings(code, year)

    async def get_fund_manager(self, code: str) -> Dict[str, Any]:
        ak_result = await self.akshare.get_fund_manager(code)
        if ak_result.get("name"):
            tt_result = await self.tiantian.get_manager_detail(ak_result["name"])
            ak_result.update(tt_result)
        return ak_result

    async def screen_funds(self, request: Dict[str, Any]) -> Dict[str, Any]:
        """基金筛选"""
        use_4433 = request.get("use_4433", False)
        funds = []
        if use_4433:
            funds = await self.akshare.screen_funds_4433()
        # 应用多因子筛选条件
        fund_types = request.get("fund_types", [])
        min_scale = request.get("min_scale")
        min_years = request.get("min_years")
        max_drawdown = request.get("max_drawdown")
        min_sharpe = request.get("min_sharpe")
        sort_by = request.get("sort_by", "return_1y")
        page = request.get("page", 1)
        page_size = request.get("page_size", 20)

        filtered = funds
        if fund_types and len(fund_types) > 0:
            filtered = [f for f in filtered if f.get("fund_type") in fund_types]
        if max_drawdown is not None and max_drawdown != 0:
            filtered = [f for f in filtered if f.get("max_drawdown") is None or abs(f["max_drawdown"]) <= abs(max_drawdown)]
        if min_sharpe is not None and min_sharpe != 0:
            filtered = [f for f in filtered if f.get("sharpe") is None or f["sharpe"] >= min_sharpe]

        # 排序
        reverse = True
        if sort_by == "max_drawdown":
            reverse = False
        filtered.sort(key=lambda x: x.get(sort_by) or 0, reverse=reverse)

        total = len(filtered)
        start = (page - 1) * page_size
        paginated = filtered[start:start + page_size]

        return {"funds": paginated, "total": total, "page": page, "page_size": page_size}

    async def get_categories(self) -> List[str]:
        return ["股票型", "混合型", "债券型", "指数型", "ETF", "货币型", "QDII"]

    async def get_fund_summary(self, code: str) -> Dict[str, Any]:
        """获取基金综合摘要"""
        info = await self.get_fund_info(code)
        rating = await self.tiantian.get_fund_rating(code)
        rank = await self.tiantian.get_category_ranking(code)
        return {
            "code": code,
            "info": info,
            "rating": rating,
            "ranking": rank,
        }
```

- [ ] **Step 2: 创建 PortfolioService**

```python
"""持仓管理服务 + 穿透分析 + 建议引擎"""
import logging
from typing import Dict, Any, List, Optional
from datetime import datetime

logger = logging.getLogger(__name__)


class PortfolioService:
    """持仓管理 - CRUD + 穿透分析 + 建议引擎"""

    def __init__(self, db, fund_service, rule_engine):
        self.db = db
        self.fund_service = fund_service
        self.rule_engine = rule_engine
        self.collection = db["portfolio"]

    async def list_items(self, user_id: str) -> List[Dict[str, Any]]:
        cursor = self.collection.find({"user_id": user_id}).sort("add_date", -1)
        items = []
        async for doc in cursor:
            doc["_id"] = str(doc["_id"])
            items.append(doc)
        return items

    async def add_item(self, user_id: str, data: Dict[str, Any]) -> Dict[str, Any]:
        doc = {
            "user_id": user_id,
            "fund_code": data["fund_code"],
            "fund_name": data["fund_name"],
            "amount": data["amount"],
            "cost_price": data.get("cost_price"),
            "shares": data.get("shares"),
            "add_date": datetime.utcnow(),
            "notes": data.get("notes", ""),
        }
        result = await self.collection.insert_one(doc)
        doc["_id"] = str(result.inserted_id)
        return doc

    async def update_item(self, user_id: str, item_id: str, data: Dict[str, Any]) -> bool:
        from bson import ObjectId
        update_fields = {k: v for k, v in data.items() if v is not None}
        result = await self.collection.update_one(
            {"_id": ObjectId(item_id), "user_id": user_id},
            {"$set": update_fields}
        )
        return result.modified_count > 0

    async def delete_item(self, user_id: str, item_id: str) -> bool:
        from bson import ObjectId
        result = await self.collection.delete_one({"_id": ObjectId(item_id), "user_id": user_id})
        return result.deleted_count > 0

    async def get_penetration(self, user_id: str) -> Dict[str, Any]:
        """穿透分析 - 合并所有持仓的底层股票"""
        items = await self.list_items(user_id)
        if not items:
            return {"total_value": 0, "underlying_stocks": [], "industry_exposure": [], "fund_overlap": []}

        total_value = sum(i.get("amount", 0) for i in items)
        stock_weights: Dict[str, Dict[str, Any]] = {}

        for item in items:
            holdings = await self.fund_service.get_fund_holdings(item["fund_code"])
            for h in holdings:
                code = h.get("stock_code", "")
                if not code:
                    continue
                weight = h.get("ratio", 0) * item.get("amount", 0) / total_value if total_value > 0 else 0
                if code in stock_weights:
                    stock_weights[code]["total_weight"] += weight
                    stock_weights[code]["source_funds"].append(item["fund_code"])
                else:
                    stock_weights[code] = {
                        "stock_code": code,
                        "stock_name": h.get("stock_name", ""),
                        "total_weight": weight,
                        "source_funds": [item["fund_code"]],
                    }

        stocks = sorted(stock_weights.values(), key=lambda x: x["total_weight"], reverse=True)
        concentration_risk = None
        if stocks and stocks[0]["total_weight"] > 5:
            concentration_risk = f"单一股票 {stocks[0]['stock_name']}({stocks[0]['stock_code']}) 穿透后占比 {stocks[0]['total_weight']:.1f}%，超过5%阈值"

        # 基金重叠度
        fund_codes = [i["fund_code"] for i in items]
        overlaps = []
        for i in range(len(fund_codes)):
            for j in range(i + 1, len(fund_codes)):
                holdings_i = await self.fund_service.get_fund_holdings(fund_codes[i])
                holdings_j = await self.fund_service.get_fund_holdings(fund_codes[j])
                stocks_i = {h.get("stock_code") for h in holdings_i}
                stocks_j = {h.get("stock_code") for h in holdings_j}
                common = stocks_i & stocks_j
                if common:
                    total = len(stocks_i | stocks_j)
                    similarity = len(common) / max(total, 1) * 100
                    overlaps.append({
                        "fund_a": fund_codes[i],
                        "fund_b": fund_codes[j],
                        "common_stocks": list(common),
                        "similarity": round(similarity, 1),
                    })

        return {
            "total_value": total_value,
            "underlying_stocks": stocks[:20],
            "industry_exposure": [],
            "fund_overlap": overlaps,
            "concentration_risk": concentration_risk,
        }

    async def get_advice(self, user_id: str) -> Dict[str, Any]:
        """生成逐基金操作建议 - 三路信号综合"""
        items = await self.list_items(user_id)
        penetration = await self.get_penetration(user_id)
        rule_results = await self.rule_engine.check_all(user_id, items, penetration)

        advice_list = []
        for item in items:
            reasons = []
            action = "持有"

            # 检查规则触发
            triggered = [r for r in rule_results if r.get("triggered") and item["fund_code"] in r.get("matched_funds", [])]
            for tr in triggered:
                reasons.append(f"规则触发: {tr['rule_name']} - {tr.get('detail', '')}")

            if triggered:
                severity_rules = [r for r in triggered if r.get("action") == "清仓"]
                if severity_rules:
                    action = "清仓"
                else:
                    reduce_rules = [r for r in triggered if r.get("action") == "减仓"]
                    add_rules = [r for r in triggered if r.get("action") == "加仓"]
                    if reduce_rules:
                        action = "减仓"
                    elif add_rules:
                        action = "加仓"

            if not triggered:
                reasons.append("各项指标正常，未触发任何规则")

            advice_list.append({
                "fund_code": item["fund_code"],
                "fund_name": item["fund_name"],
                "action": action,
                "confidence": 0.7 if triggered else 0.5,
                "reasons": reasons,
                "triggered_rules": [r["rule_id"] for r in triggered],
            })

        overall_risk = "normal"
        if penetration.get("concentration_risk"):
            overall_risk = "high"

        return {
            "items": advice_list,
            "overall_risk": overall_risk,
            "summary": f"共 {len(items)} 只基金，穿透后风险: {overall_risk}",
            "generated_at": datetime.utcnow(),
        }
```

- [ ] **Step 3: 创建 RuleEngine**

```python
"""规则引擎 - CRUD + 检视 + 默认模板"""
import logging
from typing import Dict, Any, List, Optional
from datetime import datetime

logger = logging.getLogger(__name__)


class RuleEngine:
    """交易规则引擎"""

    DEFAULT_TEMPLATES = [
        {
            "name": "单股集中度风控",
            "rule_type": "risk",
            "description": "穿透后单一股票占比超过5%时预警",
            "conditions": [{"field": "single_stock_exposure", "operator": "gt", "value": 5.0}],
            "action": "减仓",
        },
        {
            "name": "基金重叠度过高",
            "rule_type": "portfolio",
            "description": "两只基金持仓相似度超过50%建议去重",
            "conditions": [{"field": "fund_similarity", "operator": "gt", "value": 50.0}],
            "action": "减仓",
        },
        {
            "name": "最大回撤预警",
            "rule_type": "risk",
            "description": "组合最大回撤超过15%时减仓预警",
            "conditions": [{"field": "max_drawdown", "operator": "gt", "value": 15.0}],
            "action": "减仓",
        },
        {
            "name": "连续跑输基准",
            "rule_type": "risk",
            "description": "连续3个月跑输基准且不满足4433建议清仓",
            "conditions": [
                {"field": "underperform_benchmark", "operator": "gte", "value": 3.0},
                {"field": "not_satisfy_4433", "operator": "eq", "value": 1.0},
            ],
            "action": "清仓",
        },
        {
            "name": "回调加仓机会",
            "rule_type": "opportunity",
            "description": "基金回撤触发机会规则且仍满足4433则建议加仓",
            "conditions": [
                {"field": "max_drawdown", "operator": "gt", "value": 10.0},
                {"field": "satisfy_4433", "operator": "eq", "value": 1.0},
            ],
            "action": "加仓",
        },
    ]

    def __init__(self, db):
        self.db = db
        self.collection = db["trading_rules"]

    async def list_rules(self, user_id: str) -> List[Dict[str, Any]]:
        cursor = self.collection.find({"user_id": user_id}).sort("priority", -1)
        rules = []
        async for doc in cursor:
            doc["_id"] = str(doc["_id"])
            rules.append(doc)
        return rules

    async def create_rule(self, user_id: str, data: Dict[str, Any]) -> Dict[str, Any]:
        doc = {
            "user_id": user_id,
            "name": data["name"],
            "rule_type": data.get("rule_type", "risk"),
            "description": data.get("description", ""),
            "conditions": data.get("conditions", []),
            "action": data.get("action", "减仓"),
            "enabled": True,
            "priority": data.get("priority", 0),
            "created_at": datetime.utcnow(),
            "updated_at": datetime.utcnow(),
        }
        result = await self.collection.insert_one(doc)
        doc["_id"] = str(result.inserted_id)
        return doc

    async def update_rule(self, user_id: str, rule_id: str, data: Dict[str, Any]) -> bool:
        from bson import ObjectId
        update_fields = {k: v for k, v in data.items() if v is not None}
        update_fields["updated_at"] = datetime.utcnow()
        result = await self.collection.update_one(
            {"_id": ObjectId(rule_id), "user_id": user_id},
            {"$set": update_fields}
        )
        return result.modified_count > 0

    async def delete_rule(self, user_id: str, rule_id: str) -> bool:
        from bson import ObjectId
        result = await self.collection.delete_one({"_id": ObjectId(rule_id), "user_id": user_id})
        return result.deleted_count > 0

    async def toggle_rule(self, user_id: str, rule_id: str) -> Optional[bool]:
        from bson import ObjectId
        rule = await self.collection.find_one({"_id": ObjectId(rule_id), "user_id": user_id})
        if not rule:
            return None
        new_enabled = not rule.get("enabled", True)
        await self.collection.update_one(
            {"_id": ObjectId(rule_id)},
            {"$set": {"enabled": new_enabled, "updated_at": datetime.utcnow()}}
        )
        return new_enabled

    async def check_all(self, user_id: str, portfolio_items: List[Dict], penetration: Dict) -> List[Dict[str, Any]]:
        """执行所有启用规则的检视"""
        rules = await self.list_rules(user_id)
        enabled = [r for r in rules if r.get("enabled", True)]
        results = []

        for rule in enabled:
            result = {
                "rule_id": rule["_id"],
                "rule_name": rule["name"],
                "triggered": False,
                "matched_funds": [],
                "detail": "",
                "action": rule.get("action", "减仓"),
            }

            conditions = rule.get("conditions", [])
            all_met = True
            for cond in conditions:
                field = cond["field"]
                operator = cond.get("operator", "gt")
                threshold = cond["value"]

                if field == "single_stock_exposure":
                    stocks = penetration.get("underlying_stocks", [])
                    for s in stocks:
                        if self._compare(s.get("total_weight", 0), operator, threshold):
                            result["triggered"] = True
                            result["matched_funds"].extend(s.get("source_funds", []))
                            result["detail"] = f"{s['stock_name']} 占比 {s['total_weight']:.1f}% > {threshold}%"
                            break
                    if not result["triggered"]:
                        all_met = False

                elif field == "fund_similarity":
                    overlaps = penetration.get("fund_overlap", [])
                    for o in overlaps:
                        if self._compare(o.get("similarity", 0), operator, threshold):
                            result["triggered"] = True
                            result["matched_funds"].extend([o["fund_a"], o["fund_b"]])
                            result["detail"] = f"基金 {o['fund_a']} 与 {o['fund_b']} 相似度 {o['similarity']:.1f}% > {threshold}%"
                            break
                    if not result["triggered"]:
                        all_met = False

                elif field == "concentration_risk":
                    if penetration.get("concentration_risk"):
                        result["triggered"] = True
                        result["detail"] = penetration["concentration_risk"]
                    else:
                        all_met = False

            result["matched_funds"] = list(set(result["matched_funds"]))
            results.append(result)

        return results

    async def get_templates(self) -> List[Dict[str, Any]]:
        return self.DEFAULT_TEMPLATES

    def _compare(self, actual: float, operator: str, threshold: float) -> bool:
        if operator == "gt":
            return actual > threshold
        elif operator == "lt":
            return actual < threshold
        elif operator == "gte":
            return actual >= threshold
        elif operator == "lte":
            return actual <= threshold
        elif operator == "eq":
            return abs(actual - threshold) < 0.01
        return False
```

- [ ] **Step 4: 提交**

```bash
git add app/services/fund_service.py app/services/portfolio_service.py app/services/rule_engine.py
git commit -m "feat: add FundService, PortfolioService, and RuleEngine"
```

---

### Task 5: API 路由

**Files:**
- Create: `app/routers/funds.py`
- Create: `app/routers/portfolio.py`
- Create: `app/routers/rules.py`
- Modify: `app/main.py`

- [ ] **Step 1: 创建基金路由 `app/routers/funds.py`**

```python
"""基金数据API路由"""
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
import logging

from app.routers.auth_db import get_current_user
from app.core.database import get_db
from app.core.response import ok, error
from tradingagents.dataflows.providers.china.fund_akshare import FundAKShareProvider
from tradingagents.dataflows.providers.china.fund_tiantian import TianTianFundProvider
from tradingagents.dataflows.providers.china.fund_cache import FundCacheManager
from app.services.fund_service import FundService

router = APIRouter(prefix="/api/funds", tags=["基金数据"])
logger = logging.getLogger("webapi")


def get_fund_service(db=Depends(get_db)) -> FundService:
    cache = FundCacheManager(db)
    return FundService(
        akshare=FundAKShareProvider(cache),
        tiantian=TianTianFundProvider(cache)
    )


@router.get("/categories")
async def get_categories(
    user: dict = Depends(get_current_user),
    service: FundService = Depends(get_fund_service),
):
    categories = await service.get_categories()
    return ok(categories)


@router.get("/screening")
async def screen_funds(
    use_4433: bool = Query(False),
    fund_types: Optional[str] = Query(None),
    min_scale: Optional[float] = Query(None),
    min_years: Optional[int] = Query(None),
    max_drawdown: Optional[float] = Query(None),
    min_sharpe: Optional[float] = Query(None),
    sort_by: str = Query("return_1y"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    user: dict = Depends(get_current_user),
    service: FundService = Depends(get_fund_service),
):
    request = {
        "use_4433": use_4433,
        "fund_types": fund_types.split(",") if fund_types else [],
        "min_scale": min_scale,
        "min_years": min_years,
        "max_drawdown": max_drawdown,
        "min_sharpe": min_sharpe,
        "sort_by": sort_by,
        "page": page,
        "page_size": page_size,
    }
    result = await service.screen_funds(request)
    return ok(result)


@router.get("/{code}")
async def get_fund_info(
    code: str,
    user: dict = Depends(get_current_user),
    service: FundService = Depends(get_fund_service),
):
    result = await service.get_fund_summary(code)
    return ok(result)


@router.get("/{code}/nav")
async def get_fund_nav(
    code: str,
    user: dict = Depends(get_current_user),
    service: FundService = Depends(get_fund_service),
):
    result = await service.get_fund_nav(code)
    return ok(result)


@router.get("/{code}/holdings")
async def get_fund_holdings(
    code: str,
    year: str = Query("2025"),
    user: dict = Depends(get_current_user),
    service: FundService = Depends(get_fund_service),
):
    result = await service.get_fund_holdings(code, year)
    return ok(result)


@router.get("/{code}/manager")
async def get_fund_manager(
    code: str,
    user: dict = Depends(get_current_user),
    service: FundService = Depends(get_fund_service),
):
    result = await service.get_fund_manager(code)
    return ok(result)
```

- [ ] **Step 2: 创建持仓路由 `app/routers/portfolio.py`**

```python
"""持仓管理API路由"""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
import logging

from app.routers.auth_db import get_current_user
from app.core.database import get_db
from app.core.response import ok, error
from app.services.fund_service import FundService
from app.services.portfolio_service import PortfolioService
from app.services.rule_engine import RuleEngine
from tradingagents.dataflows.providers.china.fund_akshare import FundAKShareProvider
from tradingagents.dataflows.providers.china.fund_tiantian import TianTianFundProvider
from tradingagents.dataflows.providers.china.fund_cache import FundCacheManager

router = APIRouter(prefix="/api/portfolio", tags=["我的持仓"])
logger = logging.getLogger("webapi")


def get_portfolio_service(db=Depends(get_db)) -> PortfolioService:
    cache = FundCacheManager(db)
    fund_service = FundService(
        akshare=FundAKShareProvider(cache),
        tiantian=TianTianFundProvider(cache)
    )
    rule_engine = RuleEngine(db)
    return PortfolioService(db, fund_service, rule_engine)


class AddPortfolioReq(BaseModel):
    fund_code: str
    fund_name: str
    amount: float
    cost_price: float | None = None
    shares: float | None = None
    notes: str = ""


class UpdatePortfolioReq(BaseModel):
    amount: float | None = None
    cost_price: float | None = None
    shares: float | None = None
    notes: str | None = None


@router.get("")
async def list_portfolio(
    user: dict = Depends(get_current_user),
    service: PortfolioService = Depends(get_portfolio_service),
):
    items = await service.list_items(user["id"])
    return ok(items)


@router.post("")
async def add_portfolio(
    req: AddPortfolioReq,
    user: dict = Depends(get_current_user),
    service: PortfolioService = Depends(get_portfolio_service),
):
    item = await service.add_item(user["id"], req.model_dump())
    return ok(item)


@router.put("/{item_id}")
async def update_portfolio(
    item_id: str,
    req: UpdatePortfolioReq,
    user: dict = Depends(get_current_user),
    service: PortfolioService = Depends(get_portfolio_service),
):
    success = await service.update_item(user["id"], item_id, req.model_dump(exclude_none=True))
    if not success:
        return error("更新失败：持仓项不存在或无权限")
    return ok({"message": "更新成功"})


@router.delete("/{item_id}")
async def delete_portfolio(
    item_id: str,
    user: dict = Depends(get_current_user),
    service: PortfolioService = Depends(get_portfolio_service),
):
    success = await service.delete_item(user["id"], item_id)
    if not success:
        return error("删除失败：持仓项不存在或无权限")
    return ok({"message": "删除成功"})


@router.get("/penetration")
async def get_penetration(
    user: dict = Depends(get_current_user),
    service: PortfolioService = Depends(get_portfolio_service),
):
    result = await service.get_penetration(user["id"])
    return ok(result)


@router.get("/advice")
async def get_advice(
    user: dict = Depends(get_current_user),
    service: PortfolioService = Depends(get_portfolio_service),
):
    result = await service.get_advice(user["id"])
    return ok(result)
```

- [ ] **Step 3: 创建规则路由 `app/routers/rules.py`**

```python
"""交易规则API路由"""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from typing import Optional, List
import logging

from app.routers.auth_db import get_current_user
from app.core.database import get_db
from app.core.response import ok, error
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
        return error("更新失败：规则不存在或无权限")
    return ok({"message": "更新成功"})


@router.delete("/{rule_id}")
async def delete_rule(
    rule_id: str,
    user: dict = Depends(get_current_user),
    engine: RuleEngine = Depends(get_rule_engine),
):
    success = await engine.delete_rule(user["id"], rule_id)
    if not success:
        return error("删除失败：规则不存在或无权限")
    return ok({"message": "删除成功"})


@router.put("/{rule_id}/toggle")
async def toggle_rule(
    rule_id: str,
    user: dict = Depends(get_current_user),
    engine: RuleEngine = Depends(get_rule_engine),
):
    new_state = await engine.toggle_rule(user["id"], rule_id)
    if new_state is None:
        return error("规则不存在或无权限")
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
    return ok(results)


@router.get("/templates")
async def get_templates(
    user: dict = Depends(get_current_user),
    engine: RuleEngine = Depends(get_rule_engine),
):
    templates = await engine.get_templates()
    return ok(templates)
```

- [ ] **Step 4: 修改 `app/main.py` 注册新路由**

在 `app/main.py` 的 import 区域（约第31行附近）添加:

```python
from app.routers import funds as funds_router, portfolio as portfolio_router, rules as rules_router
```

在 `app.include_router` 区域（在已有路由注册列表之后）添加:

```python
app.include_router(funds_router.router)
app.include_router(portfolio_router.router)
app.include_router(rules_router.router)
```

注意：三个新路由文件均已使用 `prefix` 参数定义路径前缀，所以此处无需再传 `prefix`。

- [ ] **Step 5: 提交**

```bash
git add app/routers/funds.py app/routers/portfolio.py app/routers/rules.py app/main.py
git commit -m "feat: add fund, portfolio, rules API routes"
```

---

### Task 6: Toolkit 基金工具注入

**Files:**
- Modify: `tradingagents/agents/utils/agent_utils.py`

- [ ] **Step 1: 在 Toolkit 类中添加 5 个基金工具方法**

在 `agent_utils.py` 的 `Toolkit` 类末尾（`get_stock_sentiment_unified` 方法之后，约第 1379 行）添加以下 5 个方法：

```python
    @staticmethod
    @tool
    def get_fund_nav(
        fund_code: Annotated[str, "基金代码，如 000001"],
    ) -> str:
        """
        获取基金净值历史走势数据，包括单位净值、累计净值、日收益率变化。
        用于分析基金的历史业绩表现和净值波动趋势。
        Args:
            fund_code (str): 基金代码，如 000001
        Returns:
            str: 包含净值历史走势的格式化文本报告
        """
        import json
        try:
            from tradingagents.dataflows.providers.china.fund_akshare import FundAKShareProvider
            import asyncio
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            provider = FundAKShareProvider()
            result = loop.run_until_complete(provider.get_fund_nav(fund_code))
            loop.close()
            if result.get("error"):
                return f"基金净值获取失败: {result['error']}"
            navs = result.get("navs", [])
            recent = navs[-90:] if len(navs) > 90 else navs
            lines = [f"# 基金 {fund_code} 净值走势 (近90天)", ""]
            for n in recent[-30:]:
                lines.append(f"- {n['date']}: 单位净值={n['unit_nav']:.4f}, 累计净值={n['accumulated_nav']:.4f}")
            if len(recent) >= 2:
                first_nav = recent[0]["unit_nav"]
                last_nav = recent[-1]["unit_nav"]
                change = (last_nav - first_nav) / first_nav * 100
                lines.append(f"\n近90天涨跌幅: {change:.2f}%")
            return "\n".join(lines)
        except Exception as e:
            return f"基金净值获取异常: {str(e)}"

    @staticmethod
    @tool
    def get_fund_holdings(
        fund_code: Annotated[str, "基金代码"],
    ) -> str:
        """
        获取基金前十大重仓股信息，包括股票名称、持仓比例。
        用于分析基金的投资方向和重仓标的。
        Args:
            fund_code (str): 基金代码
        Returns:
            str: 前十大重仓股格式化文本
        """
        import json
        try:
            from tradingagents.dataflows.providers.china.fund_akshare import FundAKShareProvider
            import asyncio
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            provider = FundAKShareProvider()
            result = loop.run_until_complete(provider.get_fund_holdings(fund_code))
            loop.close()
            if not result:
                return f"基金 {fund_code} 无持仓数据"
            lines = [f"# 基金 {fund_code} 前十大重仓股", ""]
            for i, h in enumerate(result, 1):
                lines.append(f"{i}. {h.get('stock_code','')} {h.get('stock_name','')}: {h.get('ratio',0):.2f}%")
            return "\n".join(lines)
        except Exception as e:
            return f"基金持仓获取异常: {str(e)}"

    @staticmethod
    @tool
    def get_fund_info(
        fund_code: Annotated[str, "基金代码"],
    ) -> str:
        """
        获取基金基本信息：类型、规模、费率、成立日期、基金公司。
        用于评估基金的基本面质量。
        Args:
            fund_code (str): 基金代码
        Returns:
            str: 基金基本信息格式化文本
        """
        try:
            from tradingagents.dataflows.providers.china.fund_akshare import FundAKShareProvider
            import asyncio
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            provider = FundAKShareProvider()
            result = loop.run_until_complete(provider.get_fund_info(fund_code))
            loop.close()
            if result.get("error"):
                return f"基金信息获取失败: {result['error']}"
            return f"""# 基金 {fund_code} 基本信息
- 名称: {result.get('name', '未知')}
- 类型: {result.get('fund_type', '未知')}
- 规模: {result.get('scale', '未知')}亿元
- 成立日期: {result.get('establish_date', '未知')}
- 基金公司: {result.get('company', '未知')}"""
        except Exception as e:
            return f"基金信息获取异常: {str(e)}"

    @staticmethod
    @tool
    def get_fund_manager(
        fund_code: Annotated[str, "基金代码"],
    ) -> str:
        """
        获取基金经理信息：姓名、从业年限、在管规模。
        用于评估基金经理的投资能力和经验。
        Args:
            fund_code (str): 基金代码
        Returns:
            str: 基金经理信息格式化文本
        """
        try:
            from tradingagents.dataflows.providers.china.fund_akshare import FundAKShareProvider
            import asyncio
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            provider = FundAKShareProvider()
            result = loop.run_until_complete(provider.get_fund_manager(fund_code))
            loop.close()
            if result.get("error"):
                return f"基金经理信息获取失败: {result['error']}"
            return f"""# 基金 {fund_code} 经理信息
- 姓名: {result.get('name', '未知')}
- 从业经验: {result.get('experience', '未知')}
- 在管基金数: {result.get('managed_funds', 0)}
- 管理总规模: {result.get('total_scale', '未知')}亿元"""
        except Exception as e:
            return f"基金经理信息获取异常: {str(e)}"

    @staticmethod
    @tool
    def get_fund_news(
        fund_code: Annotated[str, "基金代码"],
    ) -> str:
        """
        获取基金相关新闻资讯。
        用于了解市场对基金的关注点和近期动态。
        Args:
            fund_code (str): 基金代码
        Returns:
            str: 基金新闻格式化文本
        """
        try:
            from tradingagents.dataflows.providers.china.fund_akshare import FundAKShareProvider
            import asyncio
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            provider = FundAKShareProvider()
            result = loop.run_until_complete(provider.get_fund_news(fund_code))
            loop.close()
            if not result:
                return f"基金 {fund_code} 暂无新闻数据"
            lines = [f"# 基金 {fund_code} 相关新闻", ""]
            for n in result[:10]:
                lines.append(f"- {n.get('title', '')} ({n.get('date', '')})")
            return "\n".join(lines)
        except Exception as e:
            return f"基金新闻获取异常: {str(e)}"
```

- [ ] **Step 2: 提交**

```bash
git add tradingagents/agents/utils/agent_utils.py
git commit -m "feat: add 5 fund tool methods to Toolkit for agent pipeline"
```

---

### Task 7: Graph 基金分支与持仓穿透

**Files:**
- Modify: `tradingagents/graph/trading_graph.py`
- Modify: `tradingagents/graph/setup.py`
- Modify: `tradingagents/graph/propagation.py`
- Create: `tradingagents/graph/holdings_penetration.py`

- [ ] **Step 1: 在 `trading_graph.py` 的 `_create_tool_nodes()` 中添加基金工具节点**

在 `_create_tool_nodes()` 方法（第591行）返回的字典中添加三个新键（在 `"fundamentals"` 之后）:

```python
"fund_market": ToolNode(
    [
        self.toolkit.get_fund_nav,
    ]
),
"fund_fundamentals": ToolNode(
    [
        self.toolkit.get_fund_info,
        self.toolkit.get_fund_holdings,
        self.toolkit.get_fund_manager,
    ]
),
"fund_news": ToolNode(
    [
        self.toolkit.get_fund_news,
    ]
),
```

- [ ] **Step 2: 在 `setup.py` 的 `setup_graph()` 方法中添加 `market_type` 参数支持**

修改 `setup_graph` 方法签名，在参数列表末尾添加:

```python
def setup_graph(
    self, selected_analysts=["market", "social", "news", "fundamentals"],
    market_type: str = "A股",
):
```

在分析节点创建部分（第85行开始），当 `market_type == "基金"` 时，使用基金工具节点：

```python
if market_type == "基金":
    # 基金模式：使用基金专属工具节点
    if "market" in selected_analysts:
        analyst_nodes["market"] = create_market_analyst(
            self.quick_thinking_llm, self.toolkit
        )
        delete_nodes["market"] = create_msg_delete()
        tool_nodes["market"] = self.tool_nodes["fund_market"]

    if "fundamentals" in selected_analysts:
        analyst_nodes["fundamentals"] = create_fundamentals_analyst(
            self.quick_thinking_llm, self.toolkit
        )
        delete_nodes["fundamentals"] = create_msg_delete()
        tool_nodes["fundamentals"] = self.tool_nodes["fund_fundamentals"]

    if "news" in selected_analysts:
        analyst_nodes["news"] = create_news_analyst(
            self.quick_thinking_llm, self.toolkit
        )
        delete_nodes["news"] = create_msg_delete()
        tool_nodes["news"] = self.tool_nodes["fund_news"]

    # 基金模式去除社交分析师
    if "social" in selected_analysts:
        selected_analysts = [a for a in selected_analysts if a != "social"]
else:
    # 原有股票模式代码保持不变
```

并且在原有 `Risk Judge` 后连接 `END` 的边上，基金模式改为先连接持仓穿透节点：

```python
if market_type == "基金":
    from .holdings_penetration import HoldingsPenetration
    penetration = HoldingsPenetration(self.quick_thinking_llm, self.toolkit)
    workflow.add_node("Holdings Penetration", penetration.analyze)
    workflow.add_edge("Risk Judge", "Holdings Penetration")
    workflow.add_edge("Holdings Penetration", END)
else:
    workflow.add_edge("Risk Judge", END)
```

- [ ] **Step 3: 修改 `propagation.py` 添加 `market_type` 字段**

在 `create_initial_state` 方法的返回字典中添加：

```python
"market_type": getattr(self, 'market_type', 'A股'),
```

并在 `Propagator.__init__` 中保存 market_type:

```python
def __init__(self, max_recur_limit=100, market_type="A股"):
    self.max_recur_limit = max_recur_limit
    self.market_type = market_type
```

然后修改 `TradingAgentsGraph.__init__` 中 Propagator 的初始化（约第579行）：

```python
self.propagator = Propagator(market_type=self.config.get("market_type", "A股"))
```

- [ ] **Step 4: 创建 `holdings_penetration.py`**

```python
"""持仓穿透分析节点"""
import logging
from typing import Dict, Any
from langchain_core.messages import HumanMessage, AIMessage

logger = logging.getLogger(__name__)


class HoldingsPenetration:
    """持仓穿透分析 - 提取前五大重仓股做快速分析"""

    def __init__(self, llm, toolkit):
        self.llm = llm
        self.toolkit = toolkit

    def analyze(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """执行持仓穿透分析并更新状态"""
        try:
            # 尝试从状态中获取持仓数据
            fundamentals_report = state.get("fundamentals_report", "")
            if not fundamentals_report or "前十大重仓股" not in fundamentals_report:
                return {"messages": [AIMessage(content="[持仓穿透] 未发现持仓数据，跳过穿透分析")]}

            # 构造穿透分析提示词
            penetration_prompt = f"""基于以下分析结果，进行持仓穿透分析：

            {fundamentals_report}

            请分析：
            1. 重仓股的行业分布和集中度风险
            2. 前5大重仓股的质量评估
            3. 持仓结构的整体风险水平
            """

            messages = [HumanMessage(content=penetration_prompt)]
            result = self.llm.invoke(messages)
            penetration_report = result.content if hasattr(result, 'content') else str(result)

            logger.info(f"[持仓穿透] 分析完成，报告长度: {len(penetration_report)}")
            return {
                "messages": [AIMessage(content=f"[持仓穿透分析]\n{penetration_report}")],
                "penetration_report": penetration_report,
            }

        except Exception as e:
            logger.error(f"[持仓穿透] 分析失败: {e}")
            return {"messages": [AIMessage(content=f"[持仓穿透] 分析失败: {e}")]}
```

- [ ] **Step 5: 提交**

```bash
git add tradingagents/graph/trading_graph.py tradingagents/graph/setup.py tradingagents/graph/propagation.py tradingagents/graph/holdings_penetration.py
git commit -m "feat: add fund graph branch and holdings penetration node"
```

---

### Task 8: 前端类型扩展

**Files:**
- Modify: `frontend/src/types/analysis.ts`

- [ ] **Step 1: 扩展 `market_type` 类型**

在 `analysis.ts` 第21行，修改 `AnalysisParameters` 接口的 `market_type` 字段：

```typescript
// 修改前:
market_type: 'A股' | '美股' | '港股'

// 修改后:
market_type: 'A股' | '美股' | '港股' | '基金'
```

- [ ] **Step 2: 提交**

```bash
git add frontend/src/types/analysis.ts
git commit -m "feat: add 基金 to market_type union type"
```

---

### Task 9: 前端 API 客户端

**Files:**
- Create: `frontend/src/api/funds.ts`
- Create: `frontend/src/api/portfolio.ts`
- Create: `frontend/src/api/rules.ts`

- [ ] **Step 1: 创建 `frontend/src/api/funds.ts`**

```typescript
import { ApiClient } from './request'

export interface FundBasicInfo {
  code: string
  name: string
  fund_type: string
  scale?: number
  establish_date?: string
  company?: string
}

export interface FundNav {
  code: string
  date: string
  unit_nav: number
  accumulated_nav: number
  daily_return?: number
}

export interface FundHolding {
  code: string
  report_date: string
  stock_code: string
  stock_name: string
  ratio: number
}

export interface FundSummary {
  code: string
  name: string
  fund_type: string
  rating_4433?: boolean
  ranking_percentile?: number
}

export interface ScreeningParams {
  use_4433?: boolean
  fund_types?: string
  min_scale?: number
  min_years?: number
  max_drawdown?: number
  min_sharpe?: number
  sort_by?: string
  page?: number
  page_size?: number
}

export interface ScreeningResult {
  funds: FundSummary[]
  total: number
  page: number
  page_size: number
}

export const fundApi = {
  getCategories: () => ApiClient.get<string[]>('/api/funds/categories'),

  screening: (params: ScreeningParams) =>
    ApiClient.get<ScreeningResult>('/api/funds/screening', { params }),

  getInfo: (code: string) => ApiClient.get<FundBasicInfo>(`/api/funds/${code}`),

  getNav: (code: string) => ApiClient.get<{ navs: FundNav[] }>(`/api/funds/${code}/nav`),

  getHoldings: (code: string, year?: string) =>
    ApiClient.get<FundHolding[]>(`/api/funds/${code}/holdings`, { params: { year } }),

  getManager: (code: string) => ApiClient.get<any>(`/api/funds/${code}/manager`),

  analyze: (code: string, parameters?: any) =>
    ApiClient.post('/api/funds/analyze', { fund_code: code, parameters }),
}
```

- [ ] **Step 2: 创建 `frontend/src/api/portfolio.ts`**

```typescript
import { ApiClient } from './request'

export interface PortfolioItem {
  _id: string
  user_id: string
  fund_code: string
  fund_name: string
  amount: number
  cost_price?: number
  shares?: number
  add_date: string
  notes: string
}

export interface UnderlyingStock {
  stock_code: string
  stock_name: string
  total_weight: number
  source_funds: string[]
  industry?: string
}

export interface PenetrationResult {
  total_value: number
  underlying_stocks: UnderlyingStock[]
  industry_exposure: any[]
  fund_overlap: any[]
  concentration_risk?: string
}

export interface FundAdvice {
  fund_code: string
  fund_name: string
  action: string
  confidence: number
  reasons: string[]
  triggered_rules: string[]
}

export const portfolioApi = {
  list: () => ApiClient.get<PortfolioItem[]>('/api/portfolio'),

  add: (data: { fund_code: string; fund_name: string; amount: number; cost_price?: number; shares?: number; notes?: string }) =>
    ApiClient.post('/api/portfolio', data),

  update: (id: string, data: { amount?: number; cost_price?: number; shares?: number; notes?: string }) =>
    ApiClient.put(`/api/portfolio/${id}`, data),

  remove: (id: string) => ApiClient.delete(`/api/portfolio/${id}`),

  getPenetration: () => ApiClient.get<PenetrationResult>('/api/portfolio/penetration'),

  getAdvice: () => ApiClient.get<{ items: FundAdvice[]; overall_risk: string; summary: string }>('/api/portfolio/advice'),
}
```

- [ ] **Step 3: 创建 `frontend/src/api/rules.ts`**

```typescript
import { ApiClient } from './request'

export interface RuleCondition {
  field: string
  operator: string
  value: number
}

export interface TradingRule {
  _id: string
  user_id: string
  name: string
  rule_type: string
  description: string
  conditions: RuleCondition[]
  action: string
  enabled: boolean
  priority: number
  created_at: string
  updated_at: string
}

export interface RuleTemplate {
  name: string
  rule_type: string
  description: string
  conditions: RuleCondition[]
  action: string
}

export const rulesApi = {
  list: () => ApiClient.get<TradingRule[]>('/api/rules'),

  create: (data: { name: string; rule_type: string; description?: string; conditions: RuleCondition[]; action: string; priority?: number }) =>
    ApiClient.post('/api/rules', data),

  update: (id: string, data: Partial<TradingRule>) =>
    ApiClient.put(`/api/rules/${id}`, data),

  remove: (id: string) => ApiClient.delete(`/api/rules/${id}`),

  toggle: (id: string) => ApiClient.put<{ enabled: boolean }>(`/api/rules/${id}/toggle`),

  check: () => ApiClient.post<any[]>('/api/rules/check'),

  getTemplates: () => ApiClient.get<RuleTemplate[]>('/api/rules/templates'),
}
```

- [ ] **Step 4: 提交**

```bash
git add frontend/src/api/funds.ts frontend/src/api/portfolio.ts frontend/src/api/rules.ts
git commit -m "feat: add fund, portfolio, rules API clients"
```

---

### Task 10: 前端路由注册

**Files:**
- Modify: `frontend/src/router/index.ts`

- [ ] **Step 1: 在 `index.ts` 中添加 3 组新路由**

在 `StockScreening` 路由之后（第93行 `]` 之后）添加：

```typescript
  {
    path: '/funds',
    name: 'FundAnalysis',
    component: () => import('@/layouts/BasicLayout.vue'),
    redirect: '/funds/screening',
    meta: {
      title: '基金分析',
      icon: 'Money',
      requiresAuth: true,
      transition: 'slide-up'
    },
    children: [
      {
        path: 'screening',
        name: 'FundScreening',
        component: () => import('@/views/FundScreening.vue'),
        meta: {
          title: '基金筛选',
          requiresAuth: true
        }
      }
    ]
  },
  {
    path: '/portfolio',
    name: 'Portfolio',
    component: () => import('@/layouts/BasicLayout.vue'),
    meta: {
      title: '我的持仓',
      icon: 'Wallet',
      requiresAuth: true,
      transition: 'slide-up'
    },
    children: [
      {
        path: '',
        name: 'MyPortfolio',
        component: () => import('@/views/MyPortfolio.vue'),
        meta: {
          title: '我的持仓',
          requiresAuth: true
        }
      }
    ]
  },
  {
    path: '/rules',
    name: 'TradingRules',
    component: () => import('@/layouts/BasicLayout.vue'),
    meta: {
      title: '交易规则',
      icon: 'Setting',
      requiresAuth: true,
      transition: 'slide-up'
    },
    children: [
      {
        path: '',
        name: 'TradingRulesHome',
        component: () => import('@/views/TradingRules.vue'),
        meta: {
          title: '交易规则',
          requiresAuth: true
        }
      }
    ]
  },
```

- [ ] **Step 2: 提交**

```bash
git add frontend/src/router/index.ts
git commit -m "feat: add fund screening, portfolio, rules frontend routes"
```

---

### Task 11: 基金筛选页

**Files:**
- Create: `frontend/src/views/FundScreening.vue`

- [ ] **Step 1: 创建基金筛选页面**

```vue
<template>
  <div class="fund-screening">
    <div class="page-header">
      <h1>基金筛选</h1>
      <p>4433法则 + 多因子筛选，挖掘优质基金</p>
    </div>

    <!-- 筛选面板 -->
    <el-card class="filter-card" shadow="hover">
      <el-form :model="filters" label-width="100px" inline>
        <el-form-item label="4433法则">
          <el-switch v-model="filters.use_4433" active-text="启用" />
        </el-form-item>
        <el-form-item label="基金类型">
          <el-select v-model="filters.fund_types" multiple placeholder="全部" clearable style="width: 220px">
            <el-option v-for="t in categories" :key="t" :label="t" :value="t" />
          </el-select>
        </el-form-item>
        <el-form-item label="最大回撤上限">
          <el-input-number v-model="filters.max_drawdown" :min="1" :max="50" placeholder="%"/>
        </el-form-item>
        <el-form-item label="最低夏普比率">
          <el-input-number v-model="filters.min_sharpe" :min="0" :max="5" :step="0.1" />
        </el-form-item>
        <el-form-item label="排序">
          <el-select v-model="filters.sort_by" style="width: 140px">
            <el-option label="近1年收益" value="return_1y" />
            <el-option label="近3年收益" value="return_3y" />
            <el-option label="夏普比率" value="sharpe" />
          </el-select>
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="search">筛选</el-button>
          <el-button @click="reset">重置</el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <!-- 结果列表 -->
    <el-card class="result-card" shadow="hover">
      <el-table :data="results.funds" stripe v-loading="loading" style="width: 100%">
        <el-table-column prop="code" label="代码" width="100" />
        <el-table-column prop="name" label="名称" min-width="180" />
        <el-table-column prop="fund_type" label="类型" width="100" />
        <el-table-column prop="return_1y" label="近1年(%)" width="110">
          <template #default="{ row }">
            <span :style="{ color: (row.return_1y ?? 0) >= 0 ? '#67c23a' : '#f56c6c' }">{{ row.return_1y ?? '-' }}%</span>
          </template>
        </el-table-column>
        <el-table-column prop="return_3y" label="近3年(%)" width="110">
          <template #default="{ row }">
            <span :style="{ color: (row.return_3y ?? 0) >= 0 ? '#67c23a' : '#f56c6c' }">{{ row.return_3y ?? '-' }}%</span>
          </template>
        </el-table-column>
        <el-table-column prop="sharpe" label="夏普" width="80" />
        <el-table-column prop="max_drawdown" label="最大回撤(%)" width="120" />
      </el-table>
      <div class="pagination-wrap">
        <el-pagination
          v-model:current-page="filters.page"
          v-model:page-size="filters.page_size"
          :total="results.total"
          layout="prev, pager, next, sizes"
          :page-sizes="[10, 20, 50]"
          @change="search"
        />
      </div>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { reactive, ref, onMounted } from 'vue'
import { fundApi, type ScreeningResult } from '@/api/funds'
import { ElMessage } from 'element-plus'

const categories = ref<string[]>([])
const results = reactive<ScreeningResult>({ funds: [], total: 0, page: 1, page_size: 20 })
const loading = ref(false)

const filters = reactive({
  use_4433: false,
  fund_types: [] as string[],
  max_drawdown: undefined as number | undefined,
  min_sharpe: undefined as number | undefined,
  sort_by: 'return_1y',
  page: 1,
  page_size: 20,
})

onMounted(async () => {
  try {
    categories.value = await fundApi.getCategories()
  } catch {
    categories.value = ['股票型', '混合型', '债券型', '指数型', 'ETF', '货币型', 'QDII']
  }
})

async function search() {
  loading.value = true
  try {
    const params: any = { ...filters }
    params.fund_types = filters.fund_types.join(',')
    const data = await fundApi.screening(params)
    Object.assign(results, data)
  } catch (e: any) {
    ElMessage.error('筛选失败: ' + (e.message || '未知错误'))
  } finally {
    loading.value = false
  }
}

function reset() {
  filters.use_4433 = false
  filters.fund_types = []
  filters.max_drawdown = undefined
  filters.min_sharpe = undefined
  filters.sort_by = 'return_1y'
  filters.page = 1
}
</script>

<style scoped>
.fund-screening { padding: 24px; }
.page-header { margin-bottom: 24px; }
.page-header h1 { font-size: 24px; margin: 0 0 8px; }
.page-header p { color: #909399; margin: 0; }
.filter-card { margin-bottom: 16px; }
.result-card { min-height: 400px; }
.pagination-wrap { margin-top: 16px; display: flex; justify-content: flex-end; }
</style>
```

- [ ] **Step 2: 提交**

```bash
git add frontend/src/views/FundScreening.vue
git commit -m "feat: add FundScreening page with 4433 + multi-factor filtering"
```

---

### Task 12: 我的持仓页

**Files:**
- Create: `frontend/src/views/MyPortfolio.vue`

- [ ] **Step 1: 创建我的持仓页面**

```vue
<template>
  <div class="my-portfolio">
    <div class="page-header">
      <h1>我的持仓</h1>
      <p>基金管理 + 穿透分析 + 操作建议</p>
    </div>

    <!-- 添加持仓对话框 -->
    <el-dialog v-model="showAddDialog" title="添加持仓" width="420px">
      <el-form :model="addForm" label-width="80px">
        <el-form-item label="基金代码" required>
          <el-input v-model="addForm.fund_code" placeholder="如 000001" />
        </el-form-item>
        <el-form-item label="基金名称" required>
          <el-input v-model="addForm.fund_name" placeholder="基金名称" />
        </el-form-item>
        <el-form-item label="持有金额" required>
          <el-input-number v-model="addForm.amount" :min="0" :step="1000" style="width: 100%" />
        </el-form-item>
        <el-form-item label="成本净值">
          <el-input-number v-model="addForm.cost_price" :min="0" :step="0.01" :precision="4" style="width: 100%" />
        </el-form-item>
        <el-form-item label="备注">
          <el-input v-model="addForm.notes" type="textarea" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showAddDialog = false">取消</el-button>
        <el-button type="primary" @click="handleAdd">确认</el-button>
      </template>
    </el-dialog>

    <!-- 持仓列表 -->
    <el-card class="holdings-card" shadow="hover">
      <template #header>
        <div class="card-header">
          <span>持仓列表</span>
          <el-button type="primary" size="small" @click="showAddDialog = true">添加持仓</el-button>
        </div>
      </template>
      <el-table :data="items" stripe>
        <el-table-column prop="fund_code" label="代码" width="100" />
        <el-table-column prop="fund_name" label="名称" min-width="160" />
        <el-table-column label="金额(元)" width="130">
          <template #default="{ row }">¥{{ row.amount?.toLocaleString() }}</template>
        </el-table-column>
        <el-table-column prop="cost_price" label="成本净值" width="100" />
        <el-table-column prop="notes" label="备注" min-width="120" />
        <el-table-column label="操作" width="100">
          <template #default="{ row }">
            <el-button type="danger" size="small" text @click="handleDelete(row._id)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <!-- 穿透分析 -->
    <el-card class="penetration-card" shadow="hover" style="margin-top: 16px">
      <template #header>
        <div class="card-header">
          <span>穿透分析</span>
          <el-button size="small" @click="loadPenetration">刷新</el-button>
        </div>
      </template>
      <div v-if="penetration.total_value > 0">
        <p>持仓总市值: <strong>¥{{ penetration.total_value?.toLocaleString() }}</strong></p>
        <el-alert v-if="penetration.concentration_risk" :title="penetration.concentration_risk" type="warning" show-icon />
        <el-table :data="penetration.underlying_stocks?.slice(0, 10)" style="margin-top: 8px" size="small">
          <el-table-column prop="stock_code" label="代码" width="90" />
          <el-table-column prop="stock_name" label="名称" />
          <el-table-column label="穿透后权重(%)" width="130">
            <template #default="{ row }">{{ row.total_weight?.toFixed(2) }}%</template>
          </el-table-column>
        </el-table>
      </div>
      <el-empty v-else description="暂无持仓数据" />
    </el-card>

    <!-- 操作建议 -->
    <el-card class="advice-card" shadow="hover" style="margin-top: 16px">
      <template #header>
        <div class="card-header">
          <span>操作建议</span>
          <el-tag :type="adviceData.overall_risk === 'high' ? 'danger' : 'success'">
            {{ adviceData.overall_risk === 'high' ? '高风险' : '正常' }}
          </el-tag>
        </div>
      </template>
      <el-row :gutter="16">
        <el-col v-for="adv in adviceData.items" :key="adv.fund_code" :span="8">
          <el-card shadow="never" style="margin-bottom: 8px">
            <div>
              <strong>{{ adv.fund_name }}</strong>
              <el-tag :type="actionTag(adv.action)" size="small" style="margin-left: 8px">{{ adv.action }}</el-tag>
            </div>
            <ul style="margin: 4px 0 0; padding-left: 18px; font-size: 13px; color: #606266">
              <li v-for="r in adv.reasons" :key="r">{{ r }}</li>
            </ul>
          </el-card>
        </el-col>
      </el-row>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { reactive, ref, onMounted } from 'vue'
import { portfolioApi, type PortfolioItem, type PenetrationResult, type FundAdvice } from '@/api/portfolio'
import { ElMessage, ElMessageBox } from 'element-plus'

const items = ref<PortfolioItem[]>([])
const showAddDialog = ref(false)
const addForm = reactive({ fund_code: '', fund_name: '', amount: 0, cost_price: undefined as number | undefined, notes: '' })
const penetration = reactive<PenetrationResult>({ total_value: 0, underlying_stocks: [], industry_exposure: [], fund_overlap: [] })
const adviceData = reactive<{ items: FundAdvice[]; overall_risk: string; summary: string }>({ items: [], overall_risk: 'normal', summary: '' })

onMounted(async () => {
  await loadItems()
  await loadPenetration()
  await loadAdvice()
})

async function loadItems() {
  try { items.value = await portfolioApi.list() } catch {}
}

async function loadPenetration() {
  try { const d = await portfolioApi.getPenetration(); Object.assign(penetration, d) } catch {}
}

async function loadAdvice() {
  try { const d = await portfolioApi.getAdvice(); Object.assign(adviceData, d) } catch {}
}

async function handleAdd() {
  try {
    await portfolioApi.add({ ...addForm })
    ElMessage.success('添加成功')
    showAddDialog.value = false
    addForm.fund_code = ''; addForm.fund_name = ''; addForm.amount = 0
    await loadItems()
  } catch (e: any) { ElMessage.error('添加失败: ' + (e.message || '')) }
}

async function handleDelete(id: string) {
  try {
    await ElMessageBox.confirm('确认删除该持仓?', '确认', { type: 'warning' })
    await portfolioApi.remove(id)
    ElMessage.success('已删除')
    await loadItems()
  } catch {}
}

function actionTag(action: string) {
  const map: Record<string, string> = { '持有': 'success', '加仓': 'warning', '减仓': 'danger', '清仓': 'danger' }
  return map[action] || 'info'
}
</script>

<style scoped>
.my-portfolio { padding: 24px; }
.page-header { margin-bottom: 24px; }
.page-header h1 { font-size: 24px; margin: 0 0 8px; }
.page-header p { color: #909399; margin: 0; }
.card-header { display: flex; justify-content: space-between; align-items: center; }
</style>
```

- [ ] **Step 2: 提交**

```bash
git add frontend/src/views/MyPortfolio.vue
git commit -m "feat: add MyPortfolio page with holdings, penetration, advice"
```

---

### Task 13: 交易规则页

**Files:**
- Create: `frontend/src/views/TradingRules.vue`

- [ ] **Step 1: 创建交易规则页面**

```vue
<template>
  <div class="trading-rules">
    <div class="page-header">
      <h1>交易规则</h1>
      <p>定义规则自动检视持仓，生成操作建议</p>
    </div>

    <!-- 新建/编辑对话框 -->
    <el-dialog v-model="showRuleDialog" :title="editingRule?._id ? '编辑规则' : '新建规则'" width="520px">
      <el-form :model="ruleForm" label-width="90px">
        <el-form-item label="规则名称" required>
          <el-input v-model="ruleForm.name" />
        </el-form-item>
        <el-form-item label="规则类型">
          <el-select v-model="ruleForm.rule_type" style="width: 100%">
            <el-option label="风控 - 风险控制" value="risk" />
            <el-option label="组合 - 组合管理" value="portfolio" />
            <el-option label="调仓 - 调仓策略" value="rebalance" />
            <el-option label="机会 - 机会捕捉" value="opportunity" />
          </el-select>
        </el-form-item>
        <el-form-item label="描述">
          <el-input v-model="ruleForm.description" type="textarea" :rows="2" />
        </el-form-item>
        <el-form-item label="建议操作">
          <el-select v-model="ruleForm.action" style="width: 100%">
            <el-option label="持有" value="持有" />
            <el-option label="加仓" value="加仓" />
            <el-option label="减仓" value="减仓" />
            <el-option label="清仓" value="清仓" />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showRuleDialog = false">取消</el-button>
        <el-button type="primary" @click="handleSaveRule">保存</el-button>
      </template>
    </el-dialog>

    <!-- 模板对话框 -->
    <el-dialog v-model="showTemplateDialog" title="选择规则模板" width="460px">
      <el-table :data="templates" @row-click="useTemplate" style="cursor: pointer">
        <el-table-column prop="name" label="名称" />
        <el-table-column prop="rule_type" label="类型" width="80" />
        <el-table-column prop="description" label="说明" min-width="200" />
      </el-table>
    </el-dialog>

    <!-- 工具栏 -->
    <div class="toolbar">
      <el-button type="primary" @click="openCreate">新建规则</el-button>
      <el-button @click="showTemplateDialog = true">从模板创建</el-button>
      <el-button @click="handleCheck">执行检视</el-button>
    </div>

    <!-- 规则列表 -->
    <el-card shadow="hover">
      <el-table :data="rules">
        <el-table-column prop="name" label="规则名称" min-width="160" />
        <el-table-column label="类型" width="80">
          <template #default="{ row }">
            <el-tag size="small">{{ typeLabel(row.rule_type) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="description" label="说明" min-width="200" show-overflow-tooltip />
        <el-table-column label="操作建议" width="90">
          <template #default="{ row }">
            <el-tag :type="actionTag(row.action)" size="small">{{ row.action }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="状态" width="80">
          <template #default="{ row }">
            <el-switch v-model="row.enabled" @change="(v: boolean) => handleToggle(row._id)" />
          </template>
        </el-table-column>
        <el-table-column label="操作" width="140">
          <template #default="{ row }">
            <el-button size="small" text @click="openEdit(row)">编辑</el-button>
            <el-button size="small" text type="danger" @click="handleDeleteRule(row._id)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { rulesApi, type TradingRule, type RuleTemplate } from '@/api/rules'
import { ElMessage, ElMessageBox } from 'element-plus'

const rules = ref<TradingRule[]>([])
const templates = ref<RuleTemplate[]>([])
const showRuleDialog = ref(false)
const showTemplateDialog = ref(false)
const editingRule = ref<TradingRule | null>(null)
const ruleForm = reactive({ name: '', rule_type: 'risk', description: '', action: '减仓' })

onMounted(async () => {
  try { rules.value = await rulesApi.list() } catch {}
  try { templates.value = await rulesApi.getTemplates() } catch {}
})

function openCreate() {
  editingRule.value = null
  Object.assign(ruleForm, { name: '', rule_type: 'risk', description: '', action: '减仓' })
  showRuleDialog.value = true
}

function openEdit(rule: TradingRule) {
  editingRule.value = rule
  Object.assign(ruleForm, { name: rule.name, rule_type: rule.rule_type, description: rule.description, action: rule.action })
  showRuleDialog.value = true
}

async function handleSaveRule() {
  try {
    if (editingRule.value?._id) {
      await rulesApi.update(editingRule.value._id, { ...ruleForm })
      ElMessage.success('已更新')
    } else {
      await rulesApi.create({ ...ruleForm, conditions: [] })
      ElMessage.success('已创建')
    }
    showRuleDialog.value = false
    rules.value = await rulesApi.list()
  } catch (e: any) { ElMessage.error('保存失败: ' + (e.message || '')) }
}

async function handleDeleteRule(id: string) {
  try {
    await ElMessageBox.confirm('确认删除?', '确认', { type: 'warning' })
    await rulesApi.remove(id)
    rules.value = await rulesApi.list()
  } catch {}
}

async function handleToggle(id: string) {
  try { await rulesApi.toggle(id) } catch {}
}

async function handleCheck() {
  try {
    const results = await rulesApi.check()
    const triggered = results.filter((r: any) => r.triggered)
    if (triggered.length === 0) {
      ElMessage.success('所有规则检视通过，未触发预警')
    } else {
      ElMessage.warning(`${triggered.length} 条规则被触发`)
    }
  } catch (e: any) { ElMessage.error('检视失败: ' + (e.message || '')) }
}

function useTemplate(t: RuleTemplate) {
  Object.assign(ruleForm, { name: t.name, rule_type: t.rule_type, description: t.description, action: t.action })
  showTemplateDialog.value = false
  showRuleDialog.value = true
}

function typeLabel(t: string) {
  const m: Record<string, string> = { risk: '风控', portfolio: '组合', rebalance: '调仓', opportunity: '机会' }
  return m[t] || t
}

function actionTag(a: string) {
  const m: Record<string, string> = { '持有': 'success', '加仓': 'warning', '减仓': 'danger', '清仓': 'danger' }
  return m[a] || 'info'
}
</script>

<style scoped>
.trading-rules { padding: 24px; }
.page-header { margin-bottom: 24px; }
.page-header h1 { font-size: 24px; margin: 0 0 8px; }
.page-header p { color: #909399; margin: 0; }
.toolbar { margin-bottom: 16px; display: flex; gap: 8px; }
</style>
```

- [ ] **Step 2: 提交**

```bash
git add frontend/src/views/TradingRules.vue
git commit -m "feat: add TradingRules page with rule CRUD + templates + check"
```

---

### Task 14: SingleAnalysis.vue 扩展基金支持

**Files:**
- Modify: `frontend/src/views/Analysis/SingleAnalysis.vue`

- [ ] **Step 1: 修改 SingleAnalysis.vue**

在 market_type 下拉选择器中（约第71行附近），A股/美股/港股之后添加基金选项：

在 `<el-option label="🇭🇰 港股市场" value="港股">` 的 `</el-option>` 之后添加：

```html
<el-option label="💰 基金" value="基金">
  <span>💰 基金</span>
  <span style="color: #909399; font-size: 12px; margin-left: 8px;">（6位代码）</span>
</el-option>
```

在 `onMarketChange` 方法中添加基金选择时的默认分析师配置（去掉 social）：

```typescript
function onMarketChange(value: string) {
  // ... 现有逻辑 ...
  if (value === '基金') {
    analysisForm.parameters.selected_analysts = ['market', 'fundamentals', 'news']
  }
  // ... 其余逻辑保持不变
}
```

- [ ] **Step 2: 提交**

```bash
git add frontend/src/views/Analysis/SingleAnalysis.vue
git commit -m "feat: add 基金 option to SingleAnalysis market_type dropdown"
```

---

### Task 15: 单元测试

**Files:**
- Create: `tests/test_fund_akshare_provider.py`
- Create: `tests/test_fund_service.py`
- Create: `tests/test_api_funds.py`

- [ ] **Step 1: 创建 `tests/test_fund_akshare_provider.py`**

```python
"""FundAKShareProvider 单元测试"""
import pytest
from unittest.mock import patch, AsyncMock
from tradingagents.dataflows.providers.china.fund_akshare import FundAKShareProvider


@pytest.mark.asyncio
async def test_get_fund_nav_returns_data():
    provider = FundAKShareProvider()
    with patch.object(provider, '_call_ak', new_callable=AsyncMock) as mock_ak:
        import pandas as pd
        mock_ak.return_value = pd.DataFrame({
            '净值日期': ['2025-01-01'],
            '单位净值': [1.2345],
            '累计净值': [2.3456],
        })
        result = await provider.get_fund_nav("000001")
        assert result["code"] == "000001"
        assert len(result["navs"]) > 0


@pytest.mark.asyncio
async def test_get_fund_nav_handles_error():
    provider = FundAKShareProvider()
    with patch.object(provider, '_call_ak', side_effect=Exception("Network error")):
        result = await provider.get_fund_nav("000001")
        assert "error" in result


@pytest.mark.asyncio
async def test_get_fund_info_returns_dict():
    provider = FundAKShareProvider()
    with patch.object(provider, '_call_ak', new_callable=AsyncMock) as mock_ak:
        import pandas as pd
        mock_ak.return_value = pd.DataFrame({
            '基金代码': ['000001'],
            '基金全称': ['测试基金'],
            '基金类型': ['混合型'],
            '基金规模': [100.5],
            '成立日期': ['2020-01-01'],
            '基金公司': ['测试基金公司'],
        })
        result = await provider.get_fund_info("000001")
        assert result["code"] == "000001"
        assert result["name"] == "测试基金"


@pytest.mark.asyncio
async def test_get_fund_holdings_returns_list():
    provider = FundAKShareProvider()
    with patch.object(provider, '_call_ak', new_callable=AsyncMock) as mock_ak:
        import pandas as pd
        mock_ak.return_value = pd.DataFrame({
            '股票代码': ['600519'],
            '股票名称': ['贵州茅台'],
            '占净值比例': [8.5],
        })
        result = await provider.get_fund_holdings("000001")
        assert isinstance(result, list)
        assert len(result) > 0
        assert result[0]["stock_code"] == "600519"


@pytest.mark.asyncio
async def test_get_fund_manager_returns_dict():
    provider = FundAKShareProvider()
    with patch.object(provider, '_call_ak', new_callable=AsyncMock) as mock_ak:
        import pandas as pd
        mock_ak.return_value = pd.DataFrame({
            '姓名': ['张三'],
            '任职时间': ['3年200天'],
            '在管基金数量': [5],
            '在管基金规模': [200.0],
        })
        result = await provider.get_fund_manager("000001")
        assert result["name"] == "张三"
        assert result["fund_code"] == "000001"


@pytest.mark.asyncio
async def test_screen_funds_4433_handles_error():
    provider = FundAKShareProvider()
    with patch.object(provider, '_call_ak', side_effect=Exception("API error")):
        result = await provider.screen_funds_4433()
        assert result == []
```

- [ ] **Step 2: 运行测试确认失败**

```bash
pytest tests/test_fund_akshare_provider.py -v
```

- [ ] **Step 3: 创建 `tests/test_fund_service.py`**

```python
"""FundService 单元测试"""
import pytest
from unittest.mock import patch, AsyncMock, MagicMock
from app.services.fund_service import FundService


@pytest.fixture
def fund_service():
    akshare = MagicMock()
    tiantian = MagicMock()
    return FundService(akshare=akshare, tiantian=tiantian)


@pytest.mark.asyncio
async def test_get_categories_returns_list(fund_service):
    categories = await fund_service.get_categories()
    assert isinstance(categories, list)
    assert "股票型" in categories
    assert "ETF" in categories


@pytest.mark.asyncio
async def test_get_fund_summary_calls_providers(fund_service):
    fund_service.akshare.get_fund_info = AsyncMock(return_value={"code": "000001", "name": "测试"})
    fund_service.tiantian.get_fund_rating = AsyncMock(return_value={"code": "000001", "star_rating_3y": 4})
    fund_service.tiantian.get_category_ranking = AsyncMock(return_value={"code": "000001"})

    result = await fund_service.get_fund_summary("000001")
    assert result["code"] == "000001"
    assert result["info"]["name"] == "测试"
    assert result["rating"]["star_rating_3y"] == 4


@pytest.mark.asyncio
async def test_screen_funds_with_4433(fund_service):
    fund_service.akshare.screen_funds_4433 = AsyncMock(return_value=[
        {"code": "000001", "name": "基金A", "fund_type": "混合型", "return_1y": 15.0},
        {"code": "000002", "name": "基金B", "fund_type": "股票型", "return_1y": 10.0},
    ])
    result = await fund_service.screen_funds({"use_4433": True, "page": 1, "page_size": 20})
    assert result["total"] == 2
    assert len(result["funds"]) == 2


@pytest.mark.asyncio
async def test_screen_funds_filters_by_type(fund_service):
    fund_service.akshare.screen_funds_4433 = AsyncMock(return_value=[
        {"code": "000001", "name": "基金A", "fund_type": "混合型", "return_1y": 15.0},
        {"code": "000002", "name": "基金B", "fund_type": "股票型", "return_1y": 10.0},
    ])
    result = await fund_service.screen_funds({
        "use_4433": True, "fund_types": ["股票型"], "page": 1, "page_size": 20
    })
    assert result["total"] == 1
    assert result["funds"][0]["code"] == "000002"
```

- [ ] **Step 4: 运行测试确认失败**

```bash
pytest tests/test_fund_service.py -v
```

- [ ] **Step 5: 创建 `tests/test_api_funds.py`**

```python
"""基金 API 路由测试"""
import pytest
from unittest.mock import patch, AsyncMock, MagicMock
from fastapi.testclient import TestClient


@pytest.fixture
def client():
    from app.main import app
    from app.routers.auth_db import get_current_user
    app.dependency_overrides[get_current_user] = lambda: {"id": "test_user", "username": "test"}
    with TestClient(app) as c:
        yield c


def test_get_categories(client):
    response = client.get("/api/funds/categories")
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert isinstance(data["data"], list)


def test_get_fund_categories_requires_auth():
    from app.main import app
    app.dependency_overrides.clear()
    with TestClient(app) as c:
        response = c.get("/api/funds/categories")
        # 未登录应该返回 403 或重定向
        assert response.status_code in [401, 403]


def test_get_rules_templates(client):
    response = client.get("/api/rules/templates")
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    templates = data["data"]
    assert len(templates) >= 5
    assert all("name" in t for t in templates)
```

- [ ] **Step 6: 运行全部测试**

```bash
pytest tests/test_fund_akshare_provider.py tests/test_fund_service.py tests/test_api_funds.py -v
```

- [ ] **Step 7: 提交**

```bash
git add tests/test_fund_akshare_provider.py tests/test_fund_service.py tests/test_api_funds.py
git commit -m "test: add unit and API tests for fund feature"
```

---

### Task 16: 集成验证

**Files:** 无新增，验证所有变更

- [ ] **Step 1: 后端启动验证**

```bash
# 启动后端确认无导入错误
cd D:\fund\TradingAgents-CN
python -c "from app.services.fund_service import FundService; print('OK')"
python -c "from app.routers.funds import router; print('OK')"
python -c "from tradingagents.agents.utils.agent_utils import Toolkit; t = Toolkit(); print(hasattr(t, 'get_fund_nav'))"
python -c "from tradingagents.graph.trading_graph import TradingAgentsGraph; print('OK')"
```

- [ ] **Step 2: 前端类型检查**

```bash
cd D:\fund\TradingAgents-CN\frontend
npx vue-tsc --noEmit 2>&1 | head -20
```

- [ ] **Step 3: 前端构建验证**

```bash
cd D:\fund\TradingAgents-CN\frontend
npm run build 2>&1 | tail -10
```

- [ ] **Step 4: 确认股票模块零改动**

```bash
git diff HEAD~6 --stat | grep -v "fund\|portfolio\|rule\|Fund\|Portfolio\|TradingRules\|MyPortfolio\|FundScreening" | grep -v "tests/"
# 应该只显示 propagation.py, setup.py, trading_graph.py, agent_utils.py, SingleAnalysis.vue, analysis.ts, router/index.ts, main.py
```

---

### Task 17: 最终提交与 PR

- [ ] **Step 1: 查看所有变更**

```bash
git diff HEAD~7 --stat
```

- [ ] **Step 2: 如有遗漏修改，补交**

- [ ] **Step 3: 最终总结提交（如需要）**

```bash
git add -A
git commit -m "feat: complete fund analysis extension for TradingAgents-CN

- Data layer: FundAKShareProvider (8 methods) + TianTianFundProvider (4 methods) + FundCacheManager
- Agent pipeline: 5 fund tools injected into Toolkit, fund tool nodes in graph, holdings penetration sub-flow
- API: /api/funds (6 endpoints), /api/portfolio (6 endpoints), /api/rules (7 endpoints)
- Frontend: FundScreening (4433 + multi-factor), MyPortfolio (holdings + penetration + advice), TradingRules (CRUD + templates + check)
- SingleAnalysis extended for fund market_type
- Stock module untouched"
```

---

## 实现顺序

```
Phase 1: 数据模型       Task 1
Phase 2: 数据层          Task 2 → Task 3
Phase 3: 服务层          Task 4 (依赖 Task 1-3)
Phase 4: API 路由        Task 5 (依赖 Task 4)
Phase 5: Agent/Graph     Task 6 → Task 7 (依赖 Task 2)
Phase 6: 前端            Task 8 → Task 9 → Task 10 → Task 11 → Task 12 → Task 13 → Task 14
Phase 7: 测试+验证       Task 15 → Task 16 → Task 17
```

**建议分批实施:** Phase 1-4（后端 API 完成）→ Phase 5（Agent 集成）→ Phase 6（前端页面）→ Phase 7（测试验证）
