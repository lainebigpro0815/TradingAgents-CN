"""
Serenity 贝叶斯板块分析 — AI智能投资决策

streamlit run web/bayesian_sector_tool.py

输入板块名 → AI自动: 发现瓶颈 → 收集证据 → 贝叶斯更新 → 给出决策
"""

import streamlit as st
import sys
import asyncio
from pathlib import Path
from datetime import datetime, timezone
from dotenv import load_dotenv

project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))
load_dotenv(project_root / ".env")

from app.services.bayesian_engine import (
    BayesianEngine, EvidencePiece, InvestmentThesisSnapshot,
)
from app.services.sector_analyzer import SectorAnalyzer
from app.services.auto_evidence import AutoEvidenceCollector
from app.services.fund_mapper import recommend_funds
from app.utils.llm_utils import deepseek_enabled

st.set_page_config(
    page_title="Serenity 板块分析", page_icon="🎯",
    layout="wide", initial_sidebar_state="expanded",
)

st.title("🎯 Serenity 贝叶斯板块分析")
st.caption("输入板块名 → AI自动发现瓶颈 → 收集证据 → 给出决策 | 沉静无念 · 概率为锚")


async def run_analysis(sector_name: str) -> dict | None:
    """完整分析流程: 瓶颈识别 + 证据收集 + 贝叶斯更新"""
    results: dict = {"sector_name": sector_name, "bottlenecks": []}

    # 1. AI发现瓶颈
    with st.spinner(f"🤖 AI正在分析「{sector_name}」板块产业链和瓶颈..."):
        si = await SectorAnalyzer.analyze_sector(sector_name)
        if not si.get("success"):
            st.error(f"分析失败: {si.get('error')}")
            return None
        results["sector_info"] = si
        results["bottlenecks"] = si.get("bottlenecks", [])

    # 2. 对每个瓶颈收集证据+贝叶斯更新
    for bn in results["bottlenecks"]:
        with st.spinner(f"🔍 收集中「{bn['name']}」的最新证据..."):
            ev = await AutoEvidenceCollector.collect_evidence(
                sector_name, bn["name"], bn.get("description", ""),
            )
            bn["evidence"] = ev.get("evidence", [])

            if bn["evidence"]:
                thesis = InvestmentThesisSnapshot(
                    bn["name"], sector_name, bn["name"],
                    bn["prior_probability"], bn["prior_probability"],
                )
                engine_ev = [
                    EvidencePiece(
                        f"e{j}", e.get("type", "news"), e.get("direction", "bullish"),
                        e.get("strength", 0.7), e.get("source_reliability", 0.8),
                        e.get("description", ""), timestamp=datetime.now(timezone.utc),
                    )
                    for j, e in enumerate(bn["evidence"])
                ]
                updates = BayesianEngine.sequential_update(thesis, engine_ev)
                bn["posterior"] = updates[-1].new_posterior if updates else bn["prior_probability"]
                bn["updates"] = updates
            else:
                bn["posterior"] = bn["prior_probability"]
                bn["updates"] = []

    results["combined_prior"] = BayesianEngine.combine_priors(
        [(b["prior_probability"], b.get("confidence", 0.5)) for b in results["bottlenecks"]]
    )
    return results


def show_report(data: dict):
    """展示完整分析报告"""
    bn_list = data["bottlenecks"]
    si = data["sector_info"]

    st.header(f"📊 {si['sector_name']} 贝叶斯分析报告")
    st.caption(f"产业链: {si.get('supply_chain', '')}")
    st.caption(f"整体评估: {si.get('overall_assessment', '')}")

    # 汇总指标
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("识别瓶颈", f"{len(bn_list)}个")
    c2.metric("组合先验P(H)", f"{data.get('combined_prior', 0):.0%}")
    bullish_count = sum(1 for b in bn_list if b.get("posterior", 0) > b.get("prior_probability", 0))
    c3.metric("信念增强", f"{bullish_count}/{len(bn_list)}")
    c4.metric("最高后验", f"{max((b.get('posterior', 0) for b in bn_list), default=0):.0%}")

    st.divider()

    # 每个瓶颈详情
    for i, bn in enumerate(bn_list):
        posterior = bn.get("posterior", bn["prior_probability"])
        delta = posterior - bn["prior_probability"]

        with st.expander(
            f"{'🟢' if delta > 0 else '🔴'} [{bn.get('type', '')}] {bn['name']} "
            f"— 先验{bn['prior_probability']:.0%} → 后验{posterior:.0%} "
            f"({'↑' if delta > 0 else '↓'}{abs(delta):.0%})",
            expanded=(i == 0),
        ):
            c_left, c_right = st.columns([2, 1])

            with c_left:
                st.markdown(f"**描述:** {bn.get('description', '')}")
                if bn.get("related_companies"):
                    st.caption(f"相关: {', '.join(bn['related_companies'])}")

                if bn.get("updates"):
                    path = f"先验 {bn['prior_probability']:.0%}"
                    for u in bn["updates"]:
                        path += f" → {'📈' if u.direction == 'strengthened' else '📉'} {u.new_posterior:.0%}"
                    st.markdown(f"**更新路径:** {path}")

                if bn.get("evidence"):
                    st.markdown("**证据:**")
                    for ev in bn["evidence"]:
                        emoji = "🟢" if ev.get("direction") == "bullish" else "🔴"
                        st.markdown(
                            f"- {emoji} [{ev.get('type', '')}] {ev.get('description', '')} "
                            f"(强度{ev.get('strength', 0):.0%})"
                        )

            with c_right:
                # 计算趋势方向
                trend = "neutral"
                if bn.get("updates"):
                    deltas = [u.new_posterior - u.old_posterior for u in bn["updates"]]
                    avg_delta = sum(deltas) / len(deltas)
                    trend = "strengthened" if avg_delta > 0.01 else ("weakened" if avg_delta < -0.01 else "neutral")

                decision = BayesianEngine.generate_decision_v2(
                    posterior=posterior, prior=bn["prior_probability"],
                    evidence_count=len(bn.get("evidence", [])),
                    trend_direction=trend,
                )
                kelly = BayesianEngine.kelly_criterion(posterior, 0.5)

                action_labels = {
                    "strong_buy": "🟢 重仓", "buy": "🟢 建仓",
                    "accumulate": "🟡 小仓试探", "watch": "🟡 观察等待",
                    "lighten": "🟠 减仓1/3", "exit_half": "🔴 减半仓",
                    "stop_loss": "🔴 清仓止损",
                }
                st.markdown(f"### {action_labels.get(decision['action'], '❓')}")
                st.metric("后验概率", f"{posterior:.0%}", delta=f"{delta:+.0%}")
                st.metric("置信区间宽度", f"{decision['confidence_width']:.0%}")
                st.metric("凯利建议仓位", f"{kelly:.0%}")
                st.metric("持有周期", f"{decision['hold_days']}天")
                st.caption(decision["rationale"])
                st.caption(f"📋 {decision['next_action']}")

    # 配置建议表格
    st.divider()
    st.subheader("💰 板块配置建议")
    import pandas as pd

    sorted_bn = sorted(bn_list, key=lambda b: b.get("posterior", 0), reverse=True)
    df = pd.DataFrame([{
        "排名": i + 1,
        "瓶颈": b["name"],
        "类型": b.get("type", ""),
        "先验": f"{b['prior_probability']:.0%}",
        "后验": f"{b.get('posterior', 0):.0%}",
        "变化": f"{b.get('posterior', 0) - b['prior_probability']:+.0%}",
        "凯利": f"{BayesianEngine.kelly_criterion(b.get('posterior', 0), 0.5):.0%}",
    } for i, b in enumerate(sorted_bn)])
    st.dataframe(df, use_container_width=True, hide_index=True)

    if len(sorted_bn) >= 2:
        st.info(
            f"💡 重点关注「{sorted_bn[0]['name']}」(后验{sorted_bn[0].get('posterior', 0):.0%})，"
            f"其次是「{sorted_bn[1]['name']}」(后验{sorted_bn[1].get('posterior', 0):.0%})。"
            f"资金向后验最高的瓶颈集中配置。"
        )

    # ── 基金推荐 ──
    st.divider()
    st.subheader("🛒 推荐基金代码")

    sector = data["sector_name"]
    all_funds = recommend_funds(sector, max_results=5)

    if all_funds:
        cols = st.columns(min(len(all_funds), 3))
        for i, f in enumerate(all_funds):
            with cols[i % 3]:
                type_colors = {"ETF": "#10b981", "主动": "#f59e0b", "ETF联接": "#3b82f6", "LOF": "#8b5cf6"}
                color = type_colors.get(f["type"], "#6b7280")
                st.markdown(f"""
                <div style="border:1px solid {color};border-radius:8px;padding:12px;margin:4px 0">
                    <span style="background:{color};color:#fff;padding:2px 8px;border-radius:4px;font-size:11px">{f['type']}</span>
                    <div style="font-size:18px;font-weight:700;margin:6px 0">{f['code']}</div>
                    <div style="font-size:13px;color:#374151">{f['name']}</div>
                    <div style="font-size:11px;color:#9ca3af">管理费: {f['fee']}</div>
                    <div style="font-size:11px;color:#6b7280;margin-top:4px">{f.get('reason', '')}</div>
                </div>
                """, unsafe_allow_html=True)

    # 配置建议
    st.info(
        "💡 **配置建议:** "
        + "、".join([f"「{bn['name']}」→ {recommend_funds(sector, bn['name'], max_results=1)[0]['code'] if recommend_funds(sector, bn['name']) else 'ETF'}"
                     for bn in sorted_bn[:3]])
        + "。后验越高，配置比例越大。"
    )


# ═══════════════════════════════════════════════════════════════
# 主界面
# ═══════════════════════════════════════════════════════════════

with st.sidebar:
    st.header("⚙️")
    if deepseek_enabled():
        st.success("✅ AI 就绪")
    else:
        st.error("❌ DeepSeek 未启用")
        st.caption(".env 中设 DEEPSEEK_ENABLED=true")
    st.divider()
    st.latex(r"P(H|E) = \frac{P(E|H) \cdot P(H)}{P(E)}")

# 输入区
c1, c2 = st.columns([4, 1])
with c1:
    sector = st.text_input("板块名称", placeholder="半导体、新能源、人工智能、医药...", label_visibility="collapsed")
with c2:
    go = st.button("🔬 AI一键分析", type="primary", use_container_width=True, disabled=not deepseek_enabled())

# 快捷按钮
st.caption("快捷:")
quick = ["半导体", "新能源", "AI", "医药", "消费", "军工", "光伏", "机器人", "银行", "红利", "恒生科技", "黄金"]
cols = st.columns(len(quick))
for i, s in enumerate(quick):
    with cols[i]:
        if st.button(s, key=f"q_{s}", use_container_width=True):
            sector = s
            go = True

if go and sector:
    with st.status(f"分析「{sector}」...", expanded=True) as status:
        data = asyncio.run(run_analysis(sector))
        if data:
            st.session_state.report = data
            st.session_state.has_report = True
            status.update(label=f"「{sector}」分析完成!", state="complete")
        else:
            status.update(label="分析失败", state="error")

if st.session_state.get("has_report"):
    show_report(st.session_state.report)
else:
    st.divider()
    st.markdown("""
    ### 👆 三步使用

    1. 输入板块名称（如"半导体"、"新能源"）
    2. 点击 **「🔬 AI一键分析」**
    3. AI 自动完成瓶颈识别→证据收集→贝叶斯更新→决策建议
    """)

st.divider()
st.caption("Serenity 板块分析 | 沉静无念 · AI驱动")
