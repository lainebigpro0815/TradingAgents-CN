"""规则引擎 - CRUD + 检视 + 默认模板"""
import logging
from typing import Dict, Any, List, Optional
from datetime import datetime, timezone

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
            "created_at": datetime.now(timezone.utc),
            "updated_at": datetime.now(timezone.utc),
        }
        result = await self.collection.insert_one(doc)
        doc["_id"] = str(result.inserted_id)
        return doc

    async def update_rule(self, user_id: str, rule_id: str, data: Dict[str, Any]) -> bool:
        from bson import ObjectId
        update_fields = {k: v for k, v in data.items() if v is not None}
        update_fields["updated_at"] = datetime.now(timezone.utc)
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
            {"$set": {"enabled": new_enabled, "updated_at": datetime.now(timezone.utc)}}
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

                elif field == "max_drawdown":
                    for item in portfolio_items:
                        nav_data = item.get("_nav_data") or {}
                        if nav_data and self._compare(nav_data.get("max_drawdown", 0), operator, threshold):
                            result["triggered"] = True
                            result["matched_funds"].append(item["fund_code"])
                            result["detail"] = f"{item['fund_code']} 最大回撤 {nav_data['max_drawdown']:.1f}% {operator} {threshold}%"
                            break
                    if not result["triggered"]:
                        all_met = False

                elif field in ("underperform_benchmark", "not_satisfy_4433", "satisfy_4433"):
                    for item in portfolio_items:
                        meta = item.get("_benchmark_meta") or {}
                        actual = meta.get(field, 0)
                        if self._compare(actual, operator, threshold):
                            result["triggered"] = True
                            result["matched_funds"].append(item["fund_code"])
                            tag = "连续跑输" if field == "underperform_benchmark" else "不满足4433" if field == "not_satisfy_4433" else "满足4433"
                            result["detail"] = f"{item['fund_code']} {tag} {actual} {operator} {threshold}"
                            break
                    if not result["triggered"]:
                        all_met = False

            result["matched_funds"] = list(set(result["matched_funds"]))
            results.append(result)

        return results

    async def get_params(self, user_id: str) -> Dict[str, Any]:
        """获取用户自定义交易参数，合并默认值"""
        doc = await self.collection.find_one(
            {"user_id": user_id, "rule_type": "user_params"}
        )
        defaults: Dict[str, Any] = {
            "single_fund_max_pct": 30,
            "total_equity_max_pct": 70,
            "cash_min_pct": 30,
            "max_active_funds": 5,
            "stop_loss_a": 20,
            "stop_loss_b": 15,
            "stop_loss_c": 10,
            "first_buy_min": 3000,
            "first_buy_max": 6000,
            "first_buy_pct": 10,
            "replenish_amount": 2000,
            "replenish_drop_pct": 3,
            "surge_1d_pct": 5,
            "surge_3d_pct": 12,
            "surge_2w_pct": 25,
            "kondratiev_phase": "繁荣期",
            "switch_cooling_weeks": 2,
            "switch_max_pct": 20,
        }
        if doc and doc.get("params"):
            return {**defaults, **doc["params"]}
        return defaults

    async def save_params(self, user_id: str, params: Dict[str, Any]) -> Dict[str, Any]:
        """保存用户自定义交易参数（合并更新）"""
        existing = await self.get_params(user_id)
        merged = {**existing, **params}
        await self.collection.update_one(
            {"user_id": user_id, "rule_type": "user_params"},
            {"$set": {"params": merged, "updated_at": datetime.now(timezone.utc)}},
            upsert=True,
        )
        return merged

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
