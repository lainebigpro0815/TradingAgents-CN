<template>
  <div class="trading-rules-page">
    <div class="page-header">
      <h1 class="page-title">
        <el-icon><Setting /></el-icon>
        交易规则
      </h1>
      <p class="page-subtitle">四层决策体系：战略定方向 → 结构找瓶颈 → 战术选赛道 → 执行管操作。</p>
      <el-button
        type="warning"
        :icon="analyzeLoading ? undefined : undefined"
        :loading="analyzeLoading"
        :disabled="!deepseekEnabled"
        @click="triggerAnalysis"
        style="margin-top: 12px"
      >
        <template v-if="analyzeLoading">AI 深度分析中...</template>
        <template v-else>🔬 AI 深度分析</template>
      </el-button>
      <el-tooltip v-if="!deepseekEnabled" content="DeepSeek 未配置或未启用，请在环境变量中设置 DEEPSEEK_ENABLED=true 和 DEEPSEEK_API_KEY" placement="bottom">
        <el-icon style="margin-left: 8px; color: var(--el-color-warning); cursor: help"><QuestionFilled /></el-icon>
      </el-tooltip>
    </div>

    <el-row :gutter="20">
      <!-- 左侧：3 标签页 -->
      <el-col :span="17">
        <el-card shadow="never" class="rules-card">
          <el-tabs v-model="activeTab" type="border-card">
            <!-- ========== Tab 1: 战略层 ========== -->
            <el-tab-pane name="strategy">
              <template #label>
                <span class="tab-label"><strong>战略层</strong> 康波周期定位</span>
              </template>

              <div class="strategy-phase">
                <div class="phase-indicator">
                  <span class="phase-dot active"></span>
                  <span class="phase-text">
                    {{ strategyData?.enabled && strategyData?.kondratiev_cycle
                      ? '当前周期：' + strategyData.kondratiev_cycle.current_phase + ' · ' + (strategyData.kondratiev_cycle.key_drivers?.[0] || '')
                      : '当前周期：第五波 · 信息技术 / AI 浪潮' }}
                  </span>
                  <el-select
                    :model-value="params.kondratiev_phase"
                    @update:model-value="saveParam('kondratiev_phase', $event)"
                    size="small"
                    style="width: 120px; margin-left: 8px"
                  >
                    <el-option label="繁荣期" value="繁荣期" />
                    <el-option label="平台期" value="平台期" />
                    <el-option label="衰退期" value="衰退期" />
                  </el-select>
                </div>
              </div>

              <el-table :data="kondratievWaves" size="small" style="margin-top: 16px">
                <el-table-column prop="wave" label="康波" width="80" />
                <el-table-column prop="period" label="时间" width="130" />
                <el-table-column prop="tech" label="主导技术" width="150" />
                <el-table-column prop="industry" label="代表产业" />
              </el-table>

              <!-- 四维度分析摘要 -->
              <template v-if="strategyData?.enabled && strategyData?.four_dimension_analysis">
                <h4 class="section-title">四维度市场分析</h4>
                <el-row :gutter="12">
                  <el-col :span="6" v-if="strategyData.four_dimension_analysis.macro_policy">
                    <div class="dimension-card">
                      <div class="dim-label">📊 宏观周期与政策</div>
                      <div class="dim-body">{{ strategyData.four_dimension_analysis.macro_policy.summary }}</div>
                      <div class="dim-tags">
                        <el-tag size="small">{{ strategyData.four_dimension_analysis.macro_policy.inventory_cycle }}</el-tag>
                      </div>
                    </div>
                  </el-col>
                  <el-col :span="6" v-if="strategyData.four_dimension_analysis.capital_flow">
                    <div class="dimension-card">
                      <div class="dim-label">💰 资金与机构行为</div>
                      <div class="dim-body">{{ strategyData.four_dimension_analysis.capital_flow.summary }}</div>
                      <div class="dim-tags">
                        <el-tag v-for="s in strategyData.four_dimension_analysis.capital_flow.main_force_top5?.slice(0,3)" :key="s" size="small" type="warning">{{ s }}</el-tag>
                      </div>
                    </div>
                  </el-col>
                  <el-col :span="6" v-if="strategyData.four_dimension_analysis.industry_prosperity">
                    <div class="dimension-card">
                      <div class="dim-label">🏭 产业景气与趋势</div>
                      <div class="dim-body">{{ strategyData.four_dimension_analysis.industry_prosperity.summary }}</div>
                      <div class="dim-tags">
                        <el-tag v-for="t in strategyData.four_dimension_analysis.industry_prosperity.undeniable_trends?.slice(0,2)" :key="t" size="small" type="success">{{ t }}</el-tag>
                      </div>
                    </div>
                  </el-col>
                  <el-col :span="6" v-if="strategyData.four_dimension_analysis.technical_valuation">
                    <div class="dimension-card">
                      <div class="dim-label">📈 技术形态与估值</div>
                      <div class="dim-body">{{ strategyData.four_dimension_analysis.technical_valuation.summary }}</div>
                      <div class="dim-tags">
                        <el-tag size="small" type="danger">{{ strategyData.four_dimension_analysis.technical_valuation.high_valuation_sectors }}</el-tag>
                        <el-tag size="small" type="success">{{ strategyData.four_dimension_analysis.technical_valuation.low_valuation_sectors }}</el-tag>
                      </div>
                    </div>
                  </el-col>
                </el-row>
              </template>

              <h4 class="section-title">本轮主导产业群（AI 分析）</h4>
              <template v-if="strategyData?.enabled && strategyData?.industry_chain?.length">
                <div class="industry-chain">
                  <div v-for="(node, i) in strategyData.industry_chain" :key="node.name" class="chain-node-wrap">
                    <div class="chain-node">
                      <div class="node-name">{{ node.name }}</div>
                      <div class="node-role">{{ node.position }}</div>
                      <div class="node-signal-dot">
                        <span v-if="node.signal === 'green'" style="color:#67c23a">🟢</span>
                        <span v-else-if="node.signal === 'yellow'" style="color:#e6a23c">🟡</span>
                        <span v-else style="color:#f56c6c">🔴</span>
                      </div>
                      <div class="node-desc">{{ node.analysis }}</div>
                      <div class="node-funds" v-if="node.matched_funds?.length">
                        <el-tag v-for="f in node.matched_funds.slice(0, 3)" :key="f.code" size="small" type="success">
                          {{ f.code }}
                        </el-tag>
                      </div>
                    </div>
                    <div v-if="i < strategyData.industry_chain.length - 1" class="chain-arrow">→</div>
                  </div>
                </div>
              </template>
              <template v-else>
                <div class="industry-chain">
                  <div v-for="(node, i) in industryChain" :key="node.name" class="chain-node-wrap">
                    <div class="chain-node">
                      <div class="node-name">{{ node.name }}</div>
                      <div class="node-role">{{ node.role }}</div>
                      <div class="node-funds">
                        <el-tag v-for="f in node.funds" :key="f" size="small" type="info">{{ f }}</el-tag>
                      </div>
                    </div>
                    <div v-if="i < industryChain.length - 1" class="chain-arrow">→</div>
                  </div>
                </div>
              </template>

              <h4 class="section-title">康波对操作的含义</h4>
              <template v-if="strategyData?.enabled && strategyData?.phase_strategies?.length">
                <el-table :data="strategyData.phase_strategies" size="small">
                  <el-table-column label="阶段" width="160">
                    <template #default="{ row }">{{ row.phase }}</template>
                  </el-table-column>
                  <el-table-column label="仓位/配置" width="150">
                    <template #default="{ row }">
                      <strong>{{ row.allocation }}</strong>
                    </template>
                  </el-table-column>
                  <el-table-column prop="strategy" label="主线策略" />
                  <el-table-column label="重点板块">
                    <template #default="{ row }">
                      <el-tag v-for="s in row.focus_sectors" :key="s" size="small" style="margin:1px">{{ s }}</el-tag>
                    </template>
                  </el-table-column>
                </el-table>
              </template>
              <template v-else>
                <el-table :data="phaseStrategy" size="small">
                  <el-table-column label="康波阶段" width="160">
                    <template #default="{ row }">{{ row.icon }} {{ row.phase }}</template>
                  </el-table-column>
                  <el-table-column label="仓位倾向" width="130">
                    <template #default="{ row }"><strong>{{ row.position }}</strong></template>
                  </el-table-column>
                  <el-table-column prop="strategy" label="主线策略" />
                  <el-table-column prop="defense" label="防御品种" />
                </el-table>
              </template>

              <el-alert
                :title="strategyData?.enabled && strategyData?.current_judgment
                  ? strategyData.current_judgment.core_logic + '（置信度：' + Math.round((strategyData.current_judgment.confidence || 0) * 100) + '%）'
                  : '当前判断（2026-05）：AI 产业处于繁荣期。高仓位合理，但需保留 ≥30% 现金应对波动。'"
                type="success"
                :closable="false"
                show-icon
                style="margin-top: 16px"
              />
            </el-tab-pane>

            <!-- ========== Tab 2: 战术层 ========== -->
            <el-tab-pane name="tactics">
              <template #label>
                <span class="tab-label"><strong>战术层</strong> 主线判断</span>
              </template>

              <h4 class="section-title">主线判断四信号</h4>
              <template v-if="tacticsData?.enabled && tacticsData?.four_signals?.length">
                <el-table :data="tacticsData.four_signals" size="small">
                  <el-table-column prop="name" label="信号" width="120" />
                  <el-table-column label="状态" width="100">
                    <template #default="{ row }">
                      <el-tag :type="row.status === 'green' ? 'success' : row.status === 'yellow' ? 'warning' : 'danger'" size="small">
                        {{ row.status === 'green' ? '🟢 主线' : row.status === 'yellow' ? '🟡 观察' : '🔴 非主线' }}
                      </el-tag>
                    </template>
                  </el-table-column>
                  <el-table-column prop="detail" label="当前细节" min-width="220" />
                  <el-table-column label="受影响板块">
                    <template #default="{ row }">
                      <el-tag v-for="s in row.affected_sectors" :key="s" size="small" style="margin:1px">{{ s }}</el-tag>
                    </template>
                  </el-table-column>
                </el-table>
              </template>
              <template v-else>
                <el-table :data="fourSignals" size="small">
                  <el-table-column prop="signal" label="信号" width="120" />
                  <el-table-column label="🟢 主线标志" min-width="200">
                    <template #default="{ row }">{{ row.green }}</template>
                  </el-table-column>
                  <el-table-column label="🔴 非主线标志" min-width="200">
                    <template #default="{ row }">{{ row.red }}</template>
                  </el-table-column>
                </el-table>
              </template>

              <h4 class="section-title">当前主线排名（AI 分析 · 3-6个月维度）</h4>
              <template v-if="tacticsData?.enabled && tacticsData?.mainline_ranking?.length">
                <el-table :data="tacticsData.mainline_ranking" size="small">
                  <el-table-column label="排名" width="60">
                    <template #default="{ row }">#{{ row.rank }}</template>
                  </el-table-column>
                  <el-table-column prop="name" label="主线方向" width="140" />
                  <el-table-column label="梯队" width="100">
                    <template #default="{ row }">
                      <el-tag v-if="row.echelon" :type="String(row.echelon).includes('第一') ? '' : 'info'" size="small">{{ row.echelon }}</el-tag>
                      <span v-else style="color:var(--el-text-color-secondary)">-</span>
                    </template>
                  </el-table-column>
                  <el-table-column label="所处阶段" width="110">
                    <template #default="{ row }">
                      <template v-if="row.phase">
                        <el-tag :type="String(row.phase).includes('强化初') ? 'success' : String(row.phase).includes('强化中') ? 'warning' : 'danger'" size="small">
                          {{ row.phase }}
                        </el-tag>
                      </template>
                      <span v-else style="color:var(--el-text-color-secondary)">-</span>
                    </template>
                  </el-table-column>
                  <el-table-column label="核心逻辑" min-width="180">
                    <template #default="{ row }">
                      {{ row.core_logic || row.logic || '-' }}
                    </template>
                  </el-table-column>
                  <el-table-column label="置信度" width="90">
                    <template #default="{ row }">
                      <el-tag v-if="row.confidence != null" :type="row.confidence >= 0.7 ? 'success' : row.confidence >= 0.4 ? 'warning' : 'info'" size="small">
                        {{ Math.round(row.confidence * 100) }}%
                      </el-tag>
                      <span v-else style="color:var(--el-text-color-secondary)">-</span>
                    </template>
                  </el-table-column>
                  <el-table-column label="推荐基金" width="150">
                    <template #default="{ row }">
                      <template v-if="row.matched_funds?.length">
                        <el-tag v-for="f in row.matched_funds.slice(0, 3)" :key="f.code" size="small" type="success" style="margin:1px">
                          {{ f.code }}
                        </el-tag>
                      </template>
                      <span v-else style="color:var(--el-text-color-secondary);font-size:12px">暂无匹配</span>
                    </template>
                  </el-table-column>
                </el-table>

                <!-- 梯队总结 -->
                <div v-if="tacticsData.echelon_summary" class="echelon-cards" style="margin-top:12px">
                  <el-alert :title="'第一梯队：' + tacticsData.echelon_summary.first_echelon" type="success" :closable="false" show-icon style="margin-bottom:6px" />
                  <el-alert :title="'第二梯队：' + tacticsData.echelon_summary.second_echelon" type="warning" :closable="false" show-icon style="margin-bottom:6px" />
                  <el-alert :title="'观察名单：' + tacticsData.echelon_summary.watch_list" type="info" :closable="false" show-icon />
                </div>
              </template>
              <template v-else>
                <el-table :data="mainThemes" size="small">
                  <el-table-column prop="sector" label="赛道" width="160" />
                  <el-table-column label="主线概率" width="120">
                    <template #default="{ row }">
                      <el-tag :type="row.probColor" size="small">{{ row.prob }}</el-tag>
                    </template>
                  </el-table-column>
                  <el-table-column prop="summary" label="一句话" />
                </el-table>
              </template>

              <!-- 风险 & 观察指标 -->
              <template v-if="tacticsData?.enabled && tacticsData?.key_risk">
                <h4 class="section-title">关键风险与观察指标</h4>
                <el-row :gutter="16">
                  <el-col :span="12">
                    <el-alert
                      :title="'⚠️ ' + tacticsData.key_risk.risk_name"
                      :description="tacticsData.key_risk.risk_detail"
                      :type="tacticsData.key_risk.severity === 'high' ? 'error' : 'warning'"
                      :closable="false"
                      show-icon
                    />
                  </el-col>
                  <el-col :span="12" v-if="tacticsData.observation_indicator">
                    <el-alert
                      :title="'🔍 ' + tacticsData.observation_indicator.indicator_name"
                      :description="tacticsData.observation_indicator.what_to_watch"
                      type="info"
                      :closable="false"
                      show-icon
                    >
                      <template #default>
                        <div style="font-size:12px;margin-top:8px">
                          <div>📈 偏多：{{ tacticsData.observation_indicator.bullish_scenario }}</div>
                          <div>📉 偏空：{{ tacticsData.observation_indicator.bearish_scenario }}</div>
                        </div>
                      </template>
                    </el-alert>
                  </el-col>
                </el-row>
              </template>

              <h4 class="section-title">持有纪律：什么时候不该卖</h4>
              <template v-if="tacticsData?.enabled && tacticsData?.hold_discipline?.length">
                <el-table :data="tacticsData.hold_discipline" size="small">
                  <el-table-column prop="rule" label="纪律" width="160" />
                  <el-table-column prop="description" label="操作规范" min-width="200" />
                  <el-table-column prop="trigger_condition" label="触发条件" width="180" />
                </el-table>
              </template>
              <template v-else>
                <el-table :data="holdDiscipline" size="small">
                  <el-table-column prop="situation" label="情境" width="160" />
                  <el-table-column prop="question" label="真正该问的问题" />
                </el-table>
              </template>

              <el-alert
                v-if="tacticsData?.enabled && tacticsData?.sell_signals?.length"
                :title="'卖出纪律：' + tacticsData.sell_signals.filter(s => s.severity === 'high').map(s => s.signal).join('、')"
                type="warning"
                :closable="false"
                show-icon
                style="margin-top: 16px"
              >
                <template #default>
                  <ul style="margin:4px 0 0 16px;font-size:12px">
                    <li v-for="s in tacticsData.sell_signals.filter(x => x.severity !== 'high')" :key="s.signal">
                      {{ s.signal }}：{{ s.description }}
                    </li>
                  </ul>
                </template>
              </el-alert>
              <el-alert
                v-else
                title="唯一该卖的信号：供需矛盾逆转。不是涨多了，不是别的涨了，而是供给跟上了或需求萎缩了。"
                type="warning"
                :closable="false"
                show-icon
                style="margin-top: 16px"
              />
            </el-tab-pane>

            <!-- ========== Tab 3: 结构层 ========== -->
            <el-tab-pane name="structure">
              <template #label>
                <span class="tab-label"><strong>结构层</strong> 瓶颈分析</span>
              </template>

              <!-- 操作栏 -->
              <div style="display:flex;gap:12px;align-items:center;margin-bottom:16px">
                <el-select v-model="structureSector" size="default" style="width:180px" filterable>
                  <el-option v-for="s in sectors" :key="s" :label="s" :value="s" />
                </el-select>
                <el-button type="primary" :loading="structureLoading" @click="loadStructureLayer">🔬 AI 瓶颈分析</el-button>
                <el-tag v-if="structureData" type="success">已分析</el-tag>
              </div>
              <el-collapse style="margin-bottom:12px">
                <el-collapse-item title="📐 概率→决策对照表（点击展开）" name="ref">
                  <el-table :data="decisionRef" size="small" border>
                    <el-table-column prop="range" label="后验概率" width="100" />
                    <el-table-column label="决策" width="100"><template #default="{row}"><strong>{{ row.action }}</strong></template></el-table-column>
                    <el-table-column prop="meaning" label="含义" min-width="200" />
                    <el-table-column prop="hold" label="持有" width="90" />
                    <el-table-column prop="next" label="下次做什么" min-width="180" />
                  </el-table>
                </el-collapse-item>
              </el-collapse>

              <template v-if="structureData">
                <!-- 板块概览 -->
                <el-alert type="info" :closable="false" show-icon style="margin-bottom:12px">
                  <template #title>{{ structureData.sector }} 贝叶斯分析报告</template>
                  <strong>产业链：</strong>{{ structureData.supply_chain }}<br/>
                  <strong>结论：</strong>{{ structureData.overall_assessment }}
                </el-alert>

                <!-- 四个核心指标 -->
                <el-row :gutter="16" style="margin-bottom:16px">
                  <el-col :span="6">
                    <el-statistic title="识别瓶颈" :value="structureData.bottlenecks.length" suffix="个" />
                  </el-col>
                  <el-col :span="6">
                    <el-statistic title="组合先验 P(H)" :value="(structureData.combined_prior*100).toFixed(0)" suffix="%" />
                  </el-col>
                  <el-col :span="6">
                    <el-statistic title="信念增强" :value="structureData.bottlenecks.filter(b=>b.posterior>b.prior_probability).length + '/' + structureData.bottlenecks.length" />
                  </el-col>
                  <el-col :span="6">
                    <el-statistic title="最高后验" :value="(Math.max(...structureData.bottlenecks.map(b=>b.posterior))*100).toFixed(0)" suffix="%" />
                  </el-col>
                </el-row>

                <!-- 瓶颈排名表 -->
                <el-table :data="[...structureData.bottlenecks].sort((a,b)=>b.posterior-a.posterior)" size="small" stripe style="margin-bottom:16px">
                  <el-table-column type="index" label="#" width="36" />
                  <el-table-column prop="name" label="瓶颈" min-width="120">
                    <template #default="{row}">
                      <span>{{ row.posterior > row.prior_probability ? '🟢' : '🔴' }} {{ row.name }}</span>
                    </template>
                  </el-table-column>
                  <el-table-column label="先验" width="60" align="center">
                    <template #default="{row}">{{ (row.prior_probability*100).toFixed(0) }}%</template>
                  </el-table-column>
                  <el-table-column label="后验" width="90" align="center">
                    <template #default="{row}">
                      <span :style="{fontWeight:'700',color:row.posterior>=0.65?'#10b981':row.posterior>=0.45?'#f59e0b':'#ef4444'}">
                        {{ (row.posterior*100).toFixed(0) }}% ({{ row.posterior>=row.prior_probability?'+':'' }}{{ ((row.posterior-row.prior_probability)*100).toFixed(0) }}%)
                      </span>
                    </template>
                  </el-table-column>
                  <el-table-column label="决策" width="110" align="center">
                    <template #default="{row}">
                      <el-tag :type="['strong_buy','buy'].includes(row.decision.action)?'success':['accumulate','watch'].includes(row.decision.action)?'warning':'danger'" size="small">
                        {{ {strong_buy:'🟢 重仓',buy:'🟢 建仓',accumulate:'🟡 小仓',watch:'🟡 观察',lighten:'🟠 减仓',exit_half:'🔴 减半',stop_loss:'🔴 清仓'}[row.decision.action] }}
                      </el-tag>
                    </template>
                  </el-table-column>
                  <el-table-column label="持有" width="80" align="center">
                    <template #default="{row}">{{ row.decision.hold_days }}天</template>
                  </el-table-column>
                  <el-table-column label="凯利" width="55" align="center">
                    <template #default="{row}">{{ (row.decision.kelly_fraction*100).toFixed(0) }}%</template>
                  </el-table-column>
                  <el-table-column label="推荐基金" min-width="200">
                    <template #default="{row}">
                      <el-tag v-for="f in (row.funds||[]).slice(0,2)" :key="f.code" size="small" effect="plain" style="margin:1px">{{ f.code }}</el-tag>
                    </template>
                  </el-table-column>
                </el-table>

                <!-- 最终结论 -->
                <el-alert type="success" :closable="false" show-icon style="margin-bottom:12px">
                  <template #title>💰 最终结论</template>
                  <template v-if="structureData.bottlenecks.length >= 2">
                    <strong>重点关注「{{ [...structureData.bottlenecks].sort((a,b)=>b.posterior-a.posterior)[0].name }}」</strong>(后验{{ ([...structureData.bottlenecks].sort((a,b)=>b.posterior-a.posterior)[0].posterior*100).toFixed(0) }}%)，
                    其次是「{{ [...structureData.bottlenecks].sort((a,b)=>b.posterior-a.posterior)[1].name }}」(后验{{ ([...structureData.bottlenecks].sort((a,b)=>b.posterior-a.posterior)[1].posterior*100).toFixed(0) }}%)。
                    资金向后验最高的瓶颈集中配置。
                  </template>
                  <div style="margin-top:8px">
                    <strong>🛒 推荐基金：</strong>
                    <el-tag v-for="f in structureData.bottlenecks[0].funds?.slice(0,3)" :key="f.code" size="small" type="warning" style="margin:2px">{{ f.code }} {{ f.name }}</el-tag>
                  </div>
                </el-alert>

                <!-- 各瓶颈详情（可展开） -->
                <h4 style="margin-bottom:8px">📋 各瓶颈证据详情</h4>
                <el-collapse>
                  <el-collapse-item v-for="bn in [...structureData.bottlenecks].sort((a,b)=>b.posterior-a.posterior)" :key="bn.name" :title="`${bn.posterior>bn.prior_probability?'🟢':'🔴'} [${bn.type}] ${bn.name} — 先验${(bn.prior_probability*100).toFixed(0)}% → 后验${(bn.posterior*100).toFixed(0)}% | ${bn.decision.rationale}`">
                    <p><strong>描述：</strong>{{ bn.description }}</p>
                    <p v-if="bn.related_companies?.length"><strong>相关：</strong>{{ bn.related_companies.join('、') }}</p>
                    <p v-if="bn.trigger_events?.length"><strong>触发：</strong>{{ bn.trigger_events.join('、') }}</p>
                    <p><strong>下次行动：</strong>{{ bn.decision.next_action }}</p>
                    <template v-if="bn.evidence?.length">
                      <p style="margin-top:8px"><strong>证据：</strong></p>
                      <ul style="font-size:13px;margin:0">
                        <li v-for="ev in bn.evidence" :key="ev.description">
                          {{ ev.direction==='bullish'?'🟢':'🔴' }} [{{ ev.type }}] {{ ev.description }}
                          (强度{{ (ev.strength*100).toFixed(0) }}%)
                        </li>
                      </ul>
                    </template>
                  </el-collapse-item>
                </el-collapse>
              </template>

              <el-empty v-if="!structureData && !structureLoading" description="选板块 → 点「AI瓶颈分析」→ 自动出结论" />
            </el-tab-pane>

            <!-- ========== Tab 4: 量化交易规则 ========== -->
            <el-tab-pane name="quant">
              <template #label>
                <span class="tab-label"><strong>量化</strong> 交易规则</span>
              </template>

              <h4 class="section-title">3.1 账户总控</h4>
              <el-table :data="accountRules" size="small">
                <el-table-column prop="rule" label="规则" width="180" />
                <el-table-column label="量化标准" width="160">
                  <template #default="{ row }">
                    <template v-if="row.editable !== false">
                      <el-input-number
                        :model-value="(params as any)[row.param]"
                        @update:model-value="saveParam(row.param, $event)"
                        :min="0" :max="100" size="small"
                        controls-position="right" style="width: 100%"
                      />
                    </template>
                    <template v-else>{{ row.display }}</template>
                  </template>
                </el-table-column>
                <el-table-column prop="unit" label="单位" width="80" />
              </el-table>

              <h4 class="section-title">3.2 持仓分类（按波动率）</h4>
              <el-table :data="positionClasses" size="small">
                <el-table-column prop="class" label="类别" width="120" />
                <el-table-column prop="typical" label="典型持仓" min-width="200" />
                <el-table-column prop="volatility" label="波动特征" width="170" />
                <el-table-column label="止损阈值" width="120">
                  <template #default="{ row }">
                    <el-input-number
                      :model-value="(params as any)[row.param]"
                      @update:model-value="saveParam(row.param, $event)"
                      :min="5" :max="50" size="small"
                      controls-position="right" style="width: 100%"
                    />
                  </template>
                </el-table-column>
              </el-table>

              <h4 class="section-title">3.3 买入规则</h4>
              <el-table :data="buyRules" size="small">
                <el-table-column prop="rule" label="规则" width="160" />
                <el-table-column label="量化标准" width="200">
                  <template #default="{ row }">
                    <template v-if="row.param">
                      <el-input-number
                        :model-value="(params as any)[row.param]"
                        @update:model-value="saveParam(row.param, $event)"
                        :min="row.min ?? 0" :max="row.max ?? 99999" size="small"
                        controls-position="right" style="width: 100%"
                      />
                    </template>
                    <template v-else>{{ row.display }}</template>
                  </template>
                </el-table-column>
                <el-table-column prop="unit" label="单位" width="80" />
              </el-table>

              <h4 class="section-title">3.4 卖出规则（主线驱动）</h4>
              <el-alert
                title="核心原则：主线在 → 持有。主线不在 → 止盈切换。涨跌幅只是辅助信号。"
                type="error" :closable="false" show-icon style="margin-bottom: 12px"
              />

              <h5>第一步：判断持仓主线状态</h5>
              <el-table :data="mainlineStatus" size="small">
                <el-table-column label="主线状态" width="130">
                  <template #default="{ row }">{{ row.icon }} {{ row.status }}</template>
                </el-table-column>
                <el-table-column prop="criteria" label="识别标准" />
                <el-table-column prop="action" label="操作" />
              </el-table>

              <h5 style="margin-top: 16px">第三步：急涨波动管理</h5>
              <el-table :data="surgeRules" size="small">
                <el-table-column prop="condition" label="条件" width="200" />
                <el-table-column prop="action" label="动作" width="120" />
                <el-table-column prop="logic" label="逻辑" />
              </el-table>

              <h5 style="margin-top: 16px">第四步：止损底线 + 尾随止损</h5>
              <el-alert
                title="尾随止损：止损线 = 阶段最高价 × (1 − 阈值)，止损线只往上走。"
                type="warning" :closable="false" show-icon
              />
              <el-table :data="stopLossRules" size="small" style="margin-top: 12px">
                <el-table-column prop="class" label="类别" width="160" />
                <el-table-column prop="action" label="动作" width="160" />
              </el-table>

              <h4 class="section-title">3.5 操作频率与决策层级</h4>
              <el-table :data="operationFreq" size="small">
                <el-table-column prop="freq" label="频率" width="120" />
                <el-table-column prop="do" label="做什么" min-width="250" />
                <el-table-column prop="dont" label="不做什么" min-width="200" />
              </el-table>

              <h4 class="section-title">3.6 触发即卖——心理防身术</h4>
              <p class="section-desc">触及止损线时，你会经历这 5 个念头——提前知道就能识别：</p>
              <div class="psychology-cards">
                <div v-for="(item, i) in psychologyDefenses" :key="i" class="psych-card">
                  <div class="psych-number">{{ i + 1 }}</div>
                  <div class="psych-content">
                    <div class="psych-thought">"{{ item.thought }}"</div>
                    <div class="psych-bias">→ {{ item.bias }}</div>
                    <div class="psych-action">→ <strong>{{ item.action }}</strong></div>
                  </div>
                </div>
              </div>
              <el-alert
                title="执行纪律：触发即卖，不看分时图、不查研报、不问别人。"
                type="error" :closable="false" show-icon style="margin-top: 12px"
              />
            </el-tab-pane>
          </el-tabs>
        </el-card>
      </el-col>

      <!-- 右侧面板 -->
      <el-col :span="7">
        <el-card shadow="never" class="side-card">
          <template #header>
            <div class="card-header">
              <span>规则检查</span>
              <el-button size="small" type="primary" @click="runCheck" :loading="checkLoading">
                <el-icon><Finished /></el-icon>
                运行检查
              </el-button>
            </div>
          </template>
          <div v-if="checkResult">
            <el-result
              :icon="checkResult.passed ? 'success' : 'error'"
              :title="checkResult.passed ? '全部通过' : '存在违规'"
              :sub-title="checkResult.summary || ''"
            >
              <template v-if="!checkResult.passed && checkResult.violations" #extra>
                <div v-for="(v, k) in checkResult.violations" :key="k" class="violation-item">
                  <el-tag :type="v.severity === 'high' ? 'danger' : 'warning'" size="small">
                    {{ v.severity === 'high' ? '高' : '中' }}
                  </el-tag>
                  <div class="violation-info">
                    <div class="violation-rule">{{ v.rule_name }}</div>
                    <div class="violation-reason">{{ v.reason }}</div>
                  </div>
                </div>
              </template>
            </el-result>
          </div>
          <el-empty v-else description="点击运行检查，验证持仓合规性" :image-size="80" />
        </el-card>

        <el-card shadow="never" class="side-card" style="margin-top: 16px">
          <template #header><span>每日决策工作流</span></template>
          <el-collapse>
            <el-collapse-item title="📰 看每日投资简报" name="1">
              <p class="workflow-step">记下各赛道今日：涨跌幅 / 主力资金 / 催化事件</p>
            </el-collapse-item>
            <el-collapse-item title="🌍 康波层快速检查（30秒）" name="2">
              <p class="workflow-step">AI 产业有重大负面吗？有→今天重点评估。没有→继续。</p>
            </el-collapse-item>
            <el-collapse-item title="🔍 主线层逐只持仓过一遍" name="3">
              <ul class="workflow-list">
                <li>🟢 主线内 + 无异常 → 持有不动</li>
                <li>🟢 主线内 + 急涨触发 → 按规则减仓</li>
                <li>🟡 主线内 + 资金恶化 → 标记观察</li>
                <li>🔴 不在主线 → 制定切换计划</li>
                <li>🛑 触发止损线 → 无条件清仓</li>
              </ul>
            </el-collapse-item>
            <el-collapse-item title="➕ 买入/加仓决策" name="4">
              <ul class="workflow-list">
                <li>现金 &gt; 30%？→ 否 → 不加仓</li>
                <li>有主线品种回调 5-8%？→ 补仓 2000</li>
                <li>有新主线形成？→ 试探建仓 ≤10%</li>
              </ul>
            </el-collapse-item>
            <el-collapse-item title="📝 执行 & 记录" name="5">
              <p class="workflow-step">有操作→记入操作日志。无操作→记"今日检查无触发"。收盘后→更新止损线。</p>
            </el-collapse-item>
          </el-collapse>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, computed, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { Setting, Finished, QuestionFilled } from '@element-plus/icons-vue'
import { rulesApi, type RuleParams } from '@/api/rules'
import { marketAnalysisApi, type StrategyData, type TacticsData } from '@/api/marketAnalysis'
import { bayesianApi, type StructureLayerData } from '@/api/bayesian'

const activeTab = ref('strategy')
const checkLoading = ref(false)
const checkResult = ref<any>(null)
const analyzeLoading = ref(false)
const structureLoading = ref(false)
const structureData = ref<StructureLayerData | null>(null)
const structureSector = ref('半导体')
const decisionRef = [
  { range: '≥ 80%', action: '🟢 重仓', meaning: '瓶颈强验证，建议重点配置', hold: '90天', next: '持90天复查，后验<65%减仓' },
  { range: '65-80%', action: '🟢 建仓', meaning: '瓶颈较好支撑，建议建仓', hold: '60天', next: '持60天复查，关注竞争格局变化' },
  { range: '55-65%', action: '🟡 小仓', meaning: '瓶颈初步支撑，小仓试探', hold: '30天', next: '每30天小额加仓，积极收集证据' },
  { range: '45-55%', action: '🟡 观察', meaning: '证据不足，暂不入仓，专注收集证据', hold: '14天', next: '14天内收集≥3条新证据' },
  { range: '35-45%', action: '🟠 减仓1/3', meaning: '瓶颈偏弱，建议减仓', hold: '30天', next: '减仓后30天关注反转证据' },
  { range: '20-35%', action: '🔴 减半仓', meaning: '瓶颈明显弱化，减半仓', hold: '7天', next: '立即收集≥5条证据，7天决定' },
  { range: '< 20%', action: '🔴 清仓', meaning: '瓶颈基本证伪，清仓止损', hold: '-', next: '移入观察列表，关注新证据' },
]
const sectors = [
  '半导体', '半导体材料设备', '存储芯片', '国产算力', '算力租赁', 'CPO', '通信', 'PCB',
  '人工智能', 'AI', 'AI应用', '云计算', '金融科技', '脑机接口', '传媒游戏', '消费电子',
  '大科技', '机器人', '商业航天', '新能源', '光伏', '储能', '固态电池', '锂矿',
  '汽车整车', '先进制造', '电网设备', '可控核聚变', '消费', '食品饮料', '白酒',
  '家用电器', '农林牧渔', '沪港深消费', '医药', '创新药', '港创新药', '医疗',
  '海外医药', '银行', '证券保险', '红利', '红利低波', '港股红利', '现金流',
  '黄金', '黄金股', '有色金属', '稀土永磁', '煤炭', '钢铁', '油气资源', '化工',
  '电力', '基建', '交通运输', '军工', '房地产', '养老产业',
  '沪深300', '中证500', '上证50', '创业板', '科创板', '双创50', '北证',
  '微盘股', '小微盘量化', '蓝筹', '量化', '恒生', '恒生科技', '标普', '亚太',
  '债基', '可转债', '货币基金', '混债',
]
const deepseekEnabled = ref(false)
const strategyData = ref<StrategyData | null>(null)
const tacticsData = ref<TacticsData | null>(null)

const params = reactive<RuleParams>({
  single_fund_max_pct: 30,
  total_equity_max_pct: 70,
  cash_min_pct: 30,
  max_active_funds: 5,
  stop_loss_a: 20,
  stop_loss_b: 15,
  stop_loss_c: 10,
  first_buy_min: 3000,
  first_buy_max: 6000,
  first_buy_pct: 10,
  replenish_amount: 2000,
  replenish_drop_pct: 3,
  surge_1d_pct: 5,
  surge_3d_pct: 12,
  surge_2w_pct: 25,
  kondratiev_phase: '繁荣期',
  switch_cooling_weeks: 2,
  switch_max_pct: 20,
})

async function loadParams() {
  try {
    const res = await rulesApi.params()
    if (res.success && res.data) Object.assign(params, res.data)
  } catch { /* 使用默认值 */ }
}

async function saveParam(key: string, value: any) {
  try {
    await rulesApi.saveParams({ [key]: value })
    ;(params as any)[key] = value
  } catch { ElMessage.error('保存失败') }
}

async function runCheck() {
  checkLoading.value = true
  try {
    const res = await rulesApi.check()
    if (res.success) checkResult.value = res.data
  } finally { checkLoading.value = false }
}

// ======= 静态数据定义 =======

const kondratievWaves = [
  { wave: '第一波', period: '1780-1840', tech: '蒸汽机', industry: '纺织、铁' },
  { wave: '第二波', period: '1840-1890', tech: '铁路', industry: '钢铁、煤' },
  { wave: '第三波', period: '1890-1940', tech: '电力', industry: '化工、汽车' },
  { wave: '第四波', period: '1940-1990', tech: '石油/电子', industry: '石油化工、家电' },
  { wave: '第五波', period: '1990-?', tech: '信息技术/AI', industry: '半导体 → AI算力 → 光通信 → 机器人' },
]

const industryChain = [
  { name: '半导体', role: '基础设施', funds: ['017470', '015968', '024418'] },
  { name: 'AI 算力', role: '发动机', funds: ['001513', '026211'] },
  { name: '光通信', role: '血管', funds: ['020900', '025209'] },
  { name: '机器人', role: '终极应用', funds: [] },
]

const phaseStrategy = [
  { icon: '🟢', phase: '繁荣期（AI 加速）', position: '高仓位（≤70%）', strategy: '集中主线，回调加仓', defense: '黄金少量（≤10%）' },
  { icon: '🟡', phase: '平台期（技术瓶颈）', position: '中仓位（≤50%）', strategy: '分散，密切关注新主线', defense: '黄金 + 宽基海外' },
  { icon: '🔴', phase: '衰退期（产能过剩）', position: '低仓位（≤30%）', strategy: '清仓非主线，现金为主', defense: '黄金 + 债券' },
]

const fourSignals = [
  { signal: '供需缺口', green: '缺口扩大，短期无解', red: '缺口缓解或逆转' },
  { signal: '产能投产', green: '距大规模释放 > 6 个月', red: '距大规模释放 < 3 个月' },
  { signal: '资金方向', green: '主力净流入，ETF 规模增长', red: '主力持续流出，换手率异常' },
  { signal: '板块地位', green: '市场共识最强方向', red: '被其他板块替代，成交萎缩' },
]

const mainThemes = [
  { sector: '光通信/AI 算力', prob: '🟢 最高', probColor: 'success', summary: '供需缺口最大 + 产能远 + 需求加速' },
  { sector: '半导体', prob: '🟡 中短期', probColor: 'warning', summary: '涨价刚开始，但 2027 中国扩产是风险' },
  { sector: '机器人', prob: '🟡 中期', probColor: 'warning', summary: '上游爆单但整机未量产，等 Optimus 催化剂' },
]

const holdDiscipline = [
  { situation: '涨了 20%', question: '供需矛盾缓解了吗？没有就拿住' },
  { situation: '回调 10-15%', question: '产能投产时间提前了吗？没有就拿住' },
  { situation: '别的赛道暴涨', question: '你的赛道逻辑还在不在？在就拿住' },
  { situation: '横盘 2 个月', question: '下游需求减速了吗？没有就拿住' },
]

const accountRules = [
  { rule: '单只基金上限', param: 'single_fund_max_pct', unit: '%' },
  { rule: '总权益仓位上限', param: 'total_equity_max_pct', unit: '%' },
  { rule: '现金保留', param: 'cash_min_pct', unit: '%' },
  { rule: '同时持有主动型基金', param: 'max_active_funds', unit: '只' },
  { rule: '总市值整数关口防守', editable: false, display: '每回撤一个关口 → 强制减仓 10%', unit: '' },
]

const positionClasses = [
  { class: 'A 类（高波动）', typical: '半导体/芯片/光通信/AI 算力', volatility: '单周可跌 10-15%', param: 'stop_loss_a' },
  { class: 'B 类（中波动）', typical: '纳斯达克/全球科技/科创板', volatility: '单周可跌 5-10%', param: 'stop_loss_b' },
  { class: 'C 类（低波动）', typical: '黄金 ETF/价值动量/均衡配置', volatility: '单周通常 <5%', param: 'stop_loss_c' },
]

const buyRules = [
  { rule: '首次建仓', display: '单只 3000-6000 元，不超过总额 10%', param: null, unit: '' },
  { rule: '首次建仓下限', param: 'first_buy_min', unit: '元', min: 1000, max: 50000 },
  { rule: '首次建仓上限', param: 'first_buy_max', unit: '元', min: 1000, max: 50000 },
  { rule: '首次建仓占比上限', param: 'first_buy_pct', unit: '%', min: 1, max: 50 },
  { rule: '补仓条件', display: '跌 ≥ 3% → 补 2000 元，仅补 1 次', param: null, unit: '' },
  { rule: '补仓跌幅阈值', param: 'replenish_drop_pct', unit: '%', min: 1, max: 20 },
  { rule: '补仓金额', param: 'replenish_amount', unit: '元', min: 500, max: 20000 },
  { rule: '连续补仓后继续跌', display: '暂停，等连续 3 日不创新低', param: null, unit: '' },
  { rule: '盘中操作', display: '禁止——所有买卖提前写在计划里', param: null, unit: '' },
]

const mainlineStatus = [
  { icon: '🟢', status: '在主线', criteria: '4 信号 ≥ 3 个绿灯', action: '持有不动（回调是加仓机会）' },
  { icon: '🟡', status: '信号分化', criteria: '1-2 个亮红灯', action: '每周跟踪；连续 3 日跑输同赛道 → 切换' },
  { icon: '🔴', status: '不在主线', criteria: '≥ 3 个红灯，或从未进入', action: '止盈切换，分步换到主线方向' },
  { icon: '⚪', status: '防御型', criteria: '黄金/均衡/宽基海外', action: '不适用主线判断，按再平衡规则' },
]

const surgeRules = computed(() => [
  { condition: `单日涨幅 ≥ ${params.surge_1d_pct}%`, action: '卖出 1/3', logic: '极值回归概率高' },
  { condition: `连续 3 日累计涨 ≥ ${params.surge_3d_pct}%`, action: '卖出 1/3', logic: '短期情绪过热' },
  { condition: `两周内涨 ≥ ${params.surge_2w_pct}%`, action: '卖出一半', logic: '板块高潮信号' },
])

const stopLossRules = computed(() => [
  { class: `A 类：从阶段最高点回落 ≥ ${params.stop_loss_a}%`, action: '无条件清仓' },
  { class: `B 类：从阶段最高点回落 ≥ ${params.stop_loss_b}%`, action: '无条件清仓' },
  { class: `C 类：从阶段最高点回落 ≥ ${params.stop_loss_c}%`, action: '无条件清仓' },
  { class: '建仓逻辑被打破', action: '次周内减仓一半' },
])

const operationFreq = [
  { freq: '每日', do: '① 看每日投资简报 ② 检查规则触发 ③ 检查资金异动', dont: '不因涨跌情绪操作' },
  { freq: '触发即执行', do: '急涨减仓 / 止损清仓 / 主线信号变化 → 不等不拖', dont: '不"再看看"、不"等反弹"' },
  { freq: '每周', do: '更新净值 + 更新止损线 + 写操作日志', dont: '不做重大调仓' },
  { freq: '每月', do: '完整复盘：主线检查 + 再平衡 + 调整规则', dont: '不改止损阈值（除非波动率论证充分）' },
  { freq: '每季', do: '核心卫星再平衡，宽基指数占比检查', dont: '—' },
]

const psychologyDefenses = [
  { thought: '再等一根K线', bias: '处置效应', action: '触发即卖' },
  { thought: '我查查基本面', bias: '确认偏误', action: '不看，先卖' },
  { thought: '问问群里', bias: '社会认同', action: '不问，独立决策' },
  { thought: '再跌2个点就卖', bias: '动态修改规则', action: '规则只在冷静时改' },
  { thought: '反弹就卖', bias: '回本心态', action: '不等，触发即执行' },
]

async function loadCachedAnalysis() {
  try {
    const statusRes = await marketAnalysisApi.status()
    if (statusRes.success) deepseekEnabled.value = statusRes.data?.deepseek_available ?? false

    if (!deepseekEnabled.value) return

    const [sRes, tRes] = await Promise.all([
      marketAnalysisApi.getStrategy(),
      marketAnalysisApi.getTactics(),
    ])
    if (sRes.success && sRes.data?.enabled) strategyData.value = sRes.data
    if (tRes.success && tRes.data?.enabled) tacticsData.value = tRes.data
  } catch { /* 使用静态默认数据 */ }
}

async function triggerAnalysis() {
  analyzeLoading.value = true
  try {
    const res = await marketAnalysisApi.analyze()
    if (res.success && res.data?.enabled) {
      if (res.data.strategy?.enabled) strategyData.value = res.data.strategy
      if (res.data.tactics?.enabled) tacticsData.value = res.data.tactics
      ElMessage.success('AI 深度分析完成')
    } else {
      ElMessage.error(res.data?.error || '分析失败，请检查 DeepSeek 配置')
    }
  } catch {
    ElMessage.error('分析请求失败')
  } finally {
    analyzeLoading.value = false
  }
}

async function loadStructureLayer() {
  structureLoading.value = true
  try {
    const res = await bayesianApi.getStructureLayer(structureSector.value)
    if (res.success) {
      structureData.value = res.data
      ElMessage.success(`结构层分析完成: ${res.data.bottlenecks.length}个瓶颈`)
    } else {
      ElMessage.error('结构层分析失败')
    }
  } catch {
    ElMessage.error('分析请求失败，请检查 DeepSeek 配置')
  } finally {
    structureLoading.value = false
  }
}

onMounted(() => { loadParams(); loadCachedAnalysis() })
</script>

<style lang="scss" scoped>
.trading-rules-page {
  padding: 20px;

  .page-header {
    margin-bottom: 20px;
    .page-title {
      font-size: 24px; font-weight: 700;
      display: flex; align-items: center; gap: 8px;
      margin: 0 0 8px 0;
    }
    .page-subtitle {
      color: var(--el-text-color-secondary);
      margin: 0; font-size: 14px;
    }
  }

  .rules-card {
    :deep(.el-tabs__content) { padding: 16px 20px; min-height: 600px; }
  }

  .section-title {
    margin: 20px 0 10px; font-size: 15px;
    padding-bottom: 8px;
    border-bottom: 2px solid var(--el-color-primary-light-7);
  }

  .section-desc {
    color: var(--el-text-color-secondary);
    font-size: 13px; margin: 0 0 10px;
  }

  .strategy-phase {
    background: linear-gradient(135deg, #e8f5e9, #c8e6c9);
    border-radius: 8px; padding: 20px; text-align: center;
    .phase-indicator {
      display: flex; align-items: center; justify-content: center; gap: 10px;
      .phase-dot {
        width: 14px; height: 14px; border-radius: 50%;
        background: #67c23a; box-shadow: 0 0 8px rgba(103,194,58,0.5);
        &.active { animation: pulse 2s infinite; }
      }
      .phase-text { font-size: 18px; font-weight: 700; color: #2e7d32; }
    }
  }

  @keyframes pulse {
    0%, 100% { opacity: 1; }
    50% { opacity: 0.5; }
  }

  .industry-chain {
    display: flex; align-items: flex-start; flex-wrap: wrap; gap: 0;
    .chain-node-wrap { display: flex; align-items: flex-start; }
    .chain-node {
      background: var(--el-fill-color-light);
      border-radius: 8px; padding: 12px; text-align: center; min-width: 120px;
      .node-name { font-weight: 700; font-size: 15px; }
      .node-role { font-size: 12px; color: var(--el-text-color-secondary); margin: 4px 0; }
      .node-signal-dot { font-size: 14px; margin: 2px 0; }
      .node-desc { font-size: 11px; color: var(--el-text-color-regular); margin: 4px 0; max-width: 160px; line-height: 1.4; }
      .node-funds { display: flex; flex-wrap: wrap; gap: 2px; justify-content: center; margin-top: 4px; }
    }
    .chain-arrow { font-size: 24px; color: var(--el-color-primary); margin: 20px 8px 0; font-weight: 700; }
  }

  .psychology-cards {
    display: flex; flex-direction: column; gap: 8px; margin-top: 8px;
    .psych-card {
      display: flex; gap: 12px; background: var(--el-fill-color-lighter);
      border-radius: 6px; padding: 10px 14px;
      border-left: 3px solid var(--el-color-danger);
      .psych-number { font-size: 20px; font-weight: 800; color: var(--el-color-danger-light-3); min-width: 28px; }
      .psych-content {
        .psych-thought { font-weight: 600; font-size: 14px; }
        .psych-bias { color: var(--el-text-color-secondary); font-size: 12px; }
        .psych-action { color: var(--el-color-danger); font-size: 13px; }
      }
    }
  }

  .side-card {
    .card-header { display: flex; justify-content: space-between; align-items: center; font-weight: 600; }
    .violation-item {
      display: flex; align-items: flex-start; gap: 8px; margin-bottom: 10px; text-align: left;
      .violation-info {
        flex: 1;
        .violation-rule { font-weight: 600; font-size: 14px; }
        .violation-reason { color: var(--el-text-color-secondary); font-size: 12px; margin-top: 2px; }
      }
    }
    .workflow-step { font-size: 13px; margin: 4px 0; }
    .workflow-list { margin: 4px 0; padding-left: 16px; font-size: 13px; li { margin-bottom: 4px; } }
  }

  .dimension-card {
    background: var(--el-fill-color-lighter);
    border-radius: 8px; padding: 12px; min-height: 130px;
    border-left: 3px solid var(--el-color-primary);
    .dim-label { font-weight: 700; font-size: 13px; margin-bottom: 6px; }
    .dim-body { font-size: 12px; color: var(--el-text-color-regular); line-height: 1.5; margin-bottom: 8px; }
    .dim-tags { display: flex; flex-wrap: wrap; gap: 4px; }
  }

  .echelon-cards {
    :deep(.el-alert__title) { font-size: 13px; }
  }
}
</style>
