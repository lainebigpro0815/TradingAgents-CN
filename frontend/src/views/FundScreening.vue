<template>
  <div class="fund-screening">
    <div class="page-header">
      <h1 class="page-title">
        <el-icon><Search /></el-icon>
        基金筛选
      </h1>
      <p class="page-description">
        通过多维度筛选条件，快速找到符合投资策略的优质基金
      </p>
    </div>

    <el-card class="filter-panel" shadow="never">
      <template #header>
        <div class="card-header">
          <span>筛选条件</span>
          <div class="header-actions">
            <el-button type="primary" text @click="resetFilters">
              <el-icon><Refresh /></el-icon>
              重置
            </el-button>
          </div>
        </div>
      </template>

      <el-form :model="filters" label-width="100px" class="filter-form">
        <el-row :gutter="24">
          <el-col :span="8">
            <el-form-item label="基金类型">
              <el-select
                v-model="filters.fund_types"
                placeholder="全部类型"
                multiple
                collapse-tags
                collapse-tags-tooltip
              >
                <el-option label="股票型" value="股票型" />
                <el-option label="混合型" value="混合型" />
                <el-option label="债券型" value="债券型" />
                <el-option label="货币型" value="货币型" />
                <el-option label="指数型" value="指数型" />
                <el-option label="QDII" value="QDII" />
                <el-option label="ETF" value="ETF" />
                <el-option label="LOF" value="LOF" />
                <el-option label="FOF" value="FOF" />
              </el-select>
            </el-form-item>
          </el-col>

          <el-col :span="8">
            <el-form-item label="投资赛道">
              <el-select
                v-model="filters.sectors"
                placeholder="全部赛道"
                multiple
                collapse-tags
                collapse-tags-tooltip
              >
                <el-option
                  v-for="s in sectorOptions"
                  :key="s"
                  :label="s"
                  :value="s"
                />
              </el-select>
            </el-form-item>
          </el-col>

          <el-col :span="8">
            <el-form-item label="最低规模(亿)">
              <el-input-number
                v-model="filters.min_scale"
                :min="0"
                :step="1"
                placeholder="不限制"
                controls-position="right"
                style="width: 100%"
              />
            </el-form-item>
          </el-col>

          <el-col :span="8">
            <el-form-item label="最低成立年数">
              <el-input-number
                v-model="filters.min_years"
                :min="0"
                :step="1"
                placeholder="不限制"
                controls-position="right"
                style="width: 100%"
              />
            </el-form-item>
          </el-col>
        </el-row>

        <el-row :gutter="24">
          <el-col :span="8">
            <el-form-item label="最大回撤(%)">
              <el-input-number
                v-model="filters.max_drawdown"
                :min="0"
                :max="100"
                :precision="1"
                placeholder="不限制"
                controls-position="right"
                style="width: 100%"
              />
            </el-form-item>
          </el-col>

          <el-col :span="8">
            <el-form-item label="最低夏普比率">
              <el-input-number
                v-model="filters.min_sharpe"
                :min="0"
                :precision="2"
                :step="0.1"
                placeholder="不限制"
                controls-position="right"
                style="width: 100%"
              />
            </el-form-item>
          </el-col>

          <el-col :span="8">
            <el-form-item label="排序方式">
              <el-select v-model="filters.sort_by" placeholder="默认排序" style="width: 100%">
                <el-option label="近1年收益" value="return_1y" />
                <el-option label="近3年收益" value="return_3y" />
                <el-option label="基金规模" value="scale" />
                <el-option label="夏普比率" value="sharpe" />
                <el-option label="最大回撤" value="max_drawdown" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>

        <el-row :gutter="24">
          <el-col :span="8">
            <el-form-item label="4433法则">
              <el-switch v-model="filters.use_4433" active-text="启用" inactive-text="关闭" />
              <el-tooltip content="4433法则：近1年/2年/3年/5年排名前1/4 + 近3月/6月排名前1/3" placement="top">
                <el-icon style="margin-left: 8px; cursor: help;"><QuestionFilled /></el-icon>
              </el-tooltip>
            </el-form-item>
          </el-col>

          <el-col :span="8" :offset="8" style="display: flex; align-items: center; justify-content: flex-end;">
            <el-button type="primary" @click="search" :loading="loading">
              <el-icon><Search /></el-icon>
              开始筛选
            </el-button>
          </el-col>
        </el-row>
      </el-form>
    </el-card>

    <el-card class="result-panel" shadow="never" style="margin-top: 16px;">
      <template #header>
        <div class="card-header">
          <span>筛选结果（共 {{ total }} 只基金）</span>
          <div class="header-actions">
            <el-button text @click="search">
              <el-icon><Refresh /></el-icon>
              刷新
            </el-button>
          </div>
        </div>
      </template>

      <el-table :data="fundList" v-loading="loading" stripe style="width: 100%">
        <el-table-column prop="code" label="基金代码" width="100" />
        <el-table-column prop="name" label="基金名称" min-width="180" show-overflow-tooltip />
        <el-table-column prop="fund_type" label="类型" width="90" />
        <el-table-column prop="sector" label="赛道" width="100" show-overflow-tooltip>
          <template #default="{ row }">
            {{ row.sector || '-' }}
          </template>
        </el-table-column>
        <el-table-column prop="scale" label="规模(亿)" width="100" sortable>
          <template #default="{ row }">
            {{ row.scale ? row.scale.toFixed(2) : '-' }}
          </template>
        </el-table-column>
        <el-table-column prop="return_1m" label="近1月" width="90" sortable>
          <template #default="{ row }">
            <span :class="getReturnClass(row.return_1m)">
              {{ formatPct(row.return_1m) }}
            </span>
          </template>
        </el-table-column>
        <el-table-column prop="return_3m" label="近3月" width="90" sortable>
          <template #default="{ row }">
            <span :class="getReturnClass(row.return_3m)">
              {{ formatPct(row.return_3m) }}
            </span>
          </template>
        </el-table-column>
        <el-table-column prop="return_6m" label="近6月" width="90" sortable>
          <template #default="{ row }">
            <span :class="getReturnClass(row.return_6m)">
              {{ formatPct(row.return_6m) }}
            </span>
          </template>
        </el-table-column>
        <el-table-column prop="return_1y" label="近1年" width="90" sortable>
          <template #default="{ row }">
            <span :class="getReturnClass(row.return_1y)">
              {{ formatPct(row.return_1y) }}
            </span>
          </template>
        </el-table-column>
        <el-table-column prop="return_3y" label="近3年" width="90" sortable>
          <template #default="{ row }">
            <span :class="getReturnClass(row.return_3y)">
              {{ formatPct(row.return_3y) }}
            </span>
          </template>
        </el-table-column>
        <el-table-column prop="max_drawdown" label="最大回撤" width="100" sortable>
          <template #default="{ row }">
            <span class="drawdown-text">
              {{ formatPct(row.max_drawdown) }}
            </span>
          </template>
        </el-table-column>
        <el-table-column prop="sharpe" label="夏普比率" width="100" sortable>
          <template #default="{ row }">
            {{ row.sharpe ? row.sharpe.toFixed(2) : '-' }}
          </template>
        </el-table-column>
        <el-table-column prop="manager" label="基金经理" width="100" show-overflow-tooltip />
        <el-table-column prop="company" label="基金公司" width="140" show-overflow-tooltip />
        <el-table-column label="操作" width="160" fixed="right">
          <template #default="{ row }">
            <el-button type="primary" text size="small" @click="showNewsDialog(row)">
              多空
            </el-button>
            <el-button type="success" text size="small" @click="showAnalysisDialog(row)">
              深度分析
            </el-button>
          </template>
        </el-table-column>
      </el-table>

      <div class="pagination-wrapper" style="margin-top: 16px; display: flex; justify-content: flex-end;">
        <el-pagination
          v-model:current-page="pagination.page"
          v-model:page-size="pagination.page_size"
          :total="total"
          :page-sizes="[20, 50, 100]"
          layout="total, sizes, prev, pager, next"
          @current-change="search"
          @size-change="search"
        />
      </div>
    </el-card>

    <!-- 资讯多空对话框 -->
    <el-dialog v-model="newsDialogVisible" title="资讯多空判断" width="550px">
      <div v-if="newsLoading" style="text-align: center; padding: 40px;">
        <el-icon class="rotating-icon" :size="32"><Loading /></el-icon>
        <p style="margin-top: 12px;">正在分析...</p>
      </div>
      <div v-else-if="newsError" style="color: var(--el-color-danger);">{{ newsError }}</div>
      <div v-else-if="newsData">
        <div class="news-fund-info">
          <span class="news-fund-name">{{ newsData.fund_name }}</span>
          <span class="news-fund-code">({{ newsData.fund_code }})</span>
          <el-tag v-if="newsData.sector" size="small" style="margin-left: 8px;">{{ newsData.sector }}</el-tag>
        </div>
        <el-divider />
        <div class="news-signal" :class="`signal-${newsData.signal}`">
          <span class="signal-icon">{{ newsData.signal === 'bullish' ? '📈' : newsData.signal === 'bearish' ? '📉' : '➡️' }}</span>
          <span class="signal-text">{{ newsData.signal === 'bullish' ? '看多' : newsData.signal === 'bearish' ? '看空' : '中性' }}</span>
          <span class="signal-confidence">置信度 {{ newsData.confidence }}%</span>
        </div>
        <div v-if="newsData.score !== undefined" style="margin: 12px 0;">
          <span style="font-size: 12px; color: var(--el-text-color-secondary);">多空评分</span>
          <el-progress
            :percentage="Math.abs(newsData.score)"
            :color="newsData.score > 0 ? '#f56c6c' : '#67c23a'"
            :stroke-width="8"
            style="margin-top: 4px;"
          />
        </div>
        <div v-if="newsData.key_factors?.length" style="margin-top: 12px;">
          <div class="analysis-label">关键因素</div>
          <el-tag
            v-for="(f, i) in newsData.key_factors"
            :key="i"
            size="small"
            style="margin: 2px 4px 2px 0;"
          >{{ f }}</el-tag>
        </div>
        <div v-if="newsData.sector_outlook" style="margin-top: 12px;">
          <div class="analysis-label">赛道前景</div>
          <div class="analysis-text">{{ newsData.sector_outlook }}</div>
        </div>
        <div v-if="newsData.action_suggestion" style="margin-top: 12px;">
          <div class="analysis-label">操作建议</div>
          <div class="analysis-text">{{ newsData.action_suggestion }}</div>
        </div>
        <div v-if="newsData.risk_warning" style="margin-top: 12px;">
          <div class="analysis-label">风险提示</div>
          <el-alert type="warning" :closable="false" :title="newsData.risk_warning" />
        </div>
      </div>
    </el-dialog>

    <!-- 多智能体持仓分析对话框 -->
    <el-dialog v-model="analysisDialogVisible" title="多智能体持仓分析" width="650px">
      <div v-if="analysisLoading" style="text-align: center; padding: 40px;">
        <el-icon class="rotating-icon" :size="32"><Loading /></el-icon>
        <p style="margin-top: 12px;">多智能体正在分析中...</p>
      </div>
      <div v-else-if="analysisError" style="color: var(--el-color-danger);">{{ analysisError }}</div>
      <div v-else-if="analysisData">
        <div class="news-fund-info">
          <span class="news-fund-name">{{ analysisData.fund_name }}</span>
          <span class="news-fund-code">({{ analysisData.fund_code }})</span>
          <el-tag size="small" style="margin-left: 8px;">{{ analysisData.holdings_count || 0 }}只持仓</el-tag>
        </div>
        <div v-if="analysisData.consensus" class="news-signal" :class="`signal-${analysisData.consensus}`">
          <span class="signal-icon">{{ analysisData.consensus === 'bullish' ? '📈' : analysisData.consensus === 'bearish' ? '📉' : '➡️' }}</span>
          <span class="signal-text">{{ analysisData.consensus === 'bullish' ? '看多' : analysisData.consensus === 'bearish' ? '看空' : '中性' }}</span>
          <span class="signal-confidence">共识度 {{ analysisData.confidence }}%</span>
        </div>
        <el-divider />
        <div v-if="analysisData.agents" class="agents-panel">
          <el-collapse>
            <el-collapse-item title="📊 市场分析师" name="market">
              <div class="agent-text">{{ analysisData.agents.market_analyst }}</div>
            </el-collapse-item>
            <el-collapse-item title="💰 基本面分析师" name="fundamental">
              <div class="agent-text">{{ analysisData.agents.fundamental_analyst }}</div>
            </el-collapse-item>
            <el-collapse-item title="📈 技术面分析师" name="technical">
              <div class="agent-text">{{ analysisData.agents.technical_analyst }}</div>
            </el-collapse-item>
            <el-collapse-item title="⚠️ 风险分析师" name="risk">
              <div class="agent-text">{{ analysisData.agents.risk_analyst }}</div>
            </el-collapse-item>
            <el-collapse-item title="🎯 策略师综合观点" name="strategist">
              <div class="agent-text">{{ analysisData.agents.strategist }}</div>
            </el-collapse-item>
          </el-collapse>
        </div>
        <div v-if="analysisData.strengths?.length" style="margin-top: 12px;">
          <div class="analysis-label">持仓优势</div>
          <el-tag
            v-for="(s, i) in analysisData.strengths"
            :key="i"
            type="success"
            size="small"
            style="margin: 2px 4px 2px 0;"
          >{{ s }}</el-tag>
        </div>
        <div v-if="analysisData.weaknesses?.length" style="margin-top: 12px;">
          <div class="analysis-label">持仓劣势</div>
          <el-tag
            v-for="(w, i) in analysisData.weaknesses"
            :key="i"
            type="danger"
            size="small"
            style="margin: 2px 4px 2px 0;"
          >{{ w }}</el-tag>
        </div>
        <div v-if="analysisData.recommendation" style="margin-top: 12px;">
          <div class="analysis-label">综合投资建议</div>
          <div class="analysis-text">{{ analysisData.recommendation }}</div>
        </div>
      </div>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { Search, Refresh, QuestionFilled, Loading } from '@element-plus/icons-vue'
import { fundApi, type FundInfo, type NewsSentiment, type HoldingsAnalysis } from '@/api/funds'

const loading = ref(false)
const fundList = ref<FundInfo[]>([])
const total = ref(0)
const sectorOptions = ref<string[]>([])

const filters = reactive({
  use_4433: false,
  fund_types: [] as string[],
  sectors: [] as string[],
  min_scale: undefined as number | undefined,
  min_years: undefined as number | undefined,
  max_drawdown: undefined as number | undefined,
  min_sharpe: undefined as number | undefined,
  sort_by: '' as string,
})

const pagination = reactive({
  page: 1,
  page_size: 20,
})

function formatPct(val: number | undefined): string {
  if (val === undefined || val === null) return '-'
  const sign = val > 0 ? '+' : ''
  return `${sign}${val.toFixed(2)}%`
}

function getReturnClass(val: number | undefined): string {
  if (val === undefined || val === null) return ''
  return val > 0 ? 'return-positive' : val < 0 ? 'return-negative' : ''
}

function resetFilters() {
  filters.use_4433 = false
  filters.fund_types = []
  filters.sectors = []
  filters.min_scale = undefined
  filters.min_years = undefined
  filters.max_drawdown = undefined
  filters.min_sharpe = undefined
  filters.sort_by = ''
  pagination.page = 1
}

async function loadSectors() {
  const res = await fundApi.getSectors()
  if (res.success) {
    sectorOptions.value = res.data || []
  }
}

// 资讯多空对话框
const newsDialogVisible = ref(false)
const newsLoading = ref(false)
const newsData = ref<NewsSentiment | null>(null)
const newsError = ref('')

async function showNewsDialog(row: FundInfo) {
  newsDialogVisible.value = true
  newsLoading.value = true
  newsData.value = null
  newsError.value = ''
  try {
    const res = await fundApi.getNewsSentiment(row.code)
    if (res.success) {
      newsData.value = res.data
    } else {
      newsError.value = '获取资讯分析失败'
    }
  } catch (e: any) {
    newsError.value = e?.message || '请求失败'
  } finally {
    newsLoading.value = false
  }
}

// 多智能体持仓分析对话框
const analysisDialogVisible = ref(false)
const analysisLoading = ref(false)
const analysisData = ref<HoldingsAnalysis | null>(null)
const analysisError = ref('')

async function showAnalysisDialog(row: FundInfo) {
  analysisDialogVisible.value = true
  analysisLoading.value = true
  analysisData.value = null
  analysisError.value = ''
  try {
    const res = await fundApi.getHoldingsAnalysis(row.code)
    if (res.success) {
      analysisData.value = res.data
    } else {
      analysisError.value = '获取持仓分析失败'
    }
  } catch (e: any) {
    analysisError.value = e?.message || '请求失败'
  } finally {
    analysisLoading.value = false
  }
}

onMounted(() => {
  loadSectors()
  search()
})

async function search() {
  loading.value = true
  try {
    const params: Record<string, any> = {
      page: pagination.page,
      page_size: pagination.page_size,
    }
    if (filters.use_4433) params.use_4433 = true
    if (filters.fund_types.length > 0) params.fund_types = filters.fund_types.join(',')
    if (filters.sectors.length > 0) params.sectors = filters.sectors.join(',')
    if (filters.min_scale) params.min_scale = filters.min_scale
    if (filters.min_years) params.min_years = filters.min_years
    if (filters.max_drawdown) params.max_drawdown = filters.max_drawdown
    if (filters.min_sharpe) params.min_sharpe = filters.min_sharpe
    if (filters.sort_by) params.sort_by = filters.sort_by

    const res = await fundApi.screening(params)
    if (res.success) {
      fundList.value = res.data.funds || []
      total.value = res.data.total || 0
    }
  } finally {
    loading.value = false
  }
}
</script>

<style lang="scss" scoped>
.fund-screening {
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

  .return-positive {
    color: #f56c6c;
  }

  .return-negative {
    color: #67c23a;
  }

  .drawdown-text {
    color: #67c23a;
  }

  .news-fund-info {
    display: flex;
    align-items: center;
    margin-bottom: 8px;

    .news-fund-name {
      font-size: 16px;
      font-weight: 700;
    }

    .news-fund-code {
      color: var(--el-text-color-secondary);
      margin-left: 6px;
    }
  }

  .news-signal {
    display: flex;
    align-items: center;
    gap: 12px;
    padding: 12px 16px;
    border-radius: 8px;
    margin: 12px 0;

    &.signal-bullish {
      background: #fef0f0;
      border: 1px solid #fde2e2;
    }

    &.signal-bearish {
      background: #f0f9eb;
      border: 1px solid #e1f3d8;
    }

    &.signal-neutral {
      background: var(--el-fill-color-lighter);
      border: 1px solid var(--el-border-color-lighter);
    }

    .signal-icon {
      font-size: 24px;
    }

    .signal-text {
      font-size: 16px;
      font-weight: 700;
    }

    .signal-confidence {
      font-size: 12px;
      color: var(--el-text-color-secondary);
    }
  }

  .analysis-label {
    font-weight: 600;
    font-size: 12px;
    color: var(--el-text-color-secondary);
    margin-bottom: 4px;
  }

  .analysis-text {
    font-size: 13px;
    line-height: 1.6;
    color: var(--el-text-color-primary);
  }

  .agents-panel {
    .agent-text {
      font-size: 13px;
      line-height: 1.6;
      color: var(--el-text-color-primary);
      padding: 4px 0;
    }
  }

  .rotating-icon {
    animation: rotate 2s linear infinite;
  }
}

@keyframes rotate {
  from { transform: rotate(0deg); }
  to { transform: rotate(360deg); }
}
</style>
