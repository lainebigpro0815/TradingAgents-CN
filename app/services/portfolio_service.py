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

    @staticmethod
    def _trading_day_return(navs: list, trading_days: int) -> float | None:
        """基于交易日计算周期涨跌幅，净值列表本身已排除非交易日"""
        if not navs or len(navs) < trading_days + 1:
            return None
        cur_nav = navs[-1].get("unit_nav")
        prev_nav = navs[-(trading_days + 1)].get("unit_nav")
        if cur_nav is None or prev_nav is None or prev_nav == 0:
            return None
        return round((cur_nav - prev_nav) / prev_nav * 100, 2)

    @staticmethod
    def _calc_nav_changes(navs: list) -> Dict[str, Any]:
        """从净值列表计算周期涨跌幅（基于交易日）和连涨连跌天数"""
        if not navs or len(navs) < 2:
            return {}
        values = [n["unit_nav"] for n in navs if n.get("unit_nav") is not None]

        up = down = 0
        for i in range(len(values) - 1, 0, -1):
            if values[i] > values[i - 1]:
                if down == 0:
                    up += 1
                else:
                    break
            elif values[i] < values[i - 1]:
                if up == 0:
                    down += 1
                else:
                    break
            else:
                break

        return {
            "ret_1d": PortfolioService._trading_day_return(navs, 1),
            "ret_2d": PortfolioService._trading_day_return(navs, 2),
            "ret_3d": PortfolioService._trading_day_return(navs, 3),
            "ret_5d": PortfolioService._trading_day_return(navs, 5),
            "ret_20d": PortfolioService._trading_day_return(navs, 20),
            "consecutive_up": up,
            "consecutive_down": down,
        }

    # 基金板块→关联指数映射（按关键词长度降序，优先精确匹配）
    SECTOR_INDEX_MAP = [
        ("半导体材料设备", "sh000688"),
        ("半导体设备", "sh000688"),
        ("半导体材料", "sh000688"),
        ("先进制造", "sh000688"),
        ("集成电路", "sh000688"),
        ("科创50", "sh000688"),
        ("科创板", "sh000688"),
        ("科创", "sh000688"),
        ("半导体", "sh000688"),
        ("芯片", "sh000688"),
        ("人工智能", "sh000688"),
        ("AI", "sh000688"),
        ("数字经济", "sh000688"),
        ("新能源车", "sz399001"),
        ("新能源汽车", "sz399001"),
        ("光伏", "sz399001"),
        ("锂电池", "sz399001"),
        ("新能源", "sz399001"),
        ("创新药", "sz399006"),
        ("医疗器械", "sz399006"),
        ("医药", "sz399006"),
        ("医疗", "sz399006"),
        ("生物医药", "sz399006"),
        ("白酒", "sh000001"),
        ("食品饮料", "sh000001"),
        ("消费", "sh000001"),
        ("军工", "sz399967"),
        ("国防军工", "sz399967"),
        ("航空航天", "sz399967"),
        ("银行", "sz399986"),
        ("金融", "sz399986"),
        ("券商", "sh000001"),
        ("证券", "sh000001"),
        ("保险", "sh000001"),
        ("煤炭", "sh000001"),
        ("钢铁", "sh000001"),
        ("有色金属", "sh000001"),
        ("稀土", "sh000001"),
        ("电力", "sh000001"),
        ("房地产", "sh000001"),
        ("基建", "sh000001"),
        ("通信", "sz399006"),
        ("5G", "sz399006"),
        ("计算机", "sz399006"),
        ("软件", "sz399006"),
        ("云计算", "sz399006"),
        ("大数据", "sz399006"),
        ("游戏", "sz399006"),
        ("传媒", "sz399006"),
    ]

    @staticmethod
    def _parse_sina_index(text: str) -> Dict[str, Any] | None:
        """解析新浪指数数据: var hq_str_xxx="名称,当前,昨收,..."; """
        import re
        match = re.search(r'"([^"]*)"', text)
        if not match:
            return None
        fields = match.group(1).split(",")
        if len(fields) < 3:
            return None
        name = fields[0]
        current = float(fields[1]) if fields[1] else 0
        prev_close = float(fields[2]) if fields[2] else 0
        pct = round((current - prev_close) / prev_close * 100, 2) if prev_close != 0 else 0
        return {"name": name, "current": current, "prev_close": prev_close, "change_pct": pct}

    async def get_portfolio_nav(self, user_id: str) -> Dict[str, Any]:
        """获取持仓基金最新净值、估算净值和关联板块涨跌"""
        import asyncio, aiohttp

        items = await self.list_items(user_id)
        if not items:
            return {"items": [], "total_market_value": 0, "total_cost": 0, "total_pnl": 0, "total_pnl_pct": 0}

        # 收集需要查询的指数代码
        index_codes = set()
        for item in items:
            fund_name = item.get("fund_name", "")
            fund_type = item.get("fund_type", "")
            for keyword, idx_code in PortfolioService.SECTOR_INDEX_MAP:
                if keyword in fund_name or keyword in fund_type:
                    index_codes.add(idx_code)
                    break

        # 批量获取指数行情
        index_data: Dict[str, Dict] = {}
        if index_codes:
            codes_str = ",".join(index_codes)
            try:
                async with aiohttp.ClientSession() as session:
                    async with session.get(
                        f"http://hq.sinajs.cn/list={codes_str}",
                        headers={"Referer": "https://finance.sina.com.cn"},
                        timeout=aiohttp.ClientTimeout(total=5),
                    ) as resp:
                        raw = await resp.text()
                for line in raw.strip().split("\n"):
                    if "=" in line:
                        code = line.split("=")[0].strip().replace("var hq_str_", "")
                        parsed = PortfolioService._parse_sina_index(line)
                        if parsed:
                            index_data[code] = parsed
            except Exception:
                logger.warning("获取指数行情失败")

        async def fetch_nav(item):
            navs = []
            estimated = {}
            try:
                nav_data = await self.fund_service.get_fund_nav(item["fund_code"])
                navs = nav_data.get("navs", [])
                latest_nav = navs[-1]["unit_nav"] if navs else None
                latest_date = navs[-1]["date"] if navs else None
            except Exception:
                latest_nav = None
                latest_date = None

            # 获取当日估算净值
            try:
                estimated = await self.fund_service.get_fund_estimated_nav(item["fund_code"])
            except Exception:
                estimated = {}

            # 查找关联板块指数
            fund_name = item.get("fund_name", "")
            fund_type = item.get("fund_type", "")
            sector_name = None
            sector_index = None
            for keyword, idx_code in PortfolioService.SECTOR_INDEX_MAP:
                if keyword in fund_name or keyword in fund_type:
                    sector_name = keyword
                    sector_index = index_data.get(idx_code)
                    break

            result = {
                "_id": str(item["_id"]),
                "fund_code": item["fund_code"],
                "fund_name": item["fund_name"],
                "amount": item.get("amount", 0),
                "cost_price": item.get("cost_price"),
                "shares": item.get("shares"),
                "latest_nav": latest_nav,
                "latest_nav_date": latest_date,
                "estimated_nav": estimated.get("estimated_nav"),
                "estimated_change_pct": estimated.get("estimated_change_pct"),
                "estimate_time": estimated.get("estimate_time"),
                "sector_name": sector_name,
                "sector_index_name": sector_index.get("name") if sector_index else None,
                "sector_index_change_pct": sector_index.get("change_pct") if sector_index else None,
            }

            if latest_nav and item.get("shares") and item.get("cost_price"):
                result["market_value"] = round(latest_nav * item["shares"], 2)
                result["pnl"] = round((latest_nav - item["cost_price"]) * item["shares"], 2)
                result["pnl_pct"] = round((latest_nav - item["cost_price"]) / item["cost_price"] * 100, 2)
            else:
                result["market_value"] = None
                result["pnl"] = None
                result["pnl_pct"] = None

            # 附加周期涨跌幅和连涨连跌
            result.update(PortfolioService._calc_nav_changes(navs))
            return result

        nav_items = await asyncio.gather(*[fetch_nav(item) for item in items])

        total_market_value = sum(ni["market_value"] for ni in nav_items if ni["market_value"])
        total_cost = sum(
            ni["cost_price"] * ni["shares"]
            for ni in nav_items
            if ni["cost_price"] and ni["shares"]
        )
        total_pnl = total_market_value - total_cost if total_cost else 0
        total_pnl_pct = round(total_pnl / total_cost * 100, 2) if total_cost else 0

        return {
            "items": nav_items,
            "total_market_value": round(total_market_value, 2),
            "total_cost": round(total_cost, 2),
            "total_pnl": round(total_pnl, 2),
            "total_pnl_pct": total_pnl_pct,
        }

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

    async def analyze_portfolio_multi_agent_with_news(self, user_id: str) -> Dict[str, Any]:
        """新闻驱动的多智能体辩论分析 — 获取最新资讯后让各角色结合新闻数据做判断"""
        items = await self.list_items(user_id)
        if not items:
            return {"enabled": deepseek_enabled(), "message": "暂无持仓数据"}

        if not deepseek_enabled():
            return {"enabled": False, "message": "DeepSeek未启用"}

        total_amount = sum(item.get("amount", 0) for item in items)

        # 第一步: 收集持仓基金的底层股票 + 获取资讯
        stock_codes_set: set = set()
        fund_stock_map: Dict[str, List[str]] = {}
        stock_with_name: Dict[str, str] = {}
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
                code = h.get("stock_code", "")
                if not code:
                    continue
                stock_codes_set.add(code)
                stock_with_name[code] = h.get("stock_name", code)
                if code not in fund_stock_map:
                    fund_stock_map[code] = []
                fund_stock_map[code].append(item.get("fund_name", item["fund_code"]))
                all_holdings.append({
                    "stock_code": code,
                    "stock_name": h.get("stock_name", ""),
                    "ratio": h.get("ratio", 0),
                    "from_fund": item.get("fund_name", item["fund_code"]),
                    "fund_amount": item.get("amount", 0),
                })

        if not fund_summaries:
            return {"enabled": True, "message": "暂无持仓明细数据"}

        # 第二步: 批量获取新闻
        stock_codes = list(stock_codes_set)
        news_provider = self.fund_service.akshare
        all_news_map = await news_provider.get_stock_news_batch(stock_codes)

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

        # 第三步: 聚合穿透股TOP10
        stock_agg: Dict[str, Dict] = {}
        for h in all_holdings:
            code = h["stock_code"]
            weight = h["ratio"] * h["fund_amount"] / total_amount if total_amount > 0 else 0
            if code in stock_agg:
                stock_agg[code]["weight"] += weight
                if h["from_fund"] not in stock_agg[code]["funds"]:
                    stock_agg[code]["funds"].append(h["from_fund"])
            else:
                stock_agg[code] = {"name": h["stock_name"], "weight": weight, "funds": [h["from_fund"]]}

        top_stocks = sorted(stock_agg.values(), key=lambda x: x["weight"], reverse=True)[:10]

        # 第四步: 构建增强版多智能体 prompt（含新闻数据）
        funds_text = "\n".join([
            f"{j+1}. {f['name']}({f['code']}) 金额{f['amount']:.0f}元 赛道:{f['sector']} 重仓:{', '.join(h['stock_name'] for h in f['top_holdings'][:3])}"
            for j, f in enumerate(fund_summaries)
        ])
        stocks_text = "\n".join([
            f"{j+1}. {s['name']} 穿透占比{s['weight']:.2f}% 来源基金:{', '.join(s['funds'])}"
            for j, s in enumerate(top_stocks)
        ])

        news_text = ""
        if all_news:
            news_items_for_prompt = all_news[:30]
            news_text = "\n".join([
                f"{j+1}. [{n['date']}] {n['stock_name']}({n['stock_code']}) - {n['title']}"
                for j, n in enumerate(news_items_for_prompt)
            ])

        prompt = f"""模拟专业多智能体投资委员会，结合最新财经资讯对以下投资组合进行深度辩论分析：

**组合概况：** {len(items)}只基金，总市值{total_amount:.0f}元

**持仓基金：**
{funds_text}

**穿透后重仓股TOP10：**
{stocks_text}

**最新财经资讯（{len(all_news[:30]) if all_news else 0}条）：**
{news_text if news_text else "暂无最新资讯"}

你需要模拟以下5个角色依次发表观点，每个角色必须结合上述资讯数据分析多空影响，最后给出综合判断：

1. **市场分析师**：结合资讯判断宏观环境、行业轮动和政策风向，分析持仓覆盖的赛道是否受益于当前趋势
2. **基本面分析师**：结合资讯评估核心持仓股票是否受利好/利空消息影响，判断盈利预期变化
3. **技术分析师**：结合资讯事件判断主要持仓基金和股票的短期走势信号，识别关键支撑阻力位
4. **风险分析师**：从资讯中识别潜在风险因素（政策变动、行业调控、流动性风险、集中度风险等）
5. **策略师**：综合以上4个角色的分析和资讯多空信号，给出具体的配置调整和择时操作建议

返回JSON（只返回JSON，无其他文字）：
{{"news_sentiment":{{"overall":"bullish/bearish/neutral","score":-100到+100,"key_topics":["热点主题1","主题2","主题3"]}},"agents":{{"market_analyst":"市场分析师观点200字","fundamental_analyst":"基本面分析师观点200字","technical_analyst":"技术面分析师观点200字","risk_analyst":"风险分析师观点200字","strategist":"策略师综合观点200字"}},"consensus":"bullish/neutral/bearish","confidence":0-100,"score":-100到+100,"strengths":["组合优势1","优势2"],"weaknesses":["组合劣势1","劣势2"],"recommendation":"综合调仓建议200字","risk_level":"低/中/高"}}"""

        result = await call_deepseek_json(prompt, temperature=0.5, max_tokens=4000)
        result["fund_count"] = len(items)
        result["total_amount"] = total_amount
        result["news_count"] = len(all_news[:30])
        result["stock_count"] = len(stock_codes_set)
        return result

    async def _sync_nav_snapshots(self, fund_code: str) -> List[Dict[str, Any]]:
        """同步基金净值快照：拉取全量历史 → 提取最近30个交易日 → upsert到fund_nav_snapshots"""
        snapshots_col = self.db["fund_nav_snapshots"]

        try:
            nav_data = await self.fund_service.get_fund_nav(fund_code)
            navs = nav_data.get("navs", [])
        except Exception:
            navs = []

        if not navs:
            existing = await snapshots_col.find_one({"fund_code": fund_code})
            return existing["nav_snapshots"] if existing and existing.get("nav_snapshots") else []

        # 提取最近30个交易日，去重并按日期排序
        seen_dates = set()
        clean_snapshots = []
        for n in reversed(navs):
            date = n.get("date", "")
            unit_nav = n.get("unit_nav")
            if date and unit_nav is not None and date not in seen_dates:
                seen_dates.add(date)
                clean_snapshots.append({"date": date, "unit_nav": unit_nav})
        clean_snapshots.reverse()
        clean_snapshots = clean_snapshots[-30:]

        # 更新峰值净值
        existing = await snapshots_col.find_one({"fund_code": fund_code})
        peak_nav = existing.get("peak_nav", 0) if existing else 0
        peak_date = existing.get("peak_date", "") if existing else ""
        latest_nav = clean_snapshots[-1]["unit_nav"] if clean_snapshots else 0
        if latest_nav > peak_nav:
            peak_nav = latest_nav
            peak_date = clean_snapshots[-1]["date"]

        await snapshots_col.update_one(
            {"fund_code": fund_code},
            {"$set": {
                "nav_snapshots": clean_snapshots,
                "peak_nav": peak_nav,
                "peak_date": peak_date,
                "updated_at": datetime.now(timezone.utc),
            }},
            upsert=True,
        )

        return clean_snapshots

    @staticmethod
    def _calc_period_return(snapshots: List[Dict], trading_days: int) -> float | None:
        """从快照列表计算N交易日涨跌幅"""
        return PortfolioService._trading_day_return(snapshots, trading_days)

    @staticmethod
    def _check_trailing_stop(snapshots: List[Dict], peak_nav: float, stop_pct: float) -> tuple[bool, float, float]:
        """尾随止损检查：(最高净 - 当前净) / 最高净 >= 止损比例
        返回 (是否触发, 当前回落%, 更新后的peak_nav)"""
        if not snapshots:
            return False, 0, peak_nav
        today_nav = snapshots[-1]["unit_nav"]
        new_peak = max(peak_nav, today_nav)
        if new_peak == 0:
            return False, 0, new_peak
        drawdown = round((new_peak - today_nav) / new_peak * 100, 2)
        triggered = drawdown >= stop_pct
        return triggered, drawdown, new_peak

    async def evaluate_rules(self, user_id: str) -> Dict[str, Any]:
        """根据用户交易参数 + 真实净值变化评估每只持仓基金"""
        import asyncio
        params = await self.rule_engine.get_params(user_id)
        items = await self.list_items(user_id)
        if not items:
            return {"suggestions": [], "summary": {"total_suggestions": 0, "high_priority": 0, "checked_at": datetime.now(timezone.utc).isoformat()}}

        # 并行同步所有持仓基金的净值快照
        snapshots_map: Dict[str, List[Dict]] = {}
        async def sync_one(item):
            code = item["fund_code"]
            snapshots_map[code] = await self._sync_nav_snapshots(code)
        await asyncio.gather(*[sync_one(item) for item in items])

        # 获取当前市值分布
        nav_data = await self.get_portfolio_nav(user_id)
        nav_items = nav_data.get("items", [])
        total_market_value = nav_data.get("total_market_value", 0)

        snapshots_col = self.db["fund_nav_snapshots"]
        suggestions: List[Dict[str, Any]] = []

        for item in items:
            fund_id = str(item["_id"])
            fund_code = item["fund_code"]
            fund_name = item["fund_name"]
            snapshots = snapshots_map.get(fund_code, [])

            if len(snapshots) < 2:
                continue  # 数据不足，无法计算涨跌幅

            # 获取最新peak_nav
            doc = await snapshots_col.find_one({"fund_code": fund_code})
            peak_nav = doc.get("peak_nav", 0) if doc else 0

            # 计算周期涨跌幅（交易日计数）
            ret_1d = self._calc_period_return(snapshots, 1)
            ret_3d = self._calc_period_return(snapshots, 3)
            ret_2w = self._calc_period_return(snapshots, 10)

            # ---- 尾随止损（优先级最高）----
            stop_triggered = False
            for stop_name, stop_pct in [("A类止损", params["stop_loss_a"]), ("B类止损", params["stop_loss_b"]), ("C类止损", params["stop_loss_c"])]:
                triggered, drawdown, new_peak = self._check_trailing_stop(snapshots, peak_nav, stop_pct)
                if triggered:
                    suggestions.append({
                        "fund_id": fund_id, "fund_name": fund_name,
                        "rule": stop_name,
                        "condition": f"尾随止损：最高净值回落 ≥ {stop_pct}%",
                        "current": drawdown,
                        "threshold": stop_pct,
                        "action": "清仓", "severity": "high",
                        "detail": f"阶段最高净值{new_peak:.4f}，当前回落{drawdown:.1f}%，触及{stop_name}{stop_pct}%止损线，建议无条件清仓",
                    })
                    stop_triggered = True
                # 更新peak_nav（无论是否触发）
                if new_peak != peak_nav:
                    await snapshots_col.update_one(
                        {"fund_code": fund_code},
                        {"$set": {"peak_nav": new_peak, "peak_date": snapshots[-1]["date"]}},
                    )
                    peak_nav = new_peak
                if stop_triggered:
                    break

            if stop_triggered:
                continue  # 已触发止损，不再检查急涨/超限

            # ---- 单日急涨 ----
            if ret_1d is not None and ret_1d >= params["surge_1d_pct"]:
                suggestions.append({
                    "fund_id": fund_id, "fund_name": fund_name,
                    "rule": "单日急涨",
                    "condition": f"日涨幅 ≥ {params['surge_1d_pct']}%",
                    "current": ret_1d,
                    "threshold": params["surge_1d_pct"],
                    "action": "减仓", "severity": "medium",
                    "detail": f"{fund_name}日涨幅{ret_1d}%，超过{params['surge_1d_pct']}%阈值，建议减仓1/3",
                })

            # ---- 3日累计急涨 ----
            if ret_3d is not None and ret_3d >= params["surge_3d_pct"]:
                suggestions.append({
                    "fund_id": fund_id, "fund_name": fund_name,
                    "rule": "3日急涨",
                    "condition": f"3日涨幅 ≥ {params['surge_3d_pct']}%",
                    "current": ret_3d,
                    "threshold": params["surge_3d_pct"],
                    "action": "减仓", "severity": "medium",
                    "detail": f"{fund_name}3日累计涨幅{ret_3d}%，超过{params['surge_3d_pct']}%阈值，建议减仓1/3",
                })

            # ---- 2周累计急涨 ----
            if ret_2w is not None and ret_2w >= params["surge_2w_pct"]:
                suggestions.append({
                    "fund_id": fund_id, "fund_name": fund_name,
                    "rule": "2周急涨",
                    "condition": f"2周涨幅 ≥ {params['surge_2w_pct']}%",
                    "current": ret_2w,
                    "threshold": params["surge_2w_pct"],
                    "action": "减仓", "severity": "medium",
                    "detail": f"{fund_name}2周累计涨幅{ret_2w}%，超过{params['surge_2w_pct']}%阈值，建议卖出一半",
                })

            # ---- 单基金超限 ----
            item_nav = next((ni for ni in nav_items if ni["fund_code"] == fund_code), None)
            market_value = item_nav.get("market_value") or 0 if item_nav else 0
            single_pct = round(market_value / total_market_value * 100, 1) if total_market_value > 0 else 0
            if single_pct > params["single_fund_max_pct"]:
                suggestions.append({
                    "fund_id": fund_id, "fund_name": fund_name,
                    "rule": "单基金超限",
                    "condition": f"单基金占比 > {params['single_fund_max_pct']}%",
                    "current": single_pct,
                    "threshold": params["single_fund_max_pct"],
                    "action": "减仓", "severity": "medium",
                    "detail": f"{fund_name}占比{single_pct}%，超过{params['single_fund_max_pct']}%上限，建议减仓",
                })

        high_count = len([s for s in suggestions if s["severity"] == "high"])

        return {
            "suggestions": suggestions,
            "summary": {
                "total_suggestions": len(suggestions),
                "high_priority": high_count,
                "checked_at": datetime.now(timezone.utc).isoformat(),
            },
        }

    async def execute_action(self, user_id: str, fund_id: str, action: str, reason: str) -> Dict[str, Any]:
        """执行用户确认的操作（清仓/减仓），更新持仓状态并记录操作日志"""
        from bson import ObjectId
        from bson.errors import InvalidId

        try:
            obj_id = ObjectId(fund_id)
        except InvalidId:
            raise ValueError(f"无效的持仓ID: {fund_id}")

        nav_data = await self.get_portfolio_nav(user_id)
        pnl_pct = None
        fund_name = ""
        for item in nav_data.get("items", []):
            if item["_id"] == fund_id:
                pnl_pct = item.get("pnl_pct")
                fund_name = item.get("fund_name", "")
                break

        status = "closed" if action == "清仓" else "reduced"
        update_fields = {
            "status": status,
            "closed_at": datetime.now(timezone.utc),
            "close_reason": reason,
            "close_pnl_pct": pnl_pct,
        }
        await self.collection.update_one(
            {"_id": obj_id, "user_id": user_id},
            {"$set": update_fields},
        )

        actions_col = self.db["portfolio_actions"]
        await actions_col.insert_one({
            "user_id": user_id,
            "fund_id": fund_id,
            "fund_name": fund_name,
            "action": action,
            "reason": reason,
            "pnl_at_action": pnl_pct,
            "created_at": datetime.now(timezone.utc),
        })

        return {"success": True}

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
