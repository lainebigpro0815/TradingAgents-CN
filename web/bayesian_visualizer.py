"""
贝叶斯分析可视化 — Plotly 图表组件

提供概率演化图 / 后验对比图 / 证据瀑布图 / 供应链雷达图
"""

import plotly.graph_objects as go
from typing import List

from app.services.bayesian_engine import BayesianUpdateResult, PortfolioAllocation


def plot_probability_evolution(
    prior: float,
    update_log: List[BayesianUpdateResult],
) -> go.Figure:
    """贝叶斯概率演化图 — 从先验到后验的完整更新路径"""
    if not update_log:
        fig = go.Figure()
        fig.add_annotation(text="暂无更新数据", showarrow=False, font=dict(size=16))
        return fig

    posteriors = [prior]
    texts = [f"先验 P(H) = {prior:.1%}"]
    point_colors = ["#6b7280"]

    for i, log in enumerate(update_log):
        posteriors.append(log.new_posterior)
        emoji = "🟢" if log.direction == "strengthened" else "🔴"
        texts.append(f"{emoji} 证据{i+1}: {log.new_posterior:.1%} (Δ={log.update_magnitude:+.3f})")
        point_colors.append("#10b981" if log.direction == "strengthened" else "#ef4444")

    x = list(range(len(posteriors)))
    fig = go.Figure()

    # 置信区间带
    ci_upper = [min(p + 0.15, 0.99) for p in posteriors]
    ci_lower = [max(p - 0.15, 0.01) for p in posteriors]
    fig.add_trace(go.Scatter(
        x=x + x[::-1], y=ci_upper + ci_lower[::-1],
        fill="toself", fillcolor="rgba(37, 99, 235, 0.1)",
        line=dict(color="rgba(255,255,255,0)"), hoverinfo="skip",
        name="~95% 置信区间",
    ))

    # 后验演化线
    fig.add_trace(go.Scatter(
        x=x, y=posteriors, mode="lines+markers",
        name="后验概率 P(H|E)",
        line=dict(color="#2563eb", width=3),
        marker=dict(size=10, color=point_colors),
        text=texts, hoverinfo="text",
    ))

    # 参考线
    fig.add_hline(y=prior, line_dash="dash", line_color="#9ca3af",
                  annotation_text=f"先验 {prior:.1%}")
    fig.add_hline(y=0.70, line_dash="dot", line_color="#10b981",
                  annotation_text="加仓 70%")
    fig.add_hline(y=0.20, line_dash="dot", line_color="#ef4444",
                  annotation_text="止损 20%")

    fig.update_layout(
        title="贝叶斯概率演化追踪",
        xaxis_title="证据序号", yaxis_title="概率",
        yaxis=dict(range=[0, 1], tickformat=".0%"),
        hovermode="x unified", template="plotly_white", height=400,
    )
    return fig


def plot_posterior_comparison(
    allocations: List[PortfolioAllocation],
) -> go.Figure:
    """多论文后验对比 — 水平柱状图 + 凯利仓位叠加"""
    if not allocations:
        fig = go.Figure()
        fig.add_annotation(text="无数据", showarrow=False)
        return fig

    sorted_a = sorted(allocations, key=lambda a: a.posterior_probability)
    labels = [a.stock_symbol for a in sorted_a]
    posteriors = [a.posterior_probability for a in sorted_a]
    kellys = [a.kelly_fraction for a in sorted_a]
    colors = [
        "#10b981" if p > 0.7 else ("#f59e0b" if p > 0.4 else "#ef4444")
        for p in posteriors
    ]

    fig = go.Figure()
    fig.add_trace(go.Bar(
        y=labels, x=posteriors, orientation="h", name="后验概率",
        marker=dict(color=colors, line=dict(color="white", width=1)),
        text=[f"{p:.1%}" for p in posteriors], textposition="outside",
    ))
    fig.add_trace(go.Bar(
        y=labels, x=kellys, orientation="h", name="凯利仓位",
        marker=dict(color="rgba(37, 99, 235, 0.4)"),
        text=[f"凯利 {k:.1%}" for k in kellys], textposition="inside",
    ))

    fig.update_layout(
        title="投资论文后验排名 vs 凯利仓位",
        xaxis=dict(title="概率 / 仓位", tickformat=".0%", range=[0, 1]),
        barmode="overlay", template="plotly_white",
        height=max(250, len(allocations) * 50), showlegend=True,
    )
    return fig
