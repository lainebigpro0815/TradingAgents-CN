<template>
  <div class="my-portfolio">
    <div class="page-header">
      <h1 class="page-title">
        <el-icon><Wallet /></el-icon>
        我的持仓
      </h1>
      <p class="page-description">
        管理基金持仓，穿透分析底层股票，获取智能调仓建议
      </p>
    </div>

    <el-card shadow="never" style="margin-bottom: 16px;">
      <template #header>
        <div class="card-header">
          <span>持仓列表</span>
          <div style="display: flex; gap: 8px;">
            <el-button size="small" @click="loadNav" :loading="navLoading">
              <el-icon><Refresh /></el-icon>
              刷新净值
            </el-button>
            <el-button type="primary" size="small" @click="showAddDialog = true">
              <el-icon><Plus /></el-icon>
              添加基金
            </el-button>
          </div>
        </div>
      </template>

      <el-table :data="portfolioList" v-loading="loading" stripe>
            <el-table-column prop="fund_code" label="基金代码" width="100" />
            <el-table-column prop="fund_name" label="基金名称" min-width="160" show-overflow-tooltip />
            <el-table-column label="关联板块" width="140">
              <template #default="{ row }">
                <template v-if="navMap[row._id]?.sector_name">
                  <div class="sector-name">{{ navMap[row._id]?.sector_name }}</div>
                  <div v-if="navMap[row._id]?.sector_index_change_pct != null" class="sector-change" :style="{ color: (navMap[row._id]?.sector_index_change_pct ?? 0) >= 0 ? '#f56c6c' : '#67c23a' }">
                    {{ (navMap[row._id]?.sector_index_change_pct ?? 0) >= 0 ? '+' : '' }}{{ navMap[row._id]?.sector_index_change_pct }}%
                  </div>
                </template>
                <span v-else>-</span>
              </template>
            </el-table-column>
            <el-table-column prop="amount" label="投资金额(元)" width="130" sortable>
              <template #default="{ row }">
                {{ row.amount.toLocaleString() }}
              </template>
            </el-table-column>
            <el-table-column prop="cost_price" label="成本价" width="100">
              <template #default="{ row }">
                {{ row.cost_price ? row.cost_price.toFixed(4) : '-' }}
              </template>
            </el-table-column>
            <el-table-column prop="shares" label="份额" width="100">
              <template #default="{ row }">
                {{ row.shares ? row.shares.toFixed(2) : '-' }}
              </template>
            </el-table-column>
            <el-table-column label="最新净值" width="100">
              <template #default="{ row }">
                {{ navMap[row._id]?.latest_nav?.toFixed(4) ?? '-' }}
              </template>
            </el-table-column>
            <el-table-column label="市值" width="120">
              <template #default="{ row }">
                {{ navMap[row._id]?.market_value?.toLocaleString() ?? '-' }}
              </template>
            </el-table-column>
            <el-table-column label="盈亏" width="110">
              <template #default="{ row }">
                <span v-if="navMap[row._id]?.pnl != null" :style="{ color: (navMap[row._id]?.pnl ?? 0) >= 0 ? '#f56c6c' : '#67c23a' }">
                  {{ (navMap[row._id]?.pnl ?? 0) >= 0 ? '+' : '' }}{{ navMap[row._id]?.pnl?.toLocaleString() }}
                </span>
                <span v-else>-</span>
              </template>
            </el-table-column>
            <el-table-column label="盈亏率" width="90">
              <template #default="{ row }">
                <span v-if="navMap[row._id]?.pnl_pct != null" :style="{ color: (navMap[row._id]?.pnl_pct ?? 0) >= 0 ? '#f56c6c' : '#67c23a' }">
                  {{ (navMap[row._id]?.pnl_pct ?? 0) >= 0 ? '+' : '' }}{{ navMap[row._id]?.pnl_pct }}%
                </span>
                <span v-else>-</span>
              </template>
            </el-table-column>
            <el-table-column label="日涨跌" width="80">
              <template #default="{ row }">
                <span v-if="navMap[row._id]?.ret_1d != null" :style="{ color: (navMap[row._id]?.ret_1d ?? 0) >= 0 ? '#f56c6c' : '#67c23a' }">
                  {{ (navMap[row._id]?.ret_1d ?? 0) >= 0 ? '+' : '' }}{{ navMap[row._id]?.ret_1d }}%
                </span>
                <span v-else>-</span>
              </template>
            </el-table-column>
            <el-table-column label="3日" width="75">
              <template #default="{ row }">
                <span v-if="navMap[row._id]?.ret_3d != null" :style="{ color: (navMap[row._id]?.ret_3d ?? 0) >= 0 ? '#f56c6c' : '#67c23a' }">
                  {{ (navMap[row._id]?.ret_3d ?? 0) >= 0 ? '+' : '' }}{{ navMap[row._id]?.ret_3d }}%
                </span>
                <span v-else>-</span>
              </template>
            </el-table-column>
            <el-table-column label="周" width="75">
              <template #default="{ row }">
                <span v-if="navMap[row._id]?.ret_5d != null" :style="{ color: (navMap[row._id]?.ret_5d ?? 0) >= 0 ? '#f56c6c' : '#67c23a' }">
                  {{ (navMap[row._id]?.ret_5d ?? 0) >= 0 ? '+' : '' }}{{ navMap[row._id]?.ret_5d }}%
                </span>
                <span v-else>-</span>
              </template>
            </el-table-column>
            <el-table-column label="月" width="75">
              <template #default="{ row }">
                <span v-if="navMap[row._id]?.ret_20d != null" :style="{ color: (navMap[row._id]?.ret_20d ?? 0) >= 0 ? '#f56c6c' : '#67c23a' }">
                  {{ (navMap[row._id]?.ret_20d ?? 0) >= 0 ? '+' : '' }}{{ navMap[row._id]?.ret_20d }}%
                </span>
                <span v-else>-</span>
              </template>
            </el-table-column>
            <el-table-column label="连涨跌" width="80">
              <template #default="{ row }">
                <span v-if="navMap[row._id]?.consecutive_up" style="color: #f56c6c">
                  连涨{{ navMap[row._id]?.consecutive_up }}天
                </span>
                <span v-else-if="navMap[row._id]?.consecutive_down" style="color: #67c23a">
                  连跌{{ navMap[row._id]?.consecutive_down }}天
                </span>
                <span v-else>-</span>
              </template>
            </el-table-column>
            <el-table-column label="当日估算" width="100">
              <template #default="{ row }">
                <span v-if="navMap[row._id]?.estimated_change_pct != null" :style="{ color: (navMap[row._id]?.estimated_change_pct ?? 0) >= 0 ? '#f56c6c' : '#67c23a' }">
                  {{ (navMap[row._id]?.estimated_change_pct ?? 0) >= 0 ? '+' : '' }}{{ navMap[row._id]?.estimated_change_pct }}%
                </span>
                <span v-else>-</span>
              </template>
            </el-table-column>
            <el-table-column prop="add_date" label="添加日期" width="120" sortable>
              <template #default="{ row }">
                {{ row.add_date ? row.add_date.slice(0, 10) : '-' }}
              </template>
            </el-table-column>
            <el-table-column label="状态" width="90">
              <template #default="{ row }">
                <el-tag :type="row.status === 'closed' ? 'info' : 'success'" size="small">
                  {{ row.status === 'closed' ? '已清仓' : '持有中' }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="notes" label="备注" min-width="120" show-overflow-tooltip />
            <el-table-column label="操作" width="140" fixed="right">
              <template #default="{ row }">
                <el-button type="primary" text size="small" @click="editItem(row)">编辑</el-button>
                <el-button type="danger" text size="small" @click="removeItem(row)">删除</el-button>
              </template>
            </el-table-column>
      </el-table>

      <div v-if="navResult" class="nav-summary">
        <div class="nav-summary-item">
          <span class="nav-summary-label">总市值</span>
          <span class="nav-summary-value">{{ navResult.total_market_value.toLocaleString() }}</span>
        </div>
        <div class="nav-summary-item">
          <span class="nav-summary-label">总成本</span>
          <span class="nav-summary-value">{{ navResult.total_cost.toLocaleString() }}</span>
        </div>
        <div class="nav-summary-item">
          <span class="nav-summary-label">总盈亏</span>
          <span class="nav-summary-value" :style="{ color: navResult.total_pnl >= 0 ? '#f56c6c' : '#67c23a' }">
            {{ navResult.total_pnl >= 0 ? '+' : '' }}{{ navResult.total_pnl.toLocaleString() }}
          </span>
        </div>
        <div class="nav-summary-item">
          <span class="nav-summary-label">总盈亏率</span>
          <span class="nav-summary-value" :style="{ color: navResult.total_pnl_pct >= 0 ? '#f56c6c' : '#67c23a' }">
            {{ navResult.total_pnl_pct >= 0 ? '+' : '' }}{{ navResult.total_pnl_pct }}%
          </span>
        </div>
      </div>
    </el-card>

    <el-card shadow="never" style="margin-bottom: 16px;" v-if="evalResult || portfolioList.length > 0">
      <template #header>
        <div class="card-header">
          <span>规则评估</span>
          <div style="display: flex; gap: 8px; align-items: center;">
            <span v-if="evalResult" style="font-size: 12px; color: var(--el-text-color-secondary);">
              评估时间: {{ evalResult.summary.checked_at?.slice(11, 19) }}
            </span>
            <el-button size="small" type="warning" @click="loadRuleEvaluation" :loading="evalLoading">
              <el-icon><Refresh /></el-icon>
              评估规则
            </el-button>
          </div>
        </div>
      </template>

      <div v-if="evalResult">
        <div v-if="evalResult.suggestions.length === 0" class="eval-all-pass">
          <el-icon><SuccessFilled /></el-icon>
          所有基金均未触发规则，持仓状态良好
        </div>

        <div v-for="(sug, i) in evalResult.suggestions" :key="i" class="eval-suggestion" :class="'severity-' + sug.severity">
          <div class="eval-suggestion-header">
            <el-tag :type="sug.severity === 'high' ? 'danger' : 'warning'" size="small">
              {{ sug.severity === 'high' ? '高优先' : '中优先' }}
            </el-tag>
            <span class="eval-rule-name">{{ sug.rule }}触发</span>
            <span class="eval-fund-name">{{ sug.fund_name }}</span>
          </div>
          <div class="eval-suggestion-body">
            <div class="eval-condition">
              {{ sug.condition }}：当前 <strong>{{ sug.current }}%</strong>，阈值 <strong>{{ sug.threshold }}%</strong>
            </div>
            <div class="eval-detail">{{ sug.detail }}</div>
            <div class="eval-suggestion-action">
              建议：<el-tag type="danger" size="default">{{ sug.action }}</el-tag>
            </div>
          </div>
          <div class="eval-suggestion-footer">
            <el-button
              type="primary"
              size="small"
              @click="confirmAction(sug)"
              :loading="actingMap[sug.fund_id]"
            >
              确认执行
            </el-button>
            <el-button
              size="small"
              @click="ignoreSuggestion(sug.fund_id)"
            >
              忽略
            </el-button>
          </div>
        </div>
      </div>
      <el-empty v-else description="点击「评估规则」根据交易参数检查持仓" :image-size="60" />
    </el-card>

    <el-row :gutter="16">
      <el-col :span="16">
        <el-card shadow="never" style="margin-bottom: 16px;">
          <template #header>
            <div class="card-header">
              <span>持仓穿透</span>
              <el-button size="small" @click="loadPenetration" :loading="penLoading">
                <el-icon><Refresh /></el-icon>
                分析
              </el-button>
            </div>
          </template>
          <div v-if="penetration">
            <div class="pen-stats">
              <div class="pen-stat">
                <span class="pen-stat-value">{{ penetration.summary?.total_funds || 0 }}</span>
                <span class="pen-stat-label">持仓基金数</span>
              </div>
              <div class="pen-stat">
                <span class="pen-stat-value">{{ penetration.summary?.total_stocks || 0 }}</span>
                <span class="pen-stat-label">穿透股票数</span>
              </div>
            </div>
            <div v-if="penetration.stocks && penetration.stocks.length > 0" style="margin-top: 12px;">
              <div class="pen-subtitle">重仓股票 Top 5</div>
              <div
                v-for="(s, i) in penetration.stocks.slice(0, 5)"
                :key="i"
                class="pen-stock-item"
              >
                <span class="pen-stock-name">{{ s.stock_name }}</span>
                <span class="pen-stock-ratio">{{ s.ratio.toFixed(2) }}%</span>
              </div>
            </div>

            <!-- LLM 增强分析 -->
            <div v-if="penetration.llm_analysis?.enabled" class="llm-analysis">
              <el-divider />
              <div class="pen-subtitle" style="margin-bottom: 10px;">
                <el-icon><MagicStick /></el-icon>
                AI 多维度分析
              </div>

              <div v-if="penetration.llm_analysis.concentration_risk" class="analysis-card">
                <div class="analysis-header">
                  <span>集中度风险</span>
                  <el-tag :type="levelTag(penetration.llm_analysis.concentration_risk.level)" size="small">
                    {{ penetration.llm_analysis.concentration_risk.level }}
                  </el-tag>
                </div>
                <el-progress
                  :percentage="penetration.llm_analysis.concentration_risk.score"
                  :color="scoreColor(penetration.llm_analysis.concentration_risk.score)"
                  :stroke-width="6"
                />
                <div class="analysis-detail">{{ penetration.llm_analysis.concentration_risk.detail }}</div>
              </div>

              <div v-if="penetration.llm_analysis.overlap_analysis" class="analysis-card">
                <div class="analysis-header">
                  <span>基金重叠度</span>
                  <el-tag :type="levelTag(penetration.llm_analysis.overlap_analysis.level)" size="small">
                    {{ penetration.llm_analysis.overlap_analysis.level }}
                  </el-tag>
                </div>
                <el-progress
                  :percentage="penetration.llm_analysis.overlap_analysis.score"
                  :color="scoreColor(penetration.llm_analysis.overlap_analysis.score)"
                  :stroke-width="6"
                />
                <div class="analysis-detail">{{ penetration.llm_analysis.overlap_analysis.detail }}</div>
              </div>

              <div v-if="penetration.llm_analysis.diversification" class="analysis-card">
                <div class="analysis-header">
                  <span>分散化程度</span>
                  <el-tag :type="diversifyTag(penetration.llm_analysis.diversification.level)" size="small">
                    {{ penetration.llm_analysis.diversification.level }}
                  </el-tag>
                </div>
                <el-progress
                  :percentage="penetration.llm_analysis.diversification.score"
                  :color="diversifyColor(penetration.llm_analysis.diversification.score)"
                  :stroke-width="6"
                />
                <div class="analysis-detail">{{ penetration.llm_analysis.diversification.detail }}</div>
              </div>

              <div v-if="penetration.llm_analysis.risk_assessment" class="analysis-card">
                <div class="analysis-header">
                  <span>综合风险评估</span>
                  <el-tag :type="levelTag(penetration.llm_analysis.risk_assessment.overall_risk)" size="small">
                    {{ penetration.llm_analysis.risk_assessment.overall_risk }}
                  </el-tag>
                </div>
                <div class="analysis-detail">{{ penetration.llm_analysis.risk_assessment.detail }}</div>
                <div v-if="penetration.llm_analysis.risk_assessment.key_risks?.length" style="margin-top: 6px;">
                  <el-tag
                    v-for="(r, i) in penetration.llm_analysis.risk_assessment.key_risks"
                    :key="i"
                    type="warning"
                    size="small"
                    style="margin: 2px 4px 2px 0;"
                  >
                    {{ r }}
                  </el-tag>
                </div>
              </div>

              <div v-if="penetration.llm_analysis.rebalance_suggestions?.length" class="analysis-card">
                <div class="pen-subtitle" style="margin-bottom: 6px;">调仓建议</div>
                <div
                  v-for="(sug, i) in penetration.llm_analysis.rebalance_suggestions"
                  :key="i"
                  class="rebalance-item"
                >
                  <el-tag :type="actionTag(sug.action)" size="small">{{ sug.action }}</el-tag>
                  <span class="rebalance-target">{{ sug.target }}</span>
                  <span v-if="sug.priority" class="rebalance-priority">[{{ sug.priority }}]</span>
                  <div class="rebalance-reason">{{ sug.reason }}</div>
                </div>
              </div>

              <div v-if="penetration.llm_analysis.summary" class="llm-summary">
                <el-icon><ChatDotRound /></el-icon>
                {{ penetration.llm_analysis.summary }}
              </div>
            </div>
          </div>
          <el-empty v-else description="点击分析查看穿透结果" :image-size="80" />
        </el-card>

        <el-card shadow="never">
          <template #header>
            <div class="card-header">
              <span>智能建议</span>
              <el-button size="small" @click="loadAdvice" :loading="adviceLoading">
                <el-icon><MagicStick /></el-icon>
                生成
              </el-button>
            </div>
          </template>
          <div v-if="advice">
            <div class="advice-content">{{ advice.advice }}</div>
            <div v-if="advice.risks && advice.risks.length > 0" style="margin-top: 12px;">
              <div class="advice-label">风险提示</div>
              <el-tag
                v-for="(r, i) in advice.risks"
                :key="i"
                type="warning"
                size="small"
                style="margin: 2px 4px 2px 0;"
              >
                {{ r }}
              </el-tag>
            </div>
            <div v-if="advice.suggestions && advice.suggestions.length > 0" style="margin-top: 12px;">
              <div class="advice-label">操作建议</div>
              <div v-for="(s, i) in advice.suggestions" :key="i" class="advice-suggestion">
                <el-icon><Check /></el-icon>
                {{ s }}
              </div>
            </div>

            <!-- LLM大模型智能建议 -->
            <div v-if="advice.llm_advice?.enabled" class="llm-advice-section">
              <el-divider />
              <div class="pen-subtitle" style="margin-bottom: 10px;">
                <el-icon><MagicStick /></el-icon>
                DeepSeek 智能投资分析
              </div>

              <div v-if="advice.llm_advice.portfolio_score" class="analysis-card">
                <div class="analysis-header">
                  <span>组合评分</span>
                  <span class="score-value">{{ advice.llm_advice.portfolio_score }}/100</span>
                </div>
                <el-progress
                  :percentage="advice.llm_advice.portfolio_score"
                  :color="scoreColor(advice.llm_advice.portfolio_score)"
                  :stroke-width="8"
                />
              </div>

              <div v-if="advice.llm_advice.risk_assessment" class="analysis-card">
                <div class="analysis-header">
                  <span>风险评估</span>
                  <el-tag :type="levelTag(advice.llm_advice.risk_assessment.level)" size="small">
                    {{ advice.llm_advice.risk_assessment.level }}
                  </el-tag>
                </div>
                <div class="analysis-detail">{{ advice.llm_advice.risk_assessment.detail }}</div>
              </div>

              <div v-if="advice.llm_advice.market_outlook" class="analysis-card">
                <div class="analysis-header">
                  <span>市场展望</span>
                </div>
                <div class="analysis-detail">{{ advice.llm_advice.market_outlook }}</div>
              </div>

              <div v-if="advice.llm_advice.allocation_advice?.suggested_adjustments?.length" class="analysis-card">
                <div class="analysis-header" style="margin-bottom: 8px;">
                  <span>资产配置建议</span>
                </div>
                <div
                  v-for="(adj, i) in advice.llm_advice.allocation_advice.suggested_adjustments"
                  :key="i"
                  class="rebalance-item"
                >
                  <el-tag :type="actionTag(adj.action)" size="small">{{ adj.action }}</el-tag>
                  <span class="rebalance-target">{{ adj.fund }}</span>
                  <span class="rebalance-priority">{{ adj.ratio_change }}</span>
                  <div class="rebalance-reason">{{ adj.reason }}</div>
                </div>
              </div>

              <div v-if="advice.llm_advice.key_warnings?.length" class="analysis-card">
                <div class="analysis-header">
                  <span>关键风险提示</span>
                </div>
                <el-tag
                  v-for="(w, i) in advice.llm_advice.key_warnings"
                  :key="i"
                  type="warning"
                  size="small"
                  style="margin: 2px 4px 2px 0;"
                >
                  {{ w }}
                </el-tag>
              </div>

              <div v-if="advice.llm_advice.timing_advice" class="analysis-card">
                <div class="analysis-header">
                  <span>择时建议</span>
                </div>
                <div class="analysis-detail">{{ advice.llm_advice.timing_advice }}</div>
              </div>

              <div v-if="advice.llm_advice.summary" class="llm-summary">
                <el-icon><ChatDotRound /></el-icon>
                {{ advice.llm_advice.summary }}
              </div>
            </div>
          </div>
          <el-empty v-else description="点击生成获取智能建议" :image-size="80" />
        </el-card>
      </el-col>

      <el-col :span="8">
        <el-card shadow="never" style="margin-bottom: 16px;">
          <template #header>
            <div class="card-header">
              <span>持仓资讯</span>
              <el-button size="small" @click="loadNewsAnalysis" :loading="newsLoading">
                <el-icon><Refresh /></el-icon>
                获取最新资讯
              </el-button>
            </div>
          </template>
          <div v-if="newsResult?.news?.length">
            <div v-if="newsResult.llm_analysis?.overall_sentiment" class="news-sentiment-bar">
              <span class="news-sentiment-label">市场情绪：</span>
              <el-tag :type="newsSentimentTag(newsResult.llm_analysis.overall_sentiment)" size="large">
                {{ newsSentimentLabel(newsResult.llm_analysis.overall_sentiment) }}
              </el-tag>
              <span class="news-score">得分：{{ newsResult.llm_analysis.sentiment_score ?? '-' }}</span>
            </div>
            <div v-if="newsResult.llm_analysis?.summary" class="news-summary">
              {{ newsResult.llm_analysis.summary }}
            </div>
            <div v-if="newsResult.llm_analysis?.trading_advice" class="news-advice-bar">
              <el-tag :type="adviceDirectionTag(newsResult.llm_analysis.trading_advice.direction)" size="default">
                {{ newsResult.llm_analysis.trading_advice.direction }}
              </el-tag>
              <span>置信度：{{ newsResult.llm_analysis.trading_advice.confidence }}%</span>
              <div class="news-advice-detail">{{ newsResult.llm_analysis.trading_advice.detail }}</div>
            </div>
            <el-divider />
            <div class="news-list">
              <div v-for="(n, i) in newsResult.news.slice(0, 15)" :key="i" class="news-item">
                <div class="news-item-header">
                  <span class="news-stock-tag">{{ n.stock_name }}({{ n.stock_code }})</span>
                  <span class="news-date">{{ n.date?.slice(0, 10) }}</span>
                  <template v-if="newsAnalysisMap.has(i + 1)">
                    <el-tag
                      :type="newsSentimentTag(newsAnalysisMap.get(i + 1)!.sentiment)"
                      size="small"
                    >
                      {{ newsSentimentLabel(newsAnalysisMap.get(i + 1)!.sentiment) }}
                    </el-tag>
                    <el-tag
                      v-if="newsAnalysisMap.get(i + 1)!.impact"
                      :type="impactTag(newsAnalysisMap.get(i + 1)!.impact)"
                      size="small"
                    >
                      {{ newsAnalysisMap.get(i + 1)!.impact }}影响
                    </el-tag>
                  </template>
                </div>
                <a :href="n.url" target="_blank" class="news-title">{{ n.title }}</a>
                <div v-if="newsAnalysisMap.has(i + 1)" class="news-reason">
                  AI判断：{{ newsAnalysisMap.get(i + 1)!.reason }}
                </div>
                <div v-if="newsAnalysisMap.get(i + 1)?.affected_funds?.length" class="news-affected">
                  影响基金：
                  <el-tag
                    v-for="(fc, j) in newsAnalysisMap.get(i + 1)!.affected_funds"
                    :key="j"
                    size="small"
                    type="info"
                    style="margin: 2px 4px 2px 0;"
                  >
                    {{ fc }}
                  </el-tag>
                </div>
              </div>
            </div>
          </div>
          <div v-else-if="newsResult?.message" class="news-empty">
            {{ newsResult.message }}
          </div>
          <el-empty v-else description="点击获取持仓相关最新资讯" :image-size="60" />
        </el-card>

        <el-card shadow="never">
          <template #header>
            <div class="card-header">
              <span>多智能体深度分析</span>
              <el-button size="small" type="success" @click="loadMultiAgentAnalysis" :loading="maLoading">
                <el-icon><MagicStick /></el-icon>
                开始分析
              </el-button>
            </div>
          </template>

          <div v-if="multiAgentResult?.enabled && !maLoading" class="multi-agent-panel">
            <div v-if="multiAgentResult.news_sentiment" class="ma-news-header">
              <div class="ma-news-sentiment">
                <span class="ma-label">资讯情绪</span>
                <el-tag :type="newsSentimentTag(multiAgentResult.news_sentiment.overall)" size="large">
                  {{ newsSentimentLabel(multiAgentResult.news_sentiment.overall) }}
                </el-tag>
                <span class="ma-score">得分: {{ multiAgentResult.news_sentiment.score ?? '-' }}</span>
              </div>
              <div class="ma-news-stats">
                覆盖 {{ multiAgentResult.stock_count ?? 0 }} 只股票 · {{ multiAgentResult.news_count ?? 0 }} 条资讯
              </div>
              <div v-if="multiAgentResult.news_sentiment.key_topics?.length" class="ma-key-topics">
                <el-tag
                  v-for="(topic, i) in multiAgentResult.news_sentiment.key_topics"
                  :key="i"
                  size="small"
                  type="warning"
                  style="margin: 2px 4px 2px 0;"
                >
                  {{ topic }}
                </el-tag>
              </div>
            </div>
            <el-divider />
            <div class="ma-header">
              <span class="ma-label">组合共识</span>
              <el-tag :type="consensusTag(multiAgentResult.consensus)" size="large">
                {{ consensusLabel(multiAgentResult.consensus) }}
              </el-tag>
              <span class="ma-score">评分: {{ multiAgentResult.score ?? '-' }} (-100~+100)</span>
            </div>
            <el-progress
              :percentage="multiAgentResult.confidence ?? 0"
              :color="scoreColor(multiAgentResult.confidence ?? 0)"
              :stroke-width="6"
              style="margin-bottom: 12px;"
            />
            <div v-if="multiAgentResult.risk_level" class="ma-risk">
              风险等级: <el-tag :type="levelTag(multiAgentResult.risk_level)">{{ multiAgentResult.risk_level }}</el-tag>
            </div>

            <el-collapse>
              <el-collapse-item title="市场分析师" name="market">
                <div class="agent-text">{{ multiAgentResult.agents?.market_analyst || '暂无' }}</div>
              </el-collapse-item>
              <el-collapse-item title="基本面分析师" name="fundamental">
                <div class="agent-text">{{ multiAgentResult.agents?.fundamental_analyst || '暂无' }}</div>
              </el-collapse-item>
              <el-collapse-item title="技术分析师" name="technical">
                <div class="agent-text">{{ multiAgentResult.agents?.technical_analyst || '暂无' }}</div>
              </el-collapse-item>
              <el-collapse-item title="风险分析师" name="risk">
                <div class="agent-text">{{ multiAgentResult.agents?.risk_analyst || '暂无' }}</div>
              </el-collapse-item>
              <el-collapse-item title="策略师" name="strategist">
                <div class="agent-text">{{ multiAgentResult.agents?.strategist || '暂无' }}</div>
              </el-collapse-item>
            </el-collapse>

            <div v-if="multiAgentResult.strengths?.length" style="margin-top: 10px;">
              <div class="ma-subtitle">组合优势</div>
              <div v-for="(s, i) in multiAgentResult.strengths" :key="i" class="ma-item positive">
                <el-icon><Check /></el-icon> {{ s }}
              </div>
            </div>
            <div v-if="multiAgentResult.weaknesses?.length" style="margin-top: 8px;">
              <div class="ma-subtitle">组合劣势</div>
              <div v-for="(w, i) in multiAgentResult.weaknesses" :key="i" class="ma-item negative">
                <el-icon><Close /></el-icon> {{ w }}
              </div>
            </div>
            <div v-if="multiAgentResult.recommendation" class="ma-recommendation">
              <div class="ma-subtitle">综合建议</div>
              <div class="agent-text">{{ multiAgentResult.recommendation }}</div>
            </div>
          </div>
          <div v-else-if="multiAgentResult?.message && !maLoading" class="ma-empty">
            {{ multiAgentResult.message }}
          </div>
          <div v-else-if="multiAgentResult?.error && !maLoading" class="ma-error">
            分析失败: {{ multiAgentResult.error }}
          </div>
          <el-empty v-else description="点击「开始分析」启动多智能体辩论分析" :image-size="60" />
        </el-card>
      </el-col>
    </el-row>

    <el-dialog
      v-model="showAddDialog"
      :title="editingItem ? '编辑持仓' : '添加基金'"
      width="500px"
      @closed="resetForm"
    >
      <el-form :model="form" label-width="100px">
        <el-form-item label="基金代码" required>
          <el-input v-model="form.fund_code" placeholder="如：000001" @blur="fetchFundName" />
        </el-form-item>
        <el-form-item label="基金名称" required>
          <el-input v-model="form.fund_name" placeholder="如：华夏成长混合" />
        </el-form-item>
        <el-form-item label="投资金额(元)" required>
          <el-input-number v-model="form.amount" :min="0" :step="1000" style="width: 100%" />
        </el-form-item>
        <el-form-item label="成本价">
          <el-input-number v-model="form.cost_price" :min="0" :precision="4" :step="0.01" style="width: 100%" />
        </el-form-item>
        <el-form-item label="持有份额">
          <el-input-number v-model="form.shares" :min="0" :precision="2" :step="100" style="width: 100%" />
        </el-form-item>
        <el-form-item label="备注">
          <el-input v-model="form.notes" type="textarea" :rows="2" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showAddDialog = false">取消</el-button>
        <el-button type="primary" @click="saveItem" :loading="saving">
          {{ editingItem ? '更新' : '添加' }}
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, computed } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Wallet, Plus, Refresh, MagicStick, Check, ChatDotRound, Close, SuccessFilled } from '@element-plus/icons-vue'
import { portfolioApi, type PortfolioItem, type PortfolioNav, type MultiAgentNewsAnalysis, type NewsAnalysis, type PenetrationResult, type PortfolioAdvice, type EvaluateResult, type RuleSuggestion } from '@/api/portfolio'
import { fundApi } from '@/api/funds'

const loading = ref(false)
const portfolioList = ref<PortfolioItem[]>([])
const showAddDialog = ref(false)
const editingItem = ref<PortfolioItem | null>(null)
const saving = ref(false)

const form = reactive({
  fund_code: '',
  fund_name: '',
  amount: 0,
  cost_price: undefined as number | undefined,
  shares: undefined as number | undefined,
  notes: '',
})

const penLoading = ref(false)
const penetration = ref<PenetrationResult | null>(null)
const adviceLoading = ref(false)
const advice = ref<PortfolioAdvice | null>(null)

const navLoading = ref(false)
const navResult = ref<PortfolioNav | null>(null)

const navMap = computed(() => {
  const map: Record<string, PortfolioNav['items'][number]> = {}
  if (navResult.value?.items) {
    for (const item of navResult.value.items) {
      map[item._id] = item
    }
  }
  return map
})

async function loadNav() {
  navLoading.value = true
  try {
    const res = await portfolioApi.nav()
    if (res.success) {
      navResult.value = res.data
    }
  } catch (e) {
    ElMessage.error('获取净值失败')
    console.error('获取净值失败:', e)
  } finally {
    navLoading.value = false
  }
}

async function loadList() {
  loading.value = true
  try {
    const res = await portfolioApi.list()
    if (res.success) {
      portfolioList.value = res.data || []
    }
  } finally {
    loading.value = false
  }
}

async function fetchFundName() {
  const code = form.fund_code.trim()
  if (!code || code.length < 6) return
  try {
    const res = await fundApi.getInfo(code)
    if (res.success && res.data) {
      form.fund_name = res.data.info?.name || res.data.name || ''
    }
  } catch {
    // 忽略查询失败，用户可手动输入
  }
}

function editItem(item: PortfolioItem) {
  editingItem.value = item
  form.fund_code = item.fund_code
  form.fund_name = item.fund_name
  form.amount = item.amount
  form.cost_price = item.cost_price
  form.shares = item.shares
  form.notes = item.notes
  showAddDialog.value = true
}

function resetForm() {
  editingItem.value = null
  form.fund_code = ''
  form.fund_name = ''
  form.amount = 0
  form.cost_price = undefined
  form.shares = undefined
  form.notes = ''
}

async function saveItem() {
  if (!form.fund_code || !form.fund_name || !form.amount) {
    ElMessage.warning('请填写基金代码、名称和投资金额')
    return
  }
  saving.value = true
  try {
    if (editingItem.value) {
      await portfolioApi.update(editingItem.value._id, { ...form })
      ElMessage.success('更新成功')
    } else {
      await portfolioApi.add({ ...form })
      ElMessage.success('添加成功')
    }
    showAddDialog.value = false
    await loadList()
  } finally {
    saving.value = false
  }
}

async function removeItem(item: PortfolioItem) {
  try {
    await ElMessageBox.confirm(`确定删除 ${item.fund_name}（${item.fund_code}）吗？`, '确认删除', {
      type: 'warning',
    })
  } catch {
    return // 取消操作
  }
  try {
    await portfolioApi.remove(item._id)
    ElMessage.success('删除成功')
    await loadList()
  } catch (e) {
    ElMessage.error('删除失败，请稍后重试')
    console.error('删除持仓失败:', e)
  }
}

async function loadPenetration() {
  penLoading.value = true
  try {
    const res = await portfolioApi.penetration()
    if (res.success) {
      penetration.value = res.data
    }
  } catch (e) {
    ElMessage.error('穿透分析失败，请稍后重试')
    console.error('穿透分析失败:', e)
  } finally {
    penLoading.value = false
  }
}

async function loadAdvice() {
  adviceLoading.value = true
  try {
    const res = await portfolioApi.advice()
    if (res.success) {
      advice.value = res.data
    }
  } catch (e) {
    ElMessage.error('获取建议失败，请稍后重试')
    console.error('获取建议失败:', e)
  } finally {
    adviceLoading.value = false
  }
}

type TagType = 'primary' | 'success' | 'warning' | 'info' | 'danger'

function levelTag(level: string): TagType {
  const map: Record<string, TagType> = { '低': 'success', '中': 'warning', '高': 'danger' }
  return map[level] || 'info'
}

function scoreColor(score: number): string {
  if (score <= 30) return '#67c23a'
  if (score <= 60) return '#e6a23c'
  return '#f56c6c'
}

function diversifyTag(level: string): TagType {
  const map: Record<string, TagType> = { '优秀': 'success', '良好': 'success', '一般': 'warning', '较差': 'danger' }
  return map[level] || 'info'
}

function diversifyColor(score: number): string {
  if (score >= 70) return '#67c23a'
  if (score >= 40) return '#e6a23c'
  return '#f56c6c'
}

const maLoading = ref(false)
const multiAgentResult = ref<MultiAgentNewsAnalysis | null>(null)

async function loadMultiAgentAnalysis() {
  maLoading.value = true
  try {
    const res = await portfolioApi.multiAgentNewsAnalysis()
    if (res.success) {
      multiAgentResult.value = res.data
    }
  } catch (e) {
    console.error('多智能体分析失败:', e)
    multiAgentResult.value = { enabled: true, error: '请求失败，请稍后重试' }
  } finally {
    maLoading.value = false
  }
}

function consensusTag(c: string | undefined): TagType {
  const map: Record<string, TagType> = { bullish: 'success', neutral: 'info', bearish: 'danger' }
  return map[c || ''] || 'info'
}

function consensusLabel(c: string | undefined): string {
  const map: Record<string, string> = { bullish: '看多', neutral: '中性', bearish: '看空' }
  return map[c || ''] || c || '-'
}

function actionTag(action: string): TagType {
  const map: Record<string, TagType> = { '增持': 'success', '减持': 'danger', '维持': 'info', '调整': 'warning' }
  return map[action] || 'info'
}

const newsLoading = ref(false)
const newsResult = ref<NewsAnalysis | null>(null)

const newsAnalysisMap = computed(() => {
  const map = new Map<number, NonNullable<NonNullable<NewsAnalysis['llm_analysis']>['news_analysis']>[number]>()
  const items = newsResult.value?.llm_analysis?.news_analysis
  if (items) {
    for (const item of items) {
      map.set(item.news_index, item)
    }
  }
  return map
})

async function loadNewsAnalysis() {
  newsLoading.value = true
  try {
    const res = await portfolioApi.newsAnalysis()
    if (res.success) {
      newsResult.value = res.data
    }
  } catch (e) {
    newsResult.value = { enabled: false, news: [], message: '请求失败' }
    console.error('资讯分析失败:', e)
  } finally {
    newsLoading.value = false
  }
}

function newsSentimentTag(s: string): TagType {
  const map: Record<string, TagType> = { bullish: 'success', bearish: 'danger', neutral: 'info' }
  return map[s] || 'info'
}

function newsSentimentLabel(s: string): string {
  const map: Record<string, string> = { bullish: '利好 📈', bearish: '利空 📉', neutral: '中性' }
  return map[s] || s
}

function adviceDirectionTag(d: string): TagType {
  const map: Record<string, TagType> = { '增仓': 'success', '减仓': 'danger', '持有': 'info' }
  return map[d] || 'info'
}

function impactTag(impact: string): TagType {
  const map: Record<string, TagType> = { '高': 'danger', '中': 'warning', '低': 'info' }
  return map[impact] || 'info'
}

const evalLoading = ref(false)
const evalResult = ref<EvaluateResult | null>(null)
const actingMap = reactive<Record<string, boolean>>({})

async function loadRuleEvaluation() {
  evalLoading.value = true
  try {
    const res = await portfolioApi.evaluateRules()
    if (res.success) {
      evalResult.value = res.data
    }
  } catch (e) {
    ElMessage.error('规则评估失败')
    console.error('规则评估失败:', e)
  } finally {
    evalLoading.value = false
  }
}

async function confirmAction(sug: RuleSuggestion) {
  try {
    await ElMessageBox.confirm(
      `确认对 ${sug.fund_name} 执行「${sug.action}」操作？\n原因：${sug.detail}`,
      '确认执行',
      { type: 'warning' }
    )
  } catch {
    return
  }
  actingMap[sug.fund_id] = true
  try {
    const res = await portfolioApi.act({
      fund_id: sug.fund_id,
      action: sug.action,
      reason: sug.detail,
    })
    if (res.success) {
      ElMessage.success(`${sug.fund_name} 已${sug.action}`)
      if (evalResult.value) {
        evalResult.value.suggestions = evalResult.value.suggestions.filter(s => s.fund_id !== sug.fund_id)
      }
      await loadList()
      await loadNav()
    }
  } catch (e) {
    ElMessage.error('操作失败')
    console.error('执行操作失败:', e)
  } finally {
    actingMap[sug.fund_id] = false
  }
}

function ignoreSuggestion(fundId: string) {
  if (evalResult.value) {
    evalResult.value.suggestions = evalResult.value.suggestions.filter(s => s.fund_id !== fundId)
  }
}

loadList()
loadNav()
</script>

<style lang="scss" scoped>
.my-portfolio {
  padding: 20px;

  .page-header {
    margin-bottom: 20px;

    .page-title {
      font-size: 24px;
      font-weight: 700;
      color: var(--el-text-color-primary);
      display: flex;
      align-items: center;
      gap: 8px;
      margin: 0 0 8px 0;
    }

    .page-description {
      color: var(--el-text-color-secondary);
      margin: 0;
    }
  }

  .card-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    font-weight: 600;
  }

  .nav-summary {
    display: flex;
    gap: 32px;
    margin-top: 12px;
    padding: 12px 16px;
    background: var(--el-fill-color-light);
    border-radius: 6px;

    .nav-summary-item {
      display: flex;
      flex-direction: column;
      align-items: center;
      gap: 2px;

      .nav-summary-label {
        font-size: 12px;
        color: var(--el-text-color-secondary);
      }

      .nav-summary-value {
        font-size: 18px;
        font-weight: 700;
        color: var(--el-color-primary);
      }
    }
  }

  .sector-name {
    font-size: 12px;
    font-weight: 600;
    color: var(--el-text-color-primary);
    white-space: nowrap;
  }

  .sector-change {
    font-size: 12px;
    font-weight: 600;
  }

  .pen-stats {
    display: flex;
    gap: 24px;

    .pen-stat {
      display: flex;
      flex-direction: column;
      align-items: center;

      .pen-stat-value {
        font-size: 24px;
        font-weight: 700;
        color: var(--el-color-primary);
      }

      .pen-stat-label {
        font-size: 12px;
        color: var(--el-text-color-secondary);
        margin-top: 4px;
      }
    }
  }

  .pen-subtitle {
    font-weight: 600;
    margin-bottom: 8px;
  }

  .pen-stock-item {
    display: flex;
    justify-content: space-between;
    padding: 4px 0;
    border-bottom: 1px solid var(--el-border-color-lighter);

    .pen-stock-name {
      flex: 1;
    }

    .pen-stock-ratio {
      font-weight: 600;
      color: var(--el-color-primary);
    }
  }

  .advice-content {
    line-height: 1.6;
    white-space: pre-wrap;
    color: var(--el-text-color-primary);
  }

  .advice-label {
    font-weight: 600;
    margin-bottom: 4px;
    color: var(--el-text-color-secondary);
    font-size: 13px;
  }

  .advice-suggestion {
    display: flex;
    align-items: flex-start;
    gap: 6px;
    padding: 4px 0;
    line-height: 1.5;
    color: var(--el-color-success);
  }

  .llm-analysis, .llm-advice-section {
    .analysis-card {
      margin-bottom: 12px;
      padding: 10px;
      background: var(--el-fill-color-lighter);
      border-radius: 8px;

      .analysis-header {
        display: flex;
        justify-content: space-between;
        align-items: center;
        margin-bottom: 6px;
        font-weight: 600;
        font-size: 13px;
      }

      .analysis-detail {
        margin-top: 6px;
        font-size: 12px;
        color: var(--el-text-color-secondary);
        line-height: 1.5;
      }
    }

    .rebalance-item {
      padding: 6px 0;
      border-bottom: 1px dashed var(--el-border-color-lighter);

      &:last-child {
        border-bottom: none;
      }

      .rebalance-target {
        margin-left: 6px;
        font-weight: 600;
        font-size: 13px;
      }

      .rebalance-priority {
        margin-left: 4px;
        font-size: 11px;
        color: var(--el-text-color-secondary);
      }

      .rebalance-reason {
        margin-top: 2px;
        font-size: 12px;
        color: var(--el-text-color-secondary);
        line-height: 1.4;
      }
    }

    .llm-summary {
      margin-top: 12px;
      padding: 10px;
      background: var(--el-color-primary-light-9);
      border-radius: 8px;
      font-size: 13px;
      line-height: 1.6;
      color: var(--el-color-primary-dark-2);
      display: flex;
      gap: 6px;
    }

    .score-value {
      font-size: 18px;
      font-weight: 700;
      color: var(--el-color-primary);
    }

    .multi-agent-panel {
      .ma-news-header {
        background: var(--el-color-warning-light-9);
        border-radius: 8px;
        padding: 10px;
        margin-bottom: 4px;

        .ma-news-sentiment {
          display: flex;
          align-items: center;
          gap: 10px;
          margin-bottom: 6px;

          .ma-label { font-weight: 600; font-size: 14px; }
          .ma-score { font-size: 16px; font-weight: 700; color: var(--el-color-primary); margin-left: auto; }
        }

        .ma-news-stats {
          font-size: 12px;
          color: var(--el-text-color-secondary);
          margin-bottom: 6px;
        }

        .ma-key-topics {
          display: flex;
          flex-wrap: wrap;
        }
      }

      .ma-header {
        display: flex;
        align-items: center;
        gap: 10px;
        margin-bottom: 10px;

        .ma-label { font-weight: 600; font-size: 14px; }
        .ma-score { font-size: 16px; font-weight: 700; color: var(--el-color-primary); margin-left: auto; }
      }

      .ma-risk { margin-bottom: 10px; font-size: 13px; display: flex; align-items: center; gap: 6px; }

      .agent-text {
        font-size: 13px;
        line-height: 1.7;
        color: var(--el-text-color-regular);
        padding: 8px;
        background: var(--el-fill-color-light);
        border-radius: 6px;
      }

      .ma-subtitle {
        font-weight: 600;
        font-size: 13px;
        margin-bottom: 6px;
        color: var(--el-text-color-primary);
      }

      .ma-item {
        font-size: 13px;
        line-height: 1.6;
        display: flex;
        align-items: flex-start;
        gap: 4px;
        margin-bottom: 4px;

        &.positive { color: var(--el-color-success); }
        &.negative { color: var(--el-color-danger); }
      }

      .ma-recommendation {
        margin-top: 12px;
        padding-top: 10px;
        border-top: 1px solid var(--el-border-color-light);
      }
    }

    .ma-empty, .ma-error {
      font-size: 13px;
      color: var(--el-text-color-secondary);
      text-align: center;
      padding: 20px 0;
    }
    .ma-error { color: var(--el-color-danger); }
  }

  .news-sentiment-bar {
    display: flex;
    align-items: center;
    gap: 10px;
    margin-bottom: 10px;

    .news-sentiment-label { font-weight: 600; font-size: 14px; }
    .news-score { font-size: 16px; font-weight: 700; color: var(--el-color-primary); margin-left: auto; }
  }

  .news-summary {
    padding: 10px;
    background: var(--el-fill-color-lighter);
    border-radius: 8px;
    font-size: 13px;
    line-height: 1.6;
    margin-bottom: 10px;
    color: var(--el-text-color-regular);
  }

  .news-advice-bar {
    padding: 10px;
    background: var(--el-color-primary-light-9);
    border-radius: 8px;
    font-size: 13px;
    display: flex;
    align-items: center;
    gap: 8px;
    flex-wrap: wrap;

    .news-advice-detail {
      width: 100%;
      margin-top: 4px;
      font-size: 12px;
      color: var(--el-text-color-secondary);
      line-height: 1.5;
    }
  }

  .news-list {
    .news-item {
      padding: 8px 0;
      border-bottom: 1px solid var(--el-border-color-lighter);

      &:last-child { border-bottom: none; }

      .news-item-header {
        display: flex;
        align-items: center;
        gap: 6px;
        margin-bottom: 4px;
        flex-wrap: wrap;

        .news-stock-tag {
          font-size: 12px;
          color: var(--el-color-primary);
          font-weight: 600;
        }

        .news-date {
          font-size: 11px;
          color: var(--el-text-color-placeholder);
        }
      }

      .news-title {
        font-size: 13px;
        color: var(--el-text-color-primary);
        text-decoration: none;
        line-height: 1.5;
        display: block;

        &:hover { color: var(--el-color-primary); }
      }

      .news-reason {
        margin-top: 4px;
        font-size: 12px;
        color: var(--el-text-color-secondary);
        font-style: italic;
      }

      .news-affected {
        margin-top: 6px;
        font-size: 12px;
        color: var(--el-text-color-secondary);
      }
    }
  }

  .news-empty {
    font-size: 13px;
    color: var(--el-text-color-secondary);
    text-align: center;
    padding: 20px 0;
  }

  .eval-all-pass {
    text-align: center;
    padding: 24px;
    color: var(--el-color-success);
    font-size: 15px;
    font-weight: 600;
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 8px;
  }

  .eval-suggestion {
    padding: 12px;
    margin-bottom: 10px;
    border-radius: 8px;
    border-left: 4px solid var(--el-color-warning);

    &.severity-high {
      border-left-color: var(--el-color-danger);
      background: var(--el-color-danger-light-9);
    }

    &.severity-medium {
      border-left-color: var(--el-color-warning);
      background: var(--el-color-warning-light-9);
    }

    .eval-suggestion-header {
      display: flex;
      align-items: center;
      gap: 8px;
      margin-bottom: 8px;

      .eval-rule-name {
        font-weight: 700;
        font-size: 14px;
      }

      .eval-fund-name {
        color: var(--el-color-primary);
        font-weight: 600;
      }
    }

    .eval-suggestion-body {
      margin-bottom: 10px;

      .eval-condition {
        font-size: 13px;
        color: var(--el-text-color-regular);
        margin-bottom: 4px;

        strong {
          color: var(--el-color-danger);
        }
      }

      .eval-detail {
        font-size: 13px;
        color: var(--el-text-color-secondary);
        line-height: 1.5;
        margin-bottom: 6px;
      }

      .eval-suggestion-action {
        font-size: 13px;
        display: flex;
        align-items: center;
        gap: 6px;
      }
    }

    .eval-suggestion-footer {
      display: flex;
      gap: 8px;
    }
  }
}
</style>
