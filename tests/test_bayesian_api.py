"""
贝叶斯API端到端测试
运行: python tests/test_bayesian_api.py
"""
import requests
import json

BASE = "http://localhost:8002"

def check(r, step_name):
    """检查响应并提取data"""
    d = r.json()
    if not d.get("success"):
        print(f"  FAIL: {step_name}")
        print(f"  Response: {json.dumps(d, indent=2, ensure_ascii=False)[:500]}")
        raise SystemExit(1)
    return d["data"]

# 1. 登录
print("=== 1. 登录 ===")
r = requests.post(f"{BASE}/api/auth/login",
    json={"username": "admin", "password": "admin123"})
token = check(r, "login")["access_token"]
headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
print(f"  OK (token: {token[:20]}...)")

# 2. 创建瓶颈
print("\n=== 2. 创建瓶颈（先验P(H)）===")
r = requests.post(f"{BASE}/api/bayesian/bottleneck", json={
    "name": "HBM内存瓶颈",
    "bottleneck_type": "supply_chain",
    "description": "AI芯片HBM需求暴增",
    "stock_symbols": ["000001"],
    "supply_chain_nodes": [
        {"name": "SK海力士", "tier": 1, "criticality_score": 0.95,
         "substitution_difficulty": 0.9, "geopolitical_risk": 0.6, "concentration_risk": 0.85},
    ],
}, headers=headers)
bn = check(r, "create bottleneck")
print(f"  瓶颈: {bn['name']}")
print(f"  先验P(H): {bn['prior_probability']:.1%}")
print(f"  置信区间: [{bn['confidence_interval'][0]:.1%}, {bn['confidence_interval'][1]:.1%}]")

# 3. 创建论文
print("\n=== 3. 创建论文（下注）===")
r = requests.post(f"{BASE}/api/bayesian/thesis", json={
    "stock_symbol": "000001",
    "stock_name": "HBM龙头",
    "bottleneck_id": bn["bottleneck_id"],
}, headers=headers)
thesis = check(r, "create thesis")
tid = thesis["thesis_id"]
print(f"  论文ID: {tid}")

# 4. 证据更新
print("\n=== 4. 证据更新 P(H|E) ===")
prev_p = thesis["prior_probability"]
for i, (etype, direction, strength, reliability, desc) in enumerate([
    ("patent", "bullish", 0.9, 0.9, "获得HBM堆叠关键专利"),
    ("long_term_contract", "bullish", 0.85, 0.85, "与英伟达签署5年长协"),
    ("yield_rate", "bullish", 0.8, 0.8, "HBM3E良率突破80%"),
], 1):
    r = requests.post(f"{BASE}/api/bayesian/thesis/{tid}/evidence", json={
        "evidence_type": etype, "direction": direction,
        "strength": strength, "source_reliability": reliability,
        "description": desc,
    }, headers=headers)
    result = check(r, f"evidence {i}")
    arrow = "+" if result["new_posterior"] > prev_p else "-"
    rec_map = {"increase_position": "加仓", "hold": "持有", "reduce_position": "减仓", "stop_loss": "止损"}
    print(f"  证据{i}: {desc[:25]}... -> {result['new_posterior']:.1%} ({arrow}) | {rec_map.get(result['recommendation'], result['recommendation'])}")
    prev_p = result["new_posterior"]

# 5. 组合配置
print("\n=== 5. 组合配置（动态轮动）===")
r = requests.get(f"{BASE}/api/bayesian/portfolio/allocation", headers=headers)
snapshot = check(r, "portfolio")
for a in snapshot["allocations"]:
    print(f"  #{a['ranking']} {a['stock_symbol']} 后验:{a['posterior_probability']:.1%} 凯利:{a['kelly_fraction']:.1%} 建议:{a['suggested_allocation_pct']:.1f}%")

# 6. 审计追踪
print("\n=== 6. 审计追踪 ===")
r = requests.get(f"{BASE}/api/bayesian/thesis/{tid}/history", headers=headers)
h = check(r, "history")
print(f"  先验 {h['prior_probability']:.1%} -> 后验 {h['current_posterior']:.1%}")
print(f"  证据数: {h['evidence_count']}, 更新记录: {len(h['updates'])}")

print("\n===== 全部通过! =====")
