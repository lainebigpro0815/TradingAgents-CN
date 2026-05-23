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
        <el-table-column prop="type" label="类型" width="90" />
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
  </div>
</template>

<script setup lang="ts">
import { ref, reactive } from 'vue'
import { Search, Refresh, QuestionFilled } from '@element-plus/icons-vue'
import { fundApi, type FundInfo } from '@/api/funds'

const loading = ref(false)
const fundList = ref<FundInfo[]>([])
const total = ref(0)

const filters = reactive({
  use_4433: false,
  fund_types: [] as string[],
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
  filters.min_scale = undefined
  filters.min_years = undefined
  filters.max_drawdown = undefined
  filters.min_sharpe = undefined
  filters.sort_by = ''
  pagination.page = 1
}

async function search() {
  loading.value = true
  try {
    const params: Record<string, any> = {
      page: pagination.page,
      page_size: pagination.page_size,
    }
    if (filters.use_4433) params.use_4433 = true
    if (filters.fund_types.length > 0) params.fund_types = filters.fund_types.join(',')
    if (filters.min_scale) params.min_scale = filters.min_scale
    if (filters.min_years) params.min_years = filters.min_years
    if (filters.max_drawdown) params.max_drawdown = filters.max_drawdown
    if (filters.min_sharpe) params.min_sharpe = filters.min_sharpe
    if (filters.sort_by) params.sort_by = filters.sort_by

    const res = await fundApi.screening(params)
    if (res.success) {
      fundList.value = res.data.items || []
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
}
</style>
