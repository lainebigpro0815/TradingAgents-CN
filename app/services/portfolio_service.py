"""持仓管理服务 + 穿透分析 + 建议引擎"""
import logging
from typing import Dict, Any, List
from datetime import datetime, timezone

from app.utils.llm_utils import call_deepseek_json, deepseek_enabled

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
            "add_date": datetime.now(timezone.utc),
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
            return {"total_value": 0, "underlying_stocks": [], "industry_exposure": [], "fund_overlap": [], "stocks": [], "summary": {"total_funds": 0, "total_stocks": 0, "total_value": 0}}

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

        all_stock_codes = set()
        frontend_stocks = []
        for s in stocks[:20]:
            all_stock_codes.add(s["stock_code"])
            frontend_stocks.append({
                "stock_code": s["stock_code"],
                "stock_name": s["stock_name"],
                "ratio": s["total_weight"],
                "source_funds": s["source_funds"],
            })

        penetration_data = {
            "total_value": total_value,
            "underlying_stocks": stocks[:20],
            "industry_exposure": [],
            "fund_overlap": overlaps,
            "concentration_risk": concentration_risk,
            "stocks": frontend_stocks,
            "summary": {
                "total_funds": len(items),
                "total_stocks": len(all_stock_codes),
                "total_value": total_value,
            },
        }

        # 异步调用 DeepSeek 增强分析（不阻塞主流程）
        llm_analysis = await self._analyze_penetration_with_llm(penetration_data)
        penetration_data["llm_analysis"] = llm_analysis

        return penetration_data

    async def _analyze_penetration_with_llm(self, penetration_data: Dict[str, Any]) -> Dict[str, Any]:
        """使用 DeepSeek LLM 进行多维度穿透分析"""
        if not deepseek_enabled():
            return {"enabled": False, "message": "DeepSeek 未启用或未配置"}

        stocks = penetration_data.get("stocks", [])
        overlaps = penetration_data.get("fund_overlap", [])
        total_value = penetration_data.get("total_value", 0)
        summary = penetration_data.get("summary", {})

        stocks_text = "\n".join([
            f"- {s['stock_name']}({s['stock_code']}) 占比{s.get('ratio', 0):.2f}%，来源: {', '.join(s.get('source_funds', []))}"
            for s in stocks[:20]
        ]) if stocks else "无数据"

        overlaps_text = "\n".join([
            f"- {o['fund_a']} 与 {o['fund_b']} 重叠度{o.get('similarity', 0):.1f}%，共同: {', '.join(o.get('common_stocks', []))}"
            for o in overlaps[:10]
        ]) if overlaps else "无显著重叠"

        prompt = f"""作为专业基金投资顾问，分析以下持仓穿透数据：

**组合概况：** {summary.get('total_funds', 0)}只基金，穿透{summary.get('total_stocks', 0)}只股票，市值{total_value:.0f}元

**重仓股票：**
{stocks_text}

**基金重叠：**
{overlaps_text}

返回JSON（只返回JSON，无其他文字）：
{{"concentration_risk":{{"level":"低/中/高","score":0-100,"detail":"分析单一股票和行业集中度"}},"overlap_analysis":{{"level":"低/中/高","score":0-100,"detail":"基金持仓雷同度分析"}},"diversification":{{"level":"优秀/良好/一般/较差","score":0-100,"detail":"分散化程度评估"}},"risk_assessment":{{"overall_risk":"低/中/高","key_risks":["风险1","风险2"],"detail":"整体风险评估"}},"rebalance_suggestions":[{{"action":"增持/减持/维持","target":"基金代码或股票","reason":"理由","priority":"高/中/低"}}],"summary":"100字内综合评价"}}"""

        return await call_deepseek_json(prompt, temperature=0.3, max_tokens=2000)

    async def get_advice(self, user_id: str) -> Dict[str, Any]:
        """生成逐基金操作建议 - 规则引擎 + DeepSeek大模型综合判断"""
        items = await self.list_items(user_id)
        penetration = await self.get_penetration(user_id)
        rule_results = await self.rule_engine.check_all(user_id, items, penetration)

        advice_list = []
        for item in items:
            reasons = []
            action = "持有"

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

        # 构建前端兼容字段
        risks_list = []
        suggestions_list = []
        for a in advice_list:
            for reason in a["reasons"]:
                if "风险" in reason or "预警" in reason or "超过" in reason or "重叠" in reason:
                    risks_list.append(f"[{a['fund_name']}] {reason}")
            if a["action"] != "持有":
                suggestions_list.append(f"[{a['fund_name']}] 建议{a['action']}，置信度 {a['confidence']:.0%}")

        if penetration.get("concentration_risk"):
            risks_list.append(penetration["concentration_risk"])

        advice_text = f"共 {len(items)} 只基金，"
        action_counts = {"加仓": 0, "减仓": 0, "清仓": 0, "持有": 0}
        for a in advice_list:
            action_counts[a["action"]] = action_counts.get(a["action"], 0) + 1
        parts = [f"{v}只{a}" for a, v in action_counts.items() if v > 0]
        advice_text += "，".join(parts) + f"。整体风险: {overall_risk}"

        # DeepSeek大模型增强建议
        llm_advice = await self._get_llm_advice(items, penetration, rule_results)

        return {
            "items": advice_list,
            "overall_risk": overall_risk,
            "summary": f"共 {len(items)} 只基金，穿透后风险: {overall_risk}",
            "generated_at": datetime.now(timezone.utc),
            "advice": advice_text,
            "risks": risks_list,
            "suggestions": suggestions_list,
            "llm_advice": llm_advice,
        }

    async def analyze_portfolio_multi_agent(self, user_id: str) -> Dict[str, Any]:
        """多智能体辩论分析整个投资组合"""
        items = await self.list_items(user_id)
        if not items:
            return {"enabled": deepseek_enabled(), "message": "暂无持仓数据"}

        if not deepseek_enabled():
            return {"enabled": False, "message": "DeepSeek未启用"}

        fund_summaries = []
        all_holdings = []
        for item in items:
            fund_info = await self.fund_service.get_fund_info(item["fund_code"])
            holdings = await self.fund_service.get_fund_holdings(item["fund_code"])
            sector = fund_info.get("sector", "") or fund_info.get("fund_type", "")
            fund_summaries.append({
                "code": item["fund_code"],
                "name": item.get("fund_name", ""),
                "amount": item.get("amount", 0),
                "type": fund_info.get("fund_type", ""),
                "sector": sector,
                "top_holdings": holdings[:5] if holdings else [],
            })
            for h in holdings[:5]:
                all_holdings.append({
                    "stock_code": h.get("stock_code", ""),
                    "stock_name": h.get("stock_name", ""),
                    "ratio": h.get("ratio", 0),
                    "from_fund": item.get("fund_name", item["fund_code"]),
                    "fund_amount": item.get("amount", 0),
                })

        if not fund_summaries:
            return {"enabled": True, "message": "暂无持仓明细数据"}

        total_amount = sum(item.get("amount", 0) for item in items)
        stock_agg: Dict[str, Dict] = {}
        for h in all_holdings:
            code = h["stock_code"]
            if not code:
                continue
            weight = h["ratio"] * h["fund_amount"] / total_amount if total_amount > 0 else 0
            if code in stock_agg:
                stock_agg[code]["weight"] += weight
                if h["from_fund"] not in stock_agg[code]["funds"]:
                    stock_agg[code]["funds"].append(h["from_fund"])
            else:
                stock_agg[code] = {"name": h["stock_name"], "weight": weight, "funds": [h["from_fund"]]}

        top_stocks = sorted(stock_agg.values(), key=lambda x: x["weight"], reverse=True)[:10]

        funds_text = "\n".join([
            f"{j+1}. {f['name']}({f['code']}) 金额{f['amount']:.0f}元 赛道:{f['sector']} 重仓:{', '.join(h['stock_name'] for h in f['top_holdings'][:3])}"
            for j, f in enumerate(fund_summaries)
        ])
        stocks_text = "\n".join([
            f"{j+1}. {s['name']} 穿透占比{s['weight']:.2f}% 来源基金:{', '.join(s['funds'])}"
            for j, s in enumerate(top_stocks)
        ])

        prompt = f"""模拟专业多智能体投资委员会，对以下投资组合进行多维度辩论分析：

**组合概况：** {len(items)}只基金，总市值{total_amount:.0f}元

**持仓基金：**
{funds_text}

**穿透后重仓股TOP10：**
{stocks_text}

你需要模拟以下5个角色依次发表观点，最后给出综合判断：

1. **市场分析师**：分析整体持仓的宏观环境和行业趋势，基金覆盖了哪些赛道，行业分散度
2. **基本面分析师**：评估穿透后核心持仓股票的质量、估值水平、盈利能力
3. **技术分析师**：判断主要持仓基金和股票的技术面走势
4. **风险分析师**：识别集中度风险、行业风险、流动性风险
5. **策略师**：综合以上观点，给出配置和调仓操作建议

返回JSON（只返回JSON，无其他文字）：
{{"agents":{{"market_analyst":"市场分析师观点200字","fundamental_analyst":"基本面分析师观点200字","technical_analyst":"技术面分析师观点200字","risk_analyst":"风险分析师观点200字","strategist":"策略师综合观点200字"}},"consensus":"bullish/neutral/bearish","confidence":0-100,"score":-100到+100,"strengths":["组合优势1","优势2"],"weaknesses":["组合劣势1","劣势2"],"recommendation":"综合调仓建议200字","risk_level":"低/中/高"}}"""

        result = await call_deepseek_json(prompt, temperature=0.5, max_tokens=4000)
        result["fund_count"] = len(items)
        result["total_amount"] = total_amount
        return result

    async def analyze_portfolio_news(self, user_id: str) -> Dict[str, Any]:
        """获取持仓相关的最新资讯，判断多空情绪，给出增减仓建议"""
        enabled = deepseek_enabled()

        items = await self.list_items(user_id)
        if not items:
            return {"enabled": enabled, "message": "暂无持仓数据", "news": []}

        # 收集穿透后的重仓股代码
        stock_codes_set = set()
        fund_stock_map: Dict[str, List[str]] = {}
        total_amount = sum(i.get("amount", 0) for i in items)
        stock_with_name: Dict[str, str] = {}

        for item in items:
            holdings = await self.fund_service.get_fund_holdings(item["fund_code"])
            for h in holdings[:5]:
                code = h.get("stock_code", "")
                if not code:
                    continue
                stock_codes_set.add(code)
                stock_with_name[code] = h.get("stock_name", code)
                if code not in fund_stock_map:
                    fund_stock_map[code] = []
                fund_stock_map[code].append(item.get("fund_name", item["fund_code"]))

        if not stock_codes_set:
            return {"enabled": enabled, "message": "暂无持仓明细数据", "news": []}

        # 批量获取股票新闻
        stock_codes = list(stock_codes_set)
        news_provider = self.fund_service.akshare
        all_news_map = await news_provider.get_stock_news_batch(stock_codes)

        # 汇总所有新闻
        all_news = []
        for code, news_list in all_news_map.items():
            for n in news_list[:5]:
                all_news.append({
                    "stock_code": code,
                    "stock_name": stock_with_name.get(code, code),
                    "title": n.get("title", ""),
                    "content": n.get("content", ""),
                    "date": n.get("date", ""),
                    "source": n.get("source", ""),
                    "url": n.get("url", ""),
                })

        if not all_news:
            return {"enabled": enabled, "message": "未找到相关资讯", "news": [], "fund_count": len(items), "stock_count": len(stock_codes_set)}

        # 如果启用了DeepSeek，进行LLM多空分析
        llm_result = None
        if enabled:
            news_text = "\n".join([
                f"{j+1}. [{n['date']}] {n['stock_name']}({n['stock_code']}) - {n['title']}"
                for j, n in enumerate(all_news[:30])
            ])

            funds_text = "\n".join([f"- {i.get('fund_name', '')}({i['fund_code']}) 金额{i.get('amount',0):.0f}元" for i in items])

            prompt = f"""作为专业基金投资顾问，分析以下资讯对持仓的影响：

**当前持仓：**
{funds_text}

**最新资讯（共{len(all_news[:30])}条）：**
{news_text}

请判断每条资讯对持仓基金的多空影响，并给出综合增减仓建议。

返回JSON（只返回JSON，无其他文字）：
{{"overall_sentiment":"bullish/bearish/neutral","sentiment_score":-100到+100,"summary":"100字内整体判断","news_analysis":[{{"news_index":资讯序号,"sentiment":"bullish/bearish/neutral","impact":"高/中/低","affected_funds":["基金名称"],"reason":"15字判断理由"}}],"trading_advice":{{"direction":"增仓/减仓/持有","confidence":0-100,"detail":"50字操作建议"}},"key_points":["要点1","要点2"],"risk_alerts":["风险提示1"]}}"""

            llm_result = await call_deepseek_json(prompt, temperature=0.3, max_tokens=3000)

        return {
            "enabled": enabled,
            "fund_count": len(items),
            "stock_count": len(stock_codes_set),
            "total_amount": total_amount,
            "news": all_news[:30],
            "llm_analysis": llm_result,
        }

    async def _get_llm_advice(self, items: List[Dict], penetration: Dict, rule_results: List[Dict]) -> Dict[str, Any]:
        """使用DeepSeek大模型生成智能投资建议"""
        if not deepseek_enabled():
            return {"enabled": False, "message": "DeepSeek未启用"}

        if not items:
            return {"enabled": False, "message": "无持仓数据"}

        triggered_rules = [r for r in rule_results if r.get("triggered")]
        rules_text = "\n".join([f"- {r['rule_name']}: {r.get('detail', '')}" for r in triggered_rules]) if triggered_rules else "无规则触发"

        holdings_text = "\n".join([f"- {i['fund_code']} {i.get('fund_name', '')} 金额{i.get('amount', 0)}元" for i in items])

        stocks = penetration.get("stocks", [])
        top_stocks = stocks[:5]
        stocks_text = "\n".join([f"- {s['stock_name']}({s['stock_code']}) 穿透占比{s.get('ratio', 0):.2f}%" for s in top_stocks]) if top_stocks else "无"

        prompt = f"""作为资深基金投资顾问，基于以下数据给出专业投资建议：

**持仓概览：**
{holdings_text}

**穿透重仓股TOP5：**
{stocks_text}

**规则触发：**
{rules_text}

请从以下维度给出建议并返回JSON（只返回JSON，无其他文字）：
{{"portfolio_score":0-100的组合评分,"risk_assessment":{{"level":"低/中/高","detail":"风险评估100字"}},"market_outlook":"市场展望100字","allocation_advice":{{"current_issues":["问题1","问题2"],"suggested_adjustments":[{{"fund":"基金代码","action":"增持/减持/维持","ratio_change":"+/-百分比","reason":"理由"}}]}},"timing_advice":"择时建议80字","key_warnings":["风险提示1","风险提示2"],"summary":"150字综合投资总结"}}"""

        return await call_deepseek_json(prompt, temperature=0.4, max_tokens=3000)
