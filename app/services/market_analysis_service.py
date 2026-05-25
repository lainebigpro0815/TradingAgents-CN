"""AI 驱动的战略层 & 战术层市场分析服务"""
import logging
from datetime import datetime, timezone, date
from typing import Dict, Any, List, Optional

from app.utils.llm_utils import call_deepseek_json, deepseek_enabled

logger = logging.getLogger(__name__)

STRATEGY_PROMPT = """你是一位顶级宏观策略师，专注于中国A股市场的康波周期分析和产业趋势研判。

当前日期：{current_date}
用户所处的康波周期阶段设定：{kondratiev_phase}

市场背景信息：
{market_context}

请从以下四个维度进行深度分析：

**维度一：宏观周期与政策**
- 当前库存周期位置（主动去库/被动去库/主动补库/被动补库）
- PPI与社融的趋势方向及对资产价格的指示意义
- 近期重要产业政策（如设备更新、新质生产力、以旧换新等）的影响评估

**维度二：资金与机构行为**
- 北向资金近1个月持续流入的行业方向
- 主力资金近1个月净流入前5的行业
- 公募基金最新季报披露的超配与低配变化方向

**维度三：产业景气与趋势**
- 各主要行业未来2-4个季度的盈利预测调整方向（上调/下调）
- 是否存在中期（3-6个月）无法证伪的产业趋势（如AI算力、半导体国产化、有色涨价等）

**维度四：技术形态与估值**
- 主要行业指数的周线级别走势判断（上升通道/震荡/下降通道，是否放量突破）
- 当前PE、PB在近5年历史中的分位水平

请以JSON格式返回以下分析结果（仅返回JSON，不要任何额外文字）：

{{
  "kondratiev_cycle": {{
    "current_phase": "当前所处的康波阶段名称",
    "phase_description": "该阶段的特征描述（50字以内）",
    "timeline": "预计该阶段持续时间和关键转折点",
    "key_drivers": ["核心驱动因素1", "核心驱动因素2", "核心驱动因素3"]
  }},
  "four_dimension_analysis": {{
    "macro_policy": {{
      "inventory_cycle": "当前库存周期位置",
      "ppi_trend": "PPI趋势方向及判断",
      "social_finance_trend": "社融趋势方向",
      "key_policies": ["重要产业政策1", "政策2"],
      "summary": "宏观政策维度的综合判断（80字以内）"
    }},
    "capital_flow": {{
      "northbound_focus": ["北向资金关注的行业1", "行业2"],
      "main_force_top5": ["主力净流入行业1", "行业2", "行业3", "行业4", "行业5"],
      "mutual_fund_overweight": "公募最新超配方向",
      "mutual_fund_underweight": "公募最新低配方向",
      "summary": "资金与机构行为的综合判断（80字以内）"
    }},
    "industry_prosperity": {{
      "earnings_upgrade_sectors": ["盈利上调行业1", "行业2"],
      "earnings_downgrade_sectors": ["盈利下调行业1", "行业2"],
      "undeniable_trends": ["中期无法证伪的趋势1", "趋势2"],
      "summary": "产业景气维度的综合判断（80字以内）"
    }},
    "technical_valuation": {{
      "weekly_uptrend_sectors": ["周线上升通道行业1", "行业2"],
      "weekly_downtrend_sectors": ["周线下降通道行业1", "行业2"],
      "high_valuation_sectors": "高估值分位行业（PE>70%分位）",
      "low_valuation_sectors": "低估值分位行业（PE<30%分位）",
      "summary": "技术形态与估值维度的综合判断（80字以内）"
    }}
  }},
  "industry_chain": [
    {{
      "name": "产业链名称（如：半导体产业链）",
      "position": "上游/中游/下游/全产业链",
      "analysis": "该产业链的当前状态和前景分析（80字以内）",
      "fund_keywords": ["关键词1", "关键词2", "关键词3"],
      "signal": "green/yellow/red"
    }}
  ],
  "phase_strategies": [
    {{
      "phase": "战略阶段名称（如：建仓期）",
      "strategy": "该阶段的核心策略（50字以内）",
      "allocation": "建议仓位配置比例",
      "focus_sectors": ["重点关注的板块1", "板块2"]
    }}
  ],
  "current_judgment": {{
    "market_stage": "当前市场所处大阶段",
    "core_logic": "基于四维度的核心判断逻辑（150字以内）",
    "confidence": 0.0-1.0之间的数值
  }},
  "risk_alerts": ["风险提示1", "风险提示2", "风险提示3"]
}}

要求：
1. 必须是合法的JSON格式
2. 四维度分析必须具体，不要泛泛而谈，尽量给出方向性判断
3. industry_chain 至少返回4条产业链
4. phase_strategies 至少返回3个阶段
5. fund_keywords 要具体到可以用作基金名称/板块关键词匹配的程度
6. 所有判断需要有明确的逻辑推演，不可凭空编造"""

TACTICS_PROMPT = """你是一位资深赛道轮动策略师，擅长基于多维度分析判断未来3-6个月的投资主线。

当前日期：{current_date}

战略层分析结果（含四维度分析）：
{strategy_context}

基金库赛道分布概况：
{fund_sector_summary}

## 核心任务

请综合上述信息，完成以下判断并返回JSON（仅返回JSON，不要任何额外文字）：

1. 给出未来3-6个月最可能成为主线的 **不超过3个** 行业/方向，按梯队排列
2. 对每个主线方向，给出1-2句话的核心逻辑
3. 判断每个主线当前所处的阶段状态
4. 给出最关键的风险点和一个未来1个月内可验证的观察指标

{{
  "mainline_ranking": [
    {{
      "rank": 1,
      "name": "主线方向名称（如：AI算力/光通信）",
      "echelon": "第一梯队",
      "core_logic": "该方向成为主线的核心理由，融合宏观、资金、产业、技术四维度（80字以内）",
      "phase": "强化初期/强化中期/过热赶顶",
      "phase_reason": "为什么判断处于该阶段（40字以内）",
      "fund_keywords": ["基金筛选关键词1", "关键词2", "关键词3"],
      "confidence": 0.0-1.0之间的数值,
      "time_horizon": "3-6个月",
      "catalyst": "未来1-2个月可能出现的催化剂事件"
    }}
  ],
  "echelon_summary": {{
    "first_echelon": "第一梯队的整体特征描述（30字以内）",
    "second_echelon": "第二梯队与第一梯队的差距在哪里（30字以内）",
    "watch_list": "当前不满足主线条件但值得跟踪的方向（30字以内）"
  }},
  "four_signals": [
    {{
      "name": "供需缺口",
      "status": "green/yellow/red",
      "detail": "基于四维度分析后的供需缺口判断（60字以内）",
      "affected_sectors": ["受影响的板块1", "板块2"]
    }},
    {{
      "name": "产能投产节奏",
      "status": "green/yellow/red",
      "detail": "产能周期的当前阶段分析（60字以内）",
      "affected_sectors": ["受影响的板块1", "板块2"]
    }},
    {{
      "name": "资金方向",
      "status": "green/yellow/red",
      "detail": "结合四维度中资金流向的分析（60字以内）",
      "affected_sectors": ["受影响的板块1", "板块2"]
    }},
    {{
      "name": "板块地位",
      "status": "green/yellow/red",
      "detail": "各板块在市场中相对地位的分析（60字以内）",
      "affected_sectors": ["受影响的板块1", "板块2"]
    }}
  ],
  "key_risk": {{
    "risk_name": "最需要关注的风险点名称",
    "risk_detail": "该风险如果发生会如何影响主线（60字以内）",
    "severity": "high/medium"
  }},
  "observation_indicator": {{
    "indicator_name": "未来1个月内可验证的观察指标",
    "what_to_watch": "具体观察什么数据/事件（50字以内）",
    "bullish_scenario": "如果指标偏多意味着什么（30字以内）",
    "bearish_scenario": "如果指标偏空意味着什么（30字以内）"
  }},
  "hold_discipline": [
    {{
      "rule": "持有纪律名称",
      "description": "具体操作规范（50字以内）",
      "trigger_condition": "触发条件"
    }}
  ],
  "sell_signals": [
    {{
      "signal": "卖出信号名称",
      "description": "信号描述（50字以内）",
      "severity": "high/medium/low"
    }}
  ]
}}

要求：
1. 必须是合法的JSON格式
2. mainline_ranking 不超过3条，按梯队优先级排序，每条都必须有 phase 判断
3. hold_discipline 至少返回4条纪律
4. sell_signals 至少返回3条信号
5. fund_keywords 要具体到板块/行业名称，可用于匹配基金
6. 主线判断必须交叉验证四维度分析，不可孤立推导
7. 梯队划分要有区分度——第一梯队是立刻可配置的强主线，第二梯队是待验证的备选方向"""


class MarketAnalysisService:
    """AI 驱动的市场分析服务 — 战略层 + 战术层"""

    def __init__(self, db, rule_engine, fund_service=None):
        self.db = db
        self.collection = db["market_analysis"]
        self.rule_engine = rule_engine
        self.fund_service = fund_service

    async def analyze_strategy_layer(self, user_id: str) -> Dict[str, Any]:
        """AI 驱动战略层分析"""
        if not deepseek_enabled():
            return {"enabled": False, "error": "DeepSeek未启用"}

        params = await self.rule_engine.get_params(user_id)
        kondratiev_phase = params.get("kondratiev_phase", "繁荣期")
        market_context = self._build_market_context()

        prompt = STRATEGY_PROMPT.format(
            current_date=date.today().strftime("%Y年%m月%d日"),
            kondratiev_phase=kondratiev_phase,
            market_context=market_context
        )

        logger.info(f"触发战略层AI分析，用户={user_id}, 康波阶段={kondratiev_phase}")
        result = await call_deepseek_json(prompt, temperature=0.3, max_tokens=3000)

        if result.get("error"):
            logger.error(f"战略层分析失败: {result.get('error')}")

        await self._save_analysis(user_id, "strategy", result)
        return result

    async def analyze_tactics_layer(self, user_id: str) -> Dict[str, Any]:
        """AI 驱动战术层分析"""
        if not deepseek_enabled():
            return {"enabled": False, "error": "DeepSeek未启用"}

        # 获取缓存的战略层结果作为输入上下文
        strategy_cached = await self._get_cached_analysis(user_id, "strategy")
        strategy_context = self._format_strategy_context(strategy_cached)
        fund_sector_summary = await self._build_fund_sector_summary()

        prompt = TACTICS_PROMPT.format(
            current_date=date.today().strftime("%Y年%m月%d日"),
            strategy_context=strategy_context,
            fund_sector_summary=fund_sector_summary
        )

        logger.info(f"触发战术层AI分析，用户={user_id}")
        result = await call_deepseek_json(prompt, temperature=0.3, max_tokens=3000)

        if result.get("error"):
            logger.error(f"战术层分析失败: {result.get('error')}")
            await self._save_analysis(user_id, "tactics", result)
            return result

        # 匹配基金代码
        mainline = result.get("mainline_ranking", [])
        for item in mainline:
            keywords = item.get("fund_keywords", [])
            if keywords:
                item["matched_funds"] = await self._match_funds(keywords)

        # 也为产业链匹配基金
        if result.get("enabled"):
            industry_chain = strategy_cached.get("data", {}).get("industry_chain", []) if strategy_cached else []
        else:
            industry_chain = []
        for chain in industry_chain:
            keywords = chain.get("fund_keywords", [])
            if keywords and "matched_funds" not in chain:
                chain["matched_funds"] = await self._match_funds(keywords)

        result["industry_chain_with_funds"] = industry_chain

        await self._save_analysis(user_id, "tactics", result)
        return result

    async def analyze_all(self, user_id: str) -> Dict[str, Any]:
        """并行触发战略+战术分析"""
        if not deepseek_enabled():
            return {"enabled": False, "error": "DeepSeek未启用"}

        import asyncio
        strategy_task = self.analyze_strategy_layer(user_id)
        tactics_task = self.analyze_tactics_layer(user_id)
        strategy_result, tactics_result = await asyncio.gather(strategy_task, tactics_task)

        return {
            "enabled": True,
            "strategy": strategy_result,
            "tactics": tactics_result,
            "generated_at": datetime.now(timezone.utc).isoformat()
        }

    async def get_cached_analysis(self, user_id: str, analysis_type: str) -> Optional[Dict[str, Any]]:
        """获取今日缓存的分析结果"""
        return await self._get_cached_analysis(user_id, analysis_type)

    async def _get_cached_analysis(self, user_id: str, analysis_type: str) -> Optional[Dict[str, Any]]:
        today = date.today().isoformat()
        doc = await self.collection.find_one({
            "user_id": user_id,
            "analysis_type": analysis_type,
            "analysis_date": today
        })
        if doc:
            doc["_id"] = str(doc["_id"])
            return doc
        return None

    async def _save_analysis(self, user_id: str, analysis_type: str, data: Dict[str, Any]) -> None:
        """保存分析结果到 MongoDB"""
        today = date.today().isoformat()
        try:
            await self.collection.update_one(
                {"user_id": user_id, "analysis_type": analysis_type, "analysis_date": today},
                {"$set": {
                    "data": data,
                    "generated_at": datetime.now(timezone.utc),
                    "enabled": data.get("enabled", True)
                }},
                upsert=True
            )
        except Exception as e:
            logger.warning(f"缓存分析结果失败 ({analysis_type}): {e}")

    async def _match_funds(self, keywords: List[str], top_n: int = 5) -> List[Dict[str, Any]]:
        """按关键词从基金库匹配基金代码"""
        funds = await self._get_fund_list()
        if not funds:
            return []

        matched = []
        for fund in funds:
            name = fund.get("name", "")
            sector = fund.get("sector", "")
            fund_type = fund.get("fund_type", "")
            search_text = f"{name} {sector} {fund_type}"

            score = 0
            for kw in keywords:
                if kw in name:
                    score += 3
                if kw in sector:
                    score += 2
                if kw in fund_type:
                    score += 1
                if kw in search_text:
                    score += 1

            if score > 0:
                matched.append({
                    "code": fund.get("code", ""),
                    "name": fund.get("name", ""),
                    "sector": fund.get("sector", ""),
                    "fund_type": fund.get("fund_type", ""),
                    "return_1y": fund.get("return_1y"),
                    "return_6m": fund.get("return_6m"),
                    "match_score": score
                })

        matched.sort(key=lambda x: (x["match_score"], x.get("return_1y") or -999), reverse=True)
        return matched[:top_n]

    async def _get_fund_list(self) -> List[Dict[str, Any]]:
        """获取全量基金列表"""
        if self.fund_service:
            try:
                return await self.fund_service.akshare.get_fund_list()
            except Exception as e:
                logger.error(f"获取基金列表失败: {e}")
                return []
        return []

    def _build_market_context(self) -> str:
        """构建市场背景信息文本"""
        today = date.today()
        return f"""
- 当前时间：{today.strftime('%Y年%m月%d日')}，处于{today.month}月，{'一' if today.month <= 3 else '二' if today.month <= 6 else '三' if today.month <= 9 else '四'}季度
- 宏观经济背景：中国经济正处于结构调整期，新质生产力是政策主线
- 产业趋势：AI/数字经济、新能源/碳中和、半导体/自主可控是三大长期主线
- 政策方向：财政政策积极、货币政策稳健偏松
- 监管环境：资本市场改革深化，注册制全面实施
"""

    def _format_strategy_context(self, strategy_doc: Optional[Dict]) -> str:
        """格式化战略层分析结果供战术层使用"""
        if not strategy_doc:
            return "暂无战略层分析结果，请基于当前宏观经济环境进行独立判断。"

        data = strategy_doc.get("data", {})
        if data.get("error"):
            return f"战略层分析失败: {data.get('error')}"

        lines = []
        kc = data.get("kondratiev_cycle", {})
        if kc:
            lines.append(f"康波周期阶段: {kc.get('current_phase', '未知')}")
            lines.append(f"阶段描述: {kc.get('phase_description', '')}")

        chains = data.get("industry_chain", [])
        if chains:
            lines.append("产业链分析:")
            for c in chains:
                lines.append(f"  - {c.get('name', '')}: {c.get('analysis', '')} (信号:{c.get('signal', '')})")

        cj = data.get("current_judgment", {})
        if cj:
            lines.append(f"当前判断: {cj.get('core_logic', '')} (置信度:{cj.get('confidence', '')})")

        risks = data.get("risk_alerts", [])
        if risks:
            lines.append("风险提示:")
            for r in risks:
                lines.append(f"  - {r}")

        return "\n".join(lines)

    async def _build_fund_sector_summary(self) -> str:
        """构建基金库赛道分布概况"""
        funds = await self._get_fund_list()
        if not funds:
            return "暂无基金库数据"

        sector_count: Dict[str, int] = {}
        for f in funds:
            sector = f.get("sector", "其他")
            sector_count[sector] = sector_count.get(sector, 0) + 1

        top_sectors = sorted(sector_count.items(), key=lambda x: x[1], reverse=True)[:20]
        lines = [f"基金总数: {len(funds)}"]
        lines.append("主要赛道分布:")
        for sector, count in top_sectors:
            lines.append(f"  - {sector}: {count}只基金")
        return "\n".join(lines)
