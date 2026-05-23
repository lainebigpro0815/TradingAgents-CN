# 基金分析功能扩展 - 设计方案

**日期**: 2026-05-23  
**版本**: v1  
**方案**: B - 完整集成

---

## 1. 目标与范围

为 TradingAgents-CN 扩展基金分析能力，在现有股票分析架构上集成，实现「筛选→分析→持仓围观→操作建议」完整闭环。

### 覆盖范围

- **基金类型**: 公募开放式基金 + ETF
- **市场**: A股市场基金
- **数据源**: AKShare + 天天基金
- **用户场景**:
  1. 按条件筛选优质基金
  2. 对单只基金做深度 AI 分析（含持仓穿透）
  3. 维护个人基金持仓，穿透分析底层资产
  4. 定义交易规则，自动检视并生成操作建议

---

## 2. 整体架构

```
┌──────────────────────────────────────────────────┐
│                   前端 (Vue 3)                       │
│  FundScreening.vue      基金筛选                    │
│  SingleAnalysis.vue     单基金深度分析（扩展）         │
│  MyPortfolio.vue         我的持仓 + 建议              │
│  TradingRules.vue        交易规则管理                 │
├──────────────────────────────────────────────────┤
│                  API (FastAPI)                      │
│  /api/funds/*            基金数据 + 筛选 + 分析       │
│  /api/portfolio/*        持仓 CRUD + 穿透分析          │
│  /api/rules/*            规则 CRUD + 检视             │
├──────────────────────────────────────────────────┤
│              分析管线 (复用现有)                       │
│  Agent → 辩论 → 评估 → 持仓穿透子流程 → 报告           │
├──────────────────────────────────────────────────┤
│              数据层                                  │
│  FundAKShareProvider  +  TianTianFundProvider       │
│  MongoDB (缓存)  +  Redis (进度/通知)                 │
└──────────────────────────────────────────────────┘
```

设计原则：
- 股票模块零改动
- Agent 管线复用，通过工具注入区分股票/基金模式
- 前端增量扩展，不修改现有页面

---

## 3. 数据层

### 3.1 FundAKShareProvider

位置: `tradingagents/dataflows/providers/china/fund_akshare.py`

封装 AKShare 基金接口：

| 方法 | 数据 | 来源 |
|------|------|------|
| `get_fund_nav(code)` | 单位净值历史走势 | `ak.fund_open_fund_info_em` |
| `get_fund_holdings(code, year)` | 前十大重仓股/重仓债券 | `ak.fund_portfolio_hold_detail_em` |
| `get_fund_info(code)` | 基金类型/规模/费率/成立日期 | `ak.fund_individual_basic_info_xq` |
| `get_fund_manager(code)` | 基金经理姓名/从业年限 | `ak.fund_manager` |
| `screen_funds_4433()` | 4433法则筛选结果 | `ak.fund_rating_4433` |
| `get_fund_ranking(category)` | 同类排名 | `ak.fund_open_fund_rank_em` |
| `get_fund_news(code)` | 基金相关新闻 | `ak.fund_news_em` |
| `get_etf_info(code)` | ETF 实时行情/份额 | `ak.fund_etf_spot_em` |

### 3.2 TianTianFundProvider

位置: `tradingagents/dataflows/providers/china/fund_tiantian.py`

补充天天基金增强数据：

| 方法 | 数据 |
|------|------|
| `get_fund_rating(code)` | 晨星/天天基金评级 |
| `get_manager_detail(name)` | 经理完整履历/管理规模/历史业绩 |
| `get_category_ranking(code)` | 同类百分比排名 |
| `get_fund_fee(code)` | 费率详情（申购/赎回/管理/托管） |

### 3.3 缓存策略

沿用现有 MongoDB 缓存模式：

| 数据类型 | TTL |
|---------|-----|
| 基金净值 | 3600s (1h) |
| 基金持仓 | 86400s (24h) |
| 经理信息 | 86400s (24h) |
| 评级/排名 | 604800s (7天) |
| 筛选结果 | 3600s (1h) |
| ETF 实时行情 | 300s (5min) |

---

## 4. Agent 与管线

### 4.1 Agent 复用 + 工具注入

不改动现有 Agent 代码，通过 `Toolkit` 注入基金专属工具：

| Agent | 股票模式工具 | 基金模式工具 |
|------|-------------|-------------|
| 市场分析师 | `get_stock_price`, `get_market_index` | `get_fund_nav`(净值走势), `get_fund_benchmark`(基准对比), `get_market_index` |
| 基本面分析师 | `get_financials`, `get_pe_pb` | `get_fund_info`(规模/费率/类型), `get_fund_holdings`(持仓详情), `get_fund_manager`(经理评估) |
| 新闻分析师 | `get_stock_news` | `get_fund_news`(基金相关资讯) |
| 社媒分析师 | Reddit/WSB | 基金模式下默认关闭 |

### 4.2 管线流程

保留现有全流程结构，仅在末尾增加一步：

```
市场分析师 → 基本面分析师 → 新闻分析师
     ↓
  牛研究员 ⟷ 熊研究员 (辩论)
     ↓
  研究经理 (裁决)
     ↓
  交易员 (生成投资建议)
     ↓
  激进/保守/中性 (风险辩论)
     ↓
  风险法官 (最终决策)
     ↓
  ┌─ 持仓穿透 (新增步骤) ───┐
  │  获取 TOP5 重仓股       │
  │  每只股票: 市场+基本面快评 │
  │  汇总: 行业集中度/重叠风险 │
  └────────────────────────┘
     ↓
   最终报告 (基金分析 + 穿透结果)
```

### 4.3 持仓穿透子流程

- 从基金持仓中提取前 5 大重仓股
- 每只股票只走市场分析 + 基本面分析（不走辩论），单只预计 10-15 秒
- 汇总：行业分布、集中度风险、重仓股评级
- 结果嵌入基金分析报告底部

---

## 5. API 设计

### 5.1 基金数据路由 `/api/funds`

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/funds/screening` | 基金筛选 (4433 / 多因子) |
| GET | `/api/funds/{code}` | 基金基本信息 |
| GET | `/api/funds/{code}/nav` | 净值历史 |
| GET | `/api/funds/{code}/holdings` | 持仓明细 |
| GET | `/api/funds/{code}/manager` | 经理信息 |
| GET | `/api/funds/categories` | 基金分类列表 |
| POST | `/api/funds/analyze` | 提交基金分析任务 |

### 5.2 持仓路由 `/api/portfolio`

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/portfolio` | 获取用户持仓列表 |
| POST | `/api/portfolio` | 添加持仓 (code, name, amount, weight) |
| PUT | `/api/portfolio/{id}` | 更新持仓 |
| DELETE | `/api/portfolio/{id}` | 删除持仓 |
| GET | `/api/portfolio/penetration` | 穿透分析 (底层资产汇总) |
| GET | `/api/portfolio/advice` | 逐基金操作建议 |

### 5.3 规则路由 `/api/rules`

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/rules` | 获取用户规则列表 |
| POST | `/api/rules` | 创建规则 |
| PUT | `/api/rules/{id}` | 更新规则 |
| DELETE | `/api/rules/{id}` | 删除规则 |
| PUT | `/api/rules/{id}/toggle` | 启用/停用规则 |
| POST | `/api/rules/check` | 手动执行规则检视 |

### 5.4 扩展已有路由

| 改动 | 路径 | 说明 |
|------|------|------|
| 扩展 | POST `/api/analysis/single` | `market_type` 增加 `"基金"` 选项 |
| 扩展 | GET `/api/analysis/tasks/{id}/status` | 通用，无需改动 |

---

## 6. 前端设计

### 6.1 基金筛选页 `FundScreening.vue`

路由: `/funds/screening`

筛选条件面板：
- 4433 法则开关（一键筛选）
- 基金类型多选（股票型/混合型/债券型/指数型/ETF）
- 规模范围滑块
- 成立年限最低值
- 最大回撤上限
- 夏普比率下限
- 排序选项（近1年/近3年/规模/夏普）

结果列表每行：代码、名称、类型、规模、近1年收益、近3年收益、4433标识、评级星标

### 6.2 单基金分析页 `SingleAnalysis.vue` (扩展)

改动点：
- `market_type` 下拉增加 `"基金"` 选项
- 选择基金时，输入框改为基金搜索（支持代码/名称模糊搜索）
- 参数面板调整：去掉不适合基金的选项，增加"包含持仓穿透"开关
- 分析流程不变，后端自动区分股票/基金管线

### 6.3 我的持仓页 `MyPortfolio.vue`

路由: `/portfolio`

**上半部 - 持仓总览**
- 持仓列表（代码、名称、金额、占比、近期收益）
- 饼图：组合分布
- 总计金额 / 穿透后实际持仓统计

**中部 - 穿透分析视图**
- 合并后的底层股票持仓排名（前 20）
- 行业分布柱状图
- 基金间持仓相似度矩阵

**下半部 - 操作建议面板**
- 逐基金操作建议卡片（持有/加仓/减仓/清仓 + 理由）
- 规则检视结果汇总
- 整体风险评分

### 6.4 规则管理页 `TradingRules.vue`

路由: `/rules`

- 规则列表（名称、类型、条件、状态、操作）
- 新增/编辑规则对话框
- 规则模板：风控/调仓/机会，三种预置模板快速创建
- 规则启用/停用开关
- 手动执行检视按钮

---

## 7. 操作建议引擎

### 7.1 建议生成机制

三路信号综合决策：

```
用户持仓数据 → 穿透分析 (全局)
     │
     ├→ 组合层面: 穿透集中度 / 行业分布 / 基金重叠度
     │
     ├→ 单基金层面: 每只基金走 Agent 深度分析
     │
     ├→ 规则层面: 逐条件匹配触发
     │
     └→ 建议引擎: 综合三路信号 → 逐基金建议
```

### 7.2 建议映射表

| 输入信号 | 建议 | 级别 |
|---------|------|------|
| 穿透后单一股票 > 用户设定阈值 | 减仓持有该股最多的基金 | 风险 |
| 两基金相似度 > 50% | 建议保留一只，减仓另一只 | 风险 |
| 组合最大回撤 > 阈值 | 整体减仓预警 | 严重 |
| 基金连续 3 月跑输基准 + 不满足 4433 | 建议清仓 | 严重 |
| 基金回撤触发机会规则 + 仍满足 4433 | 建议加仓 | 机会 |
| 基金回撤触发机会规则 + 不满足 4433 | 观望（已劣化） | 中性 |
| 所有指标正常 + 穿透无集中风险 | 继续持有 | 正常 |

---

## 8. 数据流示例

### 8.1 基金深度分析流程

```
用户输入 "000001" → POST /api/funds/analyze
  → FundAKShareProvider.get_fund_info("000001")    → MongoDB 缓存
  → FundAKShareProvider.get_fund_nav("000001")       → MongoDB 缓存
  → FundAKShareProvider.get_fund_holdings("000001")  → MongoDB 缓存
  → TianTianFundProvider.get_fund_rating("000001")   → MongoDB 缓存
  → 注入基金工具到 Agent 管线
  → 市场分析师(基金净值走势 + 基准对比)
  → 基本面分析师(规模/费率/持仓/经理评估)
  → 新闻分析师(基金相关资讯)
  → 牛熊辩论 → 研究经理裁决
  → 交易员(投资建议)
  → 风险辩论 → 风险法官
  → 持仓穿透: 取TOP5重仓股 → 逐只快速分析 → 汇总
  → MongoDB 存储报告 → Redis 推送完成通知
```

### 8.2 持仓建议生成流程

```
用户打开 /portfolio 页面
  → GET /api/portfolio → 持仓列表
  → GET /api/portfolio/penetration → 穿透分析
  → POST /api/rules/check → 规则检视
  → GET /api/portfolio/advice → 建议引擎
  → 前端渲染: 持仓总览 + 穿透图表 + 建议卡片
```

---

## 9. 文件变更清单

### 新增文件

```
# 数据层
tradingagents/dataflows/providers/china/fund_akshare.py   # AKShare基金数据提供器
tradingagents/dataflows/providers/china/fund_tiantian.py  # 天天基金数据提供器

# 业务逻辑层
app/services/fund_service.py          # 基金数据服务
app/services/portfolio_service.py     # 持仓管理服务
app/services/rule_engine.py           # 规则引擎 + 建议引擎
app/models/fund.py                    # 基金数据模型
app/models/portfolio.py               # 持仓数据模型
app/models/rules.py                   # 规则数据模型

# API
app/routers/funds.py                  # 基金路由
app/routers/portfolio.py              # 持仓路由
app/routers/rules.py                  # 规则路由

# 前端
frontend/src/views/FundScreening.vue  # 基金筛选页
frontend/src/views/MyPortfolio.vue    # 我的持仓页
frontend/src/views/TradingRules.vue   # 规则管理页
frontend/src/api/funds.ts             # 基金API调用
frontend/src/api/portfolio.ts         # 持仓API调用
frontend/src/api/rules.ts             # 规则API调用
```

### 修改文件

```
tradingagents/agents/utils/agent_utils.py    # Toolkit 增加基金工具注入
tradingagents/graph/trading_graph.py         # 分析入口增加基金分支 + 持仓穿透
tradingagents/graph/setup.py                 # 管线可选持仓穿透步骤
frontend/src/views/Analysis/SingleAnalysis.vue  # market_type 增加"基金"选项
frontend/src/router/index.ts                 # 新增路由
frontend/src/types/analysis.ts               # 类型扩展
```

---

## 10. 非功能需求

- **性能**: 单基金分析（含持仓穿透）3 分钟内完成，筛选结果 2 秒内返回
- **缓存**: 基金数据沿用现有 MongoDB 缓存策略
- **兼容**: 股票分析功能零改动
- **安全**: 持仓数据只对所属用户可见，API 沿用现有 JWT 认证
