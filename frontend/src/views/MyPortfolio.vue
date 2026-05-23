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

    <el-row :gutter="16">
      <el-col :span="16">
        <el-card shadow="never">
          <template #header>
            <div class="card-header">
              <span>持仓列表</span>
              <el-button type="primary" size="small" @click="showAddDialog = true">
                <el-icon><Plus /></el-icon>
                添加基金
              </el-button>
            </div>
          </template>

          <el-table :data="portfolioList" v-loading="loading" stripe>
            <el-table-column prop="fund_code" label="基金代码" width="100" />
            <el-table-column prop="fund_name" label="基金名称" min-width="160" show-overflow-tooltip />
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
            <el-table-column prop="add_date" label="添加日期" width="120" sortable>
              <template #default="{ row }">
                {{ row.add_date ? row.add_date.slice(0, 10) : '-' }}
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
        </el-card>
      </el-col>

      <el-col :span="8">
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
          </div>
          <el-empty v-else description="点击生成获取智能建议" :image-size="80" />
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
          <el-input v-model="form.fund_code" placeholder="如：000001" />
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
import { ref, reactive } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Wallet, Plus, Refresh, MagicStick, Check } from '@element-plus/icons-vue'
import { portfolioApi, type PortfolioItem } from '@/api/portfolio'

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
const penetration = ref<any>(null)
const adviceLoading = ref(false)
const advice = ref<any>(null)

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
    await portfolioApi.remove(item._id)
    ElMessage.success('删除成功')
    await loadList()
  } catch {
    // cancelled
  }
}

async function loadPenetration() {
  penLoading.value = true
  try {
    const res = await portfolioApi.penetration()
    if (res.success) {
      penetration.value = res.data
    }
  } catch {
    penetration.value = null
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
  } catch {
    advice.value = null
  } finally {
    adviceLoading.value = false
  }
}

loadList()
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
}
</style>
