"""
Serenity 贝叶斯投资分析工具 — Streamlit 交互式界面

独立运行: streamlit run web/bayesian_tool.py

实现 Serenity 方法论四步法的完整交互:
1. 先验构建 — BOM表 / 供应链 / 论文分析 → P(H)
2. 下注决策 — 凯利仓位 + 期望值 + 认知差套利
3. 证据更新 — 逐条提交证据，实时更新后验 P(H|E)
4. 组合轮动 — 多论文后验排名 + 再平衡建议
"""

import streamlit as st
import sys
from pathlib import Path
from datetime import datetime, timezone

project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from app.services.bayesian_engine import (
    BayesianEngine,
    BOMComponent,
    BOMAnalysis,
    SupplyChainNode,
    SupplyChainGraph,
    EvidencePiece,
    InvestmentThesisSnapshot,
)
from web.bayesian_visualizer import (
    plot_probability_evolution,
    plot_posterior_comparison,
)


st.set_page_config(
    page_title="Serenity 贝叶斯分析", page_icon="🎯",
    layout="wide", initial_sidebar_state="expanded",
)

st.title("🎯 Serenity 贝叶斯投资分析框架")
st.caption("沉静无念 · 概率为锚 · 结构为本 · 期望值为据")

# ═══════════════════════════════════════════════════════════════
# Session State
# ═══════════════════════════════════════════════════════════════

for key, default in [
    ("thesis", None), ("evidence_list", []), ("update_log", []),
    ("bottlenecks", []), ("bom_prior", None), ("sc_prior", None),
    ("papers_prior", None), ("combined_prior", None),
]:
    if key not in st.session_state:
        st.session_state[key] = default

# ═══════════════════════════════════════════════════════════════
# 侧边栏
# ═══════════════════════════════════════════════════════════════

with st.sidebar:
    st.header("📋 四步法")
    step = st.radio("选择步骤", [
        "1️⃣ 先验构建", "2️⃣ 下注决策", "3️⃣ 证据更新", "4️⃣ 组合轮动"
    ])
    st.divider()
    st.markdown("### 📐 核心公式")
    st.latex(r"P(H|E) = \frac{P(E|H) \cdot P(H)}{P(E)}")
    st.latex(r"f^* = \frac{bp - q}{b}")
    st.divider()
    st.markdown("### 🧠 Serenity 哲学")
    st.info("相信的基础不是信念，而是概率\n概率的锚点不是历史，而是结构\n决策的依据不是确定性，而是期望值")

# ═══════════════════════════════════════════════════════════════
# 步骤1: 先验构建
# ═══════════════════════════════════════════════════════════════

if step == "1️⃣ 先验构建":
    st.header("第一步：构建先验概率 P(H)")
    st.caption("通过拆解BOM表、绘制供应链地图、研读学术论文，对产业「物理现实」建模")

    col1, col2, col3 = st.columns(3)

    with col1:
        st.subheader("📦 BOM 物料清单")
        bom_text = st.text_area(
            "组件 (名称,y/n[单一来源],关键度0-1,替代难度0-1)",
            value="高端GPU芯片,y,0.95,0.9\nHBM内存,y,0.90,0.85\n先进封装,y,0.80,0.7\n电源管理IC,n,0.50,0.3\nPCB板,n,0.30,0.2",
            height=150,
        )
        if st.button("🔬 计算BOM先验", use_container_width=True):
            comps = []
            for line in bom_text.strip().split("\n"):
                parts = [p.strip() for p in line.split(",") if p.strip()]
                if len(parts) >= 4:
                    comps.append(BOMComponent(parts[0], "", parts[1].lower() == "y",
                                               float(parts[2]), float(parts[3]), 90, 1e6))
            if comps:
                bom = BOMAnalysis("分析目标", tuple(comps),
                                  sum(1 for c in comps if c.is_single_source),
                                  sum(c.criticality_score for c in comps) / len(comps))
                prior = BayesianEngine.calculate_prior_from_bom(bom)
                st.session_state.bom_prior = prior
                st.metric("BOM 先验", f"{prior:.1%}")

    with col2:
        st.subheader("🔗 供应链地图")
        sc_text = st.text_area(
            "节点 (名称,层级1-3,关键度,替代难度,地缘风险,集中度)",
            value="台积电先进制程,1,0.95,0.95,0.8,0.9\nASML光刻机,1,0.98,0.98,0.7,1.0\n日本硅片,2,0.6,0.4,0.3,0.6\n马来西亚封测,3,0.4,0.3,0.2,0.3",
            height=150,
        )
        if st.button("🌐 计算供应链先验", use_container_width=True):
            nodes = {}
            for line in sc_text.strip().split("\n"):
                parts = [p.strip() for p in line.split(",") if p.strip()]
                if len(parts) >= 6:
                    nodes[parts[0]] = SupplyChainNode(parts[0], int(parts[1]), float(parts[2]),
                                                       float(parts[3]), float(parts[4]), float(parts[5]))
            if nodes:
                graph = SupplyChainGraph(nodes=nodes, overall_resilience_score=0.2)
                prior = BayesianEngine.calculate_prior_from_supply_chain(graph)
                st.session_state.sc_prior = prior
                st.metric("供应链先验", f"{prior:.1%}")

    with col3:
        st.subheader("📄 论文/研报")
        papers_text = st.text_area(
            "论文 (标题,TRL1-9,可信度,相关性)",
            value="先进封装路线图,7,0.9,0.85\nChiplet互联标准,6,0.85,0.8",
            height=150,
        )
        if st.button("📚 计算论文先验", use_container_width=True):
            papers = []
            for line in papers_text.strip().split("\n"):
                parts = [p.strip() for p in line.split(",") if p.strip()]
                if len(parts) >= 4:
                    papers.append({"trl": int(parts[1]), "credibility": float(parts[2]),
                                   "bottleneck_relevance": float(parts[3])})
            if papers:
                prior = BayesianEngine.calculate_prior_from_papers(papers)
                st.session_state.papers_prior = prior
                st.metric("论文先验", f"{prior:.1%}")

    # 组合
    st.divider()
    st.subheader("🎯 组合先验")
    if st.button("🧮 计算组合先验 P(H)", use_container_width=True, type="primary"):
        priors = []
        for key, weight in [("bom_prior", 0.8), ("sc_prior", 0.7), ("papers_prior", 0.6)]:
            val = st.session_state.get(key)
            if val is not None:
                priors.append((val, weight))

        if priors:
            combined = BayesianEngine.combine_priors(priors)
            alpha, beta = combined * 10 + 1, (1 - combined) * 10 + 1
            ci = BayesianEngine.calculate_confidence_interval(alpha, beta)

            c1, c2, c3 = st.columns(3)
            c1.metric("组合先验 P(H)", f"{combined:.1%}")
            c2.metric("95% 置信区间", f"[{ci[0]:.1%}, {ci[1]:.1%}]")
            c3.metric("信息来源数", str(len(priors)))

            st.session_state.combined_prior = combined
            st.session_state.thesis = InvestmentThesisSnapshot(
                "demo", "DEMO", "示例瓶颈股", combined, combined,
            )
            st.success(f"✅ 先验构建完成！P(H) = {combined:.1%}")

# ═══════════════════════════════════════════════════════════════
# 步骤2: 下注决策
# ═══════════════════════════════════════════════════════════════

elif step == "2️⃣ 下注决策":
    st.header("第二步：基于不完全信息下注")
    st.caption("在不确定性中果断行动 — 用真金白银定价认知差")

    if st.session_state.thesis is None:
        st.warning("⚠️ 请先在「先验构建」中完成分析")
    else:
        t = st.session_state.thesis
        c1, c2 = st.columns(2)

        with c1:
            st.subheader("📊 认知状态")
            st.metric("先验 P(H)", f"{t.prior_probability:.1%}")
            st.metric("当前后验", f"{t.current_posterior:.1%}")
            st.divider()
            st.subheader("⚖️ 凯利仓位")
            mkt = st.slider("市场隐含概率", 0.05, 0.95, 0.40, 0.05)
            up = st.number_input("上行空间 (%)", 10.0, 500.0, 100.0, 10.0)
            down = st.number_input("下行风险 (%)", 5.0, 100.0, 25.0, 5.0)

            kelly = BayesianEngine.kelly_criterion(t.current_posterior, mkt)
            ev = BayesianEngine.expected_value(t.current_posterior, up / 100, down / 100)

            ca, cb = st.columns(2)
            ca.metric("凯利建议仓位", f"{kelly:.1%}")
            cb.metric("期望值", f"{ev:.3f}")

        with c2:
            st.subheader("🎯 决策建议")
            decision = BayesianEngine.generate_decision(t.current_posterior)
            actions = {"increase_position": "🟢 加仓", "hold": "🟡 持有观察",
                        "reduce_position": "🟠 减仓", "stop_loss": "🔴 止损离场"}
            st.markdown(f"### {actions.get(decision['action'], '❓')}")
            st.info(decision["rationale"])
            st.divider()
            st.subheader("📈 认知差")
            gap = t.current_posterior - mkt
            st.metric("认知差", f"{gap:+.1%}")
            if gap > 0.15:
                st.success("🔍 市场显著低估 — 存在认知差套利空间")
            elif gap < -0.10:
                st.warning("⚠️ 市场比你更乐观 — 重新审视先验")

# ═══════════════════════════════════════════════════════════════
# 步骤3: 证据更新
# ═══════════════════════════════════════════════════════════════

elif step == "3️⃣ 证据更新":
    st.header("第三步：证据收集与信念更新")
    st.caption("验证的不是「股价涨没涨」，而是「当初让我下注的逻辑是否还在被事实强化」")

    if st.session_state.thesis is None:
        st.warning("⚠️ 请先在「先验构建」中完成分析")
    else:
        t = st.session_state.thesis
        c1, c2, c3 = st.columns(3)
        c1.metric("先验 P(H)", f"{t.prior_probability:.1%}")
        c2.metric("后验 P(H|E)", f"{t.current_posterior:.1%}",
                  delta=f"{t.current_posterior - t.prior_probability:+.1%}")
        c3.metric("证据数", len(st.session_state.evidence_list))

        st.divider()

        with st.form("evidence_form"):
            st.subheader("📝 提交新证据")
            ca, cb = st.columns(2)
            with ca:
                etype = st.selectbox("证据类型", [
                    "patent", "long_term_contract", "yield_rate", "management_quality",
                    "capacity_expansion", "regulatory_filing", "customer_win",
                    "competitive_moat", "industry_news", "financial_report",
                ])
                direction = st.radio("方向", ["bullish", "bearish"],
                                     format_func=lambda x: "🟢 看涨" if x == "bullish" else "🔴 看跌")
            with cb:
                strength = st.slider("证据强度", 0.0, 1.0, 0.7, 0.05)
                reliability = st.slider("来源可靠性", 0.0, 1.0, 0.8, 0.05)
            desc = st.text_area("证据描述", placeholder="例如: 公司获头部客户5年长协订单...")

            if st.form_submit_button("🔬 提交证据并更新信念", use_container_width=True, type="primary") and desc:
                evidence = EvidencePiece(
                    f"e{len(st.session_state.evidence_list) + 1}", etype, direction,
                    strength, reliability, desc, timestamp=datetime.now(timezone.utc),
                )
                results = BayesianEngine.sequential_update(t, [evidence])
                if results:
                    r = results[0]
                    st.session_state.evidence_list.append(evidence)
                    st.session_state.update_log.append(r)
                    st.session_state.thesis = InvestmentThesisSnapshot(
                        t.thesis_id, t.stock_symbol, t.stock_name, t.prior_probability,
                        r.new_posterior, len(st.session_state.evidence_list),
                        sum(1 for e in st.session_state.evidence_list if e.direction == "bullish"),
                        sum(1 for e in st.session_state.evidence_list if e.direction == "bearish"),
                    )
                    if r.direction == "strengthened":
                        st.success(f"✅ 信念增强！{r.old_posterior:.1%} → {r.new_posterior:.1%} (+{r.update_magnitude:.1%})")
                    else:
                        st.warning(f"⚠️ 信念减弱！{r.old_posterior:.1%} → {r.new_posterior:.1%} (-{r.update_magnitude:.1%})")
                    st.rerun()

        # 概率演化图
        if st.session_state.update_log:
            st.divider()
            st.subheader("📈 概率演化")
            fig = plot_probability_evolution(t.prior_probability, st.session_state.update_log)
            st.plotly_chart(fig, use_container_width=True)

        # 证据历史
        if st.session_state.evidence_list:
            st.divider()
            st.subheader("📋 证据审计追踪")
            for ev, log in zip(reversed(st.session_state.evidence_list), reversed(st.session_state.update_log)):
                emoji = "🟢" if ev.direction == "bullish" else "🔴"
                with st.expander(f"{emoji} [{ev.evidence_type}] {ev.description[:60]}... → 后验 {log.new_posterior:.1%}"):
                    st.write(f"**似然度 P(E|H):** {log.likelihood:.3f} | **更新幅度:** {log.update_magnitude:+.3f}")
                    st.write(f"**描述:** {ev.description}")

# ═══════════════════════════════════════════════════════════════
# 步骤4: 组合轮动
# ═══════════════════════════════════════════════════════════════

elif step == "4️⃣ 组合轮动":
    st.header("第四步：动态组合轮动")
    st.caption("市场是动态的概率场 — 资金持续流向最高后验概率机会")

    c1, c2 = st.columns([3, 1])
    with c2:
        st.subheader("➕ 添加论文")
        ns = st.text_input("股票代码")
        nn = st.text_input("股票名称")
        np_prior = st.slider("先验", 0.05, 0.95, 0.3, 0.05)
        if st.button("添加", use_container_width=True) and ns:
            st.session_state.bottlenecks.append({
                "symbol": ns, "name": nn, "prior": np_prior,
                "posterior": np_prior, "evidence": 0,
            })
            st.rerun()

    all_data = list(st.session_state.bottlenecks)
    if st.session_state.thesis:
        all_data.append({
            "symbol": st.session_state.thesis.stock_symbol,
            "name": st.session_state.thesis.stock_name,
            "prior": st.session_state.thesis.prior_probability,
            "posterior": st.session_state.thesis.current_posterior,
            "evidence": len(st.session_state.evidence_list),
        })

    with c1:
        if all_data:
            snapshots = [
                InvestmentThesisSnapshot(d["symbol"], d["symbol"], d.get("name", ""),
                                         d["prior"], d["posterior"], d.get("evidence", 0))
                for d in sorted(all_data, key=lambda x: x["posterior"], reverse=True)
            ]
            allocs = BayesianEngine.compare_posteriors(snapshots)

            import pandas as pd
            df = pd.DataFrame([{
                "排名": a.ranking, "股票": a.stock_symbol,
                "后验概率": f"{a.posterior_probability:.1%}",
                "凯利仓位": f"{a.kelly_fraction:.1%}",
                "建议配置": f"{a.suggested_allocation_pct:.1f}%",
            } for a in allocs])
            st.dataframe(df, use_container_width=True, hide_index=True)

            fig = plot_posterior_comparison(allocs)
            st.plotly_chart(fig, use_container_width=True)

            st.divider()
            st.subheader("🔄 再平衡建议")
            for a in allocs:
                if a.kelly_fraction > 0.15:
                    st.success(f"**{a.stock_symbol}**: 高确信度，建议配置 {a.suggested_allocation_pct:.1f}%")
                elif a.kelly_fraction > 0.05:
                    st.info(f"**{a.stock_symbol}**: 中等机会，建议配置 {a.suggested_allocation_pct:.1f}%")
                else:
                    st.warning(f"**{a.stock_symbol}**: 低于阈值，不建议配置")

            if st.button("🗑️ 清空重置", use_container_width=True):
                for key in ["thesis", "evidence_list", "update_log", "bottlenecks"]:
                    st.session_state[key] = [] if key != "thesis" else None
                st.rerun()
        else:
            st.info("还没有投资论文。请先在「先验构建」中完成分析。")

st.divider()
st.caption("Serenity 贝叶斯投资分析框架 | 沉静无念 · 概率为锚 · 结构为本 · 期望值为据")
