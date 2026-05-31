<template>
  <div class="bayesian-analysis">
    <div class="page-header">
      <h1 class="page-title">🎯 贝叶斯投资分析</h1>
      <p class="page-description">
        基于 Serenity 方法论：先验构建 → 认知差下注 → 证据更新 → 动态轮动
      </p>
    </div>

    <el-row :gutter="20" class="panels-container">
      <!-- 面板1: 瓶颈管理 -->
      <el-col :span="6">
        <el-card shadow="hover" class="panel-card">
          <template #header>
            <div class="panel-header">
              <span>🔍 瓶颈探索</span>
              <el-button type="primary" size="small" @click="showBottleneckDialog = true">
                新增瓶颈
              </el-button>
            </div>
          </template>
          <div v-if="bottlenecks.length === 0" class="empty-state">
            <p>暂无瓶颈数据</p>
            <p class="hint">点击「新增瓶颈」开始分析</p>
          </div>
          <div v-else class="bottleneck-list">
            <div
              v-for="bn in bottlenecks"
              :key="bn.bottleneck_id"
              class="bottleneck-item"
              :class="{ active: selectedBottleneck?.bottleneck_id === bn.bottleneck_id }"
              @click="selectBottleneck(bn)"
            >
              <div class="bn-name">{{ bn.name }}</div>
              <div class="bn-meta">
                <el-tag :type="typeTagColor(bn.bottleneck_type)" size="small">
                  {{ bn.bottleneck_type }}
                </el-tag>
                <span class="bn-prior">P(H)={{ (bn.prior_probability * 100).toFixed(0) }}%</span>
              </div>
            </div>
          </div>
        </el-card>
      </el-col>

      <!-- 面板2: 论文与证据 -->
      <el-col :span="12">
        <el-card shadow="hover" class="panel-card">
          <template #header>
            <div class="panel-header">
              <span>📊 投资论文 &amp; 贝叶斯更新</span>
              <el-button
                v-if="selectedBottleneck"
                type="success"
                size="small"
                @click="createThesisFromBottleneck"
              >
                基于此瓶颈创建论文
              </el-button>
            </div>
          </template>
          <div v-if="theses.length === 0" class="empty-state">
            <p>暂无投资论文</p>
            <p class="hint">选择一个瓶颈，然后创建投资论文</p>
          </div>
          <div v-else class="thesis-list">
            <div
              v-for="t in theses"
              :key="t.thesis_id"
              class="thesis-item"
              :class="{ active: selectedThesis?.thesis_id === t.thesis_id }"
              @click="selectThesis(t)"
            >
              <div class="thesis-header">
                <strong>{{ t.stock_symbol }} {{ t.stock_name }}</strong>
                <el-tag :type="t.status === 'active' ? 'success' : 'info'" size="small">
                  {{ t.status }}
                </el-tag>
              </div>
              <div class="thesis-prob">
                <span class="prob-label">先验</span>
                <el-progress
                  :percentage="+(t.prior_probability * 100).toFixed(1)"
                  :stroke-width="6" :show-text="false" color="#909399"
                />
                <span class="prob-value">{{ (t.prior_probability * 100).toFixed(1) }}%</span>
              </div>
              <div class="thesis-prob">
                <span class="prob-label">后验</span>
                <el-progress
                  :percentage="+(t.current_posterior * 100).toFixed(1)"
                  :stroke-width="8" :show-text="false"
                  :color="posteriorColor(t.current_posterior)"
                />
                <span class="prob-value">{{ (t.current_posterior * 100).toFixed(1) }}%</span>
              </div>
              <div class="thesis-meta">
                <span>{{ t.evidence_history?.length || 0 }} 条证据</span>
              </div>
            </div>
          </div>

          <!-- 证据提交表单 -->
          <div v-if="selectedThesis && selectedThesis.status === 'active'" class="evidence-section">
            <el-divider />
            <h4>📝 提交新证据（贝叶斯更新）</h4>
            <el-form :model="evidenceForm" label-width="80px" size="small">
              <el-row :gutter="12">
                <el-col :span="8">
                  <el-form-item label="类型">
                    <el-select v-model="evidenceForm.evidence_type" placeholder="选择">
                      <el-option label="专利" value="patent" />
                      <el-option label="长协订单" value="long_term_contract" />
                      <el-option label="良率突破" value="yield_rate" />
                      <el-option label="管理层" value="management_quality" />
                      <el-option label="产能扩产" value="capacity_expansion" />
                      <el-option label="客户赢单" value="customer_win" />
                      <el-option label="竞争壁垒" value="competitive_moat" />
                      <el-option label="行业新闻" value="industry_news" />
                      <el-option label="财报" value="financial_report" />
                    </el-select>
                  </el-form-item>
                </el-col>
                <el-col :span="6">
                  <el-form-item label="方向">
                    <el-radio-group v-model="evidenceForm.direction">
                      <el-radio value="bullish">🟢 看涨</el-radio>
                      <el-radio value="bearish">🔴 看跌</el-radio>
                    </el-radio-group>
                  </el-form-item>
                </el-col>
                <el-col :span="5">
                  <el-form-item label="强度">
                    <el-slider v-model="evidenceForm.strength" :min="0" :max="1" :step="0.05" />
                  </el-form-item>
                </el-col>
                <el-col :span="5">
                  <el-form-item label="可靠性">
                    <el-slider v-model="evidenceForm.source_reliability" :min="0" :max="1" :step="0.05" />
                  </el-form-item>
                </el-col>
              </el-row>
              <el-form-item label="描述">
                <el-input
                  v-model="evidenceForm.description"
                  type="textarea" :rows="2"
                  placeholder="描述你发现的证据..."
                />
              </el-form-item>
              <el-button type="primary" :loading="submittingEvidence" @click="submitEvidence">
                🔬 提交并更新信念 P(H|E)
              </el-button>
            </el-form>
          </div>
        </el-card>
      </el-col>

      <!-- 面板3: 组合配置 -->
      <el-col :span="6">
        <el-card shadow="hover" class="panel-card">
          <template #header>
            <div class="panel-header">
              <span>📈 组合配置</span>
              <el-button size="small" @click="loadPortfolio">刷新</el-button>
            </div>
          </template>
          <div v-if="!portfolio || portfolio.allocations.length === 0" class="empty-state">
            <p>暂无活跃论文</p>
          </div>
          <div v-else class="allocation-list">
            <div v-for="a in portfolio.allocations" :key="a.thesis_id" class="allocation-item">
              <div class="alloc-header">
                <span class="alloc-rank">#{{ a.ranking }}</span>
                <strong>{{ a.stock_symbol }}</strong>
                <el-tag :type="a.rebalance_needed ? 'warning' : 'success'" size="small">
                  {{ a.rebalance_needed ? '需调仓' : '持有' }}
                </el-tag>
              </div>
              <el-progress
                :percentage="+(a.posterior_probability * 100).toFixed(1)"
                :stroke-width="10"
                :color="posteriorColor(a.posterior_probability)"
              >
                <span>{{ (a.posterior_probability * 100).toFixed(1) }}%</span>
              </el-progress>
              <div class="alloc-detail">
                <span>凯利: {{ (a.kelly_fraction * 100).toFixed(1) }}%</span>
                <span>建议: {{ a.suggested_allocation_pct.toFixed(1) }}%</span>
              </div>
            </div>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <!-- 新增瓶颈对话框 -->
    <el-dialog v-model="showBottleneckDialog" title="新增瓶颈分析" width="500px">
      <el-form :model="bottleneckForm" label-width="80px">
        <el-form-item label="名称" required>
          <el-input v-model="bottleneckForm.name" placeholder="如：HBM内存瓶颈" />
        </el-form-item>
        <el-form-item label="类型" required>
          <el-select v-model="bottleneckForm.bottleneck_type" style="width: 100%">
            <el-option label="供应链" value="supply_chain" />
            <el-option label="技术" value="technology" />
            <el-option label="监管" value="regulatory" />
            <el-option label="产能" value="capacity" />
            <el-option label="地缘" value="geopolitical" />
            <el-option label="专利" value="patent" />
          </el-select>
        </el-form-item>
        <el-form-item label="描述">
          <el-input v-model="bottleneckForm.description" type="textarea" :rows="3" />
        </el-form-item>
        <el-form-item label="相关股票">
          <el-input v-model="bottleneckForm.stock_symbols_text" placeholder="逗号分隔" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showBottleneckDialog = false">取消</el-button>
        <el-button type="primary" :loading="creatingBottleneck" @click="createBottleneck">
          创建并计算先验 P(H)
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { bayesianApi } from '@/api/bayesian'
import type {
  Bottleneck,
  InvestmentThesis,
  BayesianPortfolioSnapshot,
  EvidenceType,
  EvidenceDirection,
} from '@/types/bayesian'

const bottlenecks = ref<Bottleneck[]>([])
const theses = ref<InvestmentThesis[]>([])
const portfolio = ref<BayesianPortfolioSnapshot | null>(null)
const selectedBottleneck = ref<Bottleneck | null>(null)
const selectedThesis = ref<InvestmentThesis | null>(null)

const showBottleneckDialog = ref(false)
const creatingBottleneck = ref(false)
const submittingEvidence = ref(false)

const bottleneckForm = reactive({
  name: '',
  bottleneck_type: 'supply_chain' as string,
  description: '',
  stock_symbols_text: '',
})

const evidenceForm = reactive({
  evidence_type: 'patent' as EvidenceType,
  direction: 'bullish' as EvidenceDirection,
  strength: 0.7,
  source_reliability: 0.8,
  description: '',
})

function typeTagColor(type: string): 'success' | 'warning' | 'danger' | 'info' | '' {
  const map: Record<string, 'success' | 'warning' | 'danger' | 'info' | ''> = {
    supply_chain: 'warning', technology: '', regulatory: 'danger',
    capacity: 'info', geopolitical: 'danger', patent: 'success',
  }
  return map[type] || 'info'
}

function posteriorColor(p: number): string {
  if (p >= 0.7) return '#10b981'
  if (p >= 0.4) return '#f59e0b'
  return '#ef4444'
}

async function loadBottlenecks() {
  try {
    const res = await bayesianApi.listBottlenecks({ page_size: 50 })
    if (res.success) bottlenecks.value = res.data
  } catch { /* 后端未启动时静默 */ }
}

async function loadTheses() {
  try {
    const res = await bayesianApi.listTheses({ page_size: 50 })
    if (res.success) theses.value = res.data
  } catch { /* 静默 */ }
}

async function loadPortfolio() {
  try {
    const res = await bayesianApi.getPortfolioAllocation()
    if (res.success) portfolio.value = res.data
  } catch { /* 静默 */ }
}

function selectBottleneck(bn: Bottleneck) {
  selectedBottleneck.value = bn
}

async function selectThesis(t: InvestmentThesis) {
  selectedThesis.value = t
  try {
    const res = await bayesianApi.getThesis(t.thesis_id)
    if (res.success) selectedThesis.value = res.data
  } catch { /* 使用列表数据 */ }
}

async function createBottleneck() {
  creatingBottleneck.value = true
  try {
    const res = await bayesianApi.createBottleneck({
      name: bottleneckForm.name,
      bottleneck_type: bottleneckForm.bottleneck_type as never,
      description: bottleneckForm.description,
      stock_symbols: bottleneckForm.stock_symbols_text.split(',').map((s: string) => s.trim()).filter(Boolean),
    })
    if (res.success) {
      ElMessage.success(`瓶颈「${res.data.name}」已创建，P(H)=${(res.data.prior_probability * 100).toFixed(1)}%`)
      showBottleneckDialog.value = false
      await loadBottlenecks()
      selectedBottleneck.value = res.data
    }
  } catch (e: unknown) {
    const err = e as { response?: { data?: { detail?: string } } }
    ElMessage.error(err?.response?.data?.detail || '创建失败')
  } finally {
    creatingBottleneck.value = false
  }
}

async function createThesisFromBottleneck() {
  if (!selectedBottleneck.value) return
  try {
    const bn = selectedBottleneck.value
    const res = await bayesianApi.createThesis({
      stock_symbol: bn.stock_symbols[0] || '000001',
      stock_name: bn.name,
      bottleneck_id: bn.bottleneck_id,
    })
    if (res.success) {
      ElMessage.success(`投资论文已创建: P(H)=${(res.data.prior_probability * 100).toFixed(1)}%`)
      await loadTheses()
      selectedThesis.value = res.data
    }
  } catch (e: unknown) {
    const err = e as { response?: { data?: { detail?: string } } }
    ElMessage.error(err?.response?.data?.detail || '创建失败')
  }
}

async function submitEvidence() {
  if (!selectedThesis.value || !evidenceForm.description) return
  submittingEvidence.value = true
  try {
    const res = await bayesianApi.submitEvidence(selectedThesis.value.thesis_id, {
      evidence_type: evidenceForm.evidence_type,
      direction: evidenceForm.direction,
      strength: evidenceForm.strength,
      source_reliability: evidenceForm.source_reliability,
      description: evidenceForm.description,
    })
    if (res.success) {
      const recMap: Record<string, string> = {
        increase_position: '🟢 建议加仓',
        hold: '🟡 继续持有',
        reduce_position: '🟠 建议减仓',
        stop_loss: '🔴 触发止损',
      }
      ElMessage.success(
        `信念已更新！后验 ${(res.data.new_posterior * 100).toFixed(1)}% | ${recMap[res.data.recommendation] || res.data.recommendation}`,
      )
      evidenceForm.description = ''
      await loadTheses()
      if (selectedThesis.value) {
        await selectThesis(selectedThesis.value)
      }
      await loadPortfolio()
    }
  } catch (e: unknown) {
    const err = e as { response?: { data?: { detail?: string } } }
    ElMessage.error(err?.response?.data?.detail || '提交失败')
  } finally {
    submittingEvidence.value = false
  }
}

onMounted(() => {
  loadBottlenecks()
  loadTheses()
  loadPortfolio()
})
</script>

<style scoped>
.bayesian-analysis {
  padding: 20px;
  max-width: 1600px;
  margin: 0 auto;
}

.page-header {
  margin-bottom: 24px;
}

.page-title {
  font-size: 28px;
  font-weight: 700;
  margin: 0 0 8px;
  color: #1f2937;
}

.page-description {
  color: #6b7280;
  font-size: 14px;
  margin: 0;
}

.panels-container {
  min-height: calc(100vh - 200px);
}

.panel-card {
  height: 100%;
  border-radius: 12px;
}

.panel-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-weight: 600;
}

.empty-state {
  text-align: center;
  color: #9ca3af;
  padding: 40px 20px;
}

.empty-state .hint {
  font-size: 12px;
  margin-top: 8px;
}

.bottleneck-item,
.thesis-item {
  padding: 12px;
  border-radius: 8px;
  cursor: pointer;
  margin-bottom: 8px;
  border: 1px solid #e5e7eb;
  transition: all 0.2s;
}

.bottleneck-item:hover,
.bottleneck-item.active {
  border-color: #3b82f6;
  background: #eff6ff;
}

.bottleneck-item.active {
  background: #dbeafe;
}

.thesis-item:hover,
.thesis-item.active {
  border-color: #10b981;
  background: #f0fdf4;
}

.thesis-item.active {
  background: #dcfce7;
}

.bn-name,
.thesis-header strong {
  font-weight: 600;
}

.bn-meta {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.bn-prior {
  font-size: 13px;
  color: #6b7280;
}

.thesis-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 10px;
}

.thesis-prob {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 4px;
}

.prob-label {
  font-size: 12px;
  color: #6b7280;
  width: 28px;
}

.prob-value {
  font-size: 13px;
  font-weight: 600;
  width: 50px;
}

.thesis-meta {
  font-size: 12px;
  color: #9ca3af;
  margin-top: 8px;
}

.evidence-section {
  margin-top: 16px;
}

.allocation-item {
  padding: 14px;
  border-radius: 8px;
  margin-bottom: 12px;
  border: 1px solid #e5e7eb;
}

.alloc-header {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 8px;
}

.alloc-rank {
  font-weight: 700;
  color: #3b82f6;
}

.alloc-detail {
  display: flex;
  justify-content: space-between;
  font-size: 12px;
  color: #6b7280;
  margin-top: 6px;
}
</style>
