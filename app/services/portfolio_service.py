"""持仓管理服务 + 穿透分析 + 建议引擎"""
import logging
from typing import Dict, Any, List
from datetime import datetime, timezone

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
            "generated_at": datetime.now(timezone.utc),
        }
