<template>
  <div class="trading-rules">
    <div class="page-header">
      <h1 class="page-title">
        <el-icon><Setting /></el-icon>
        交易规则
      </h1>
      <p class="page-description">
        配置智能交易规则，自动监控持仓风险，辅助投资决策
      </p>
    </div>

    <el-row :gutter="16">
      <el-col :span="16">
        <el-card shadow="never">
          <template #header>
            <div class="card-header">
              <span>规则列表</span>
              <div class="header-actions">
                <el-button size="small" @click="loadTemplates">
                  <el-icon><Collection /></el-icon>
                  模板
                </el-button>
                <el-button type="primary" size="small" @click="showAddDialog = true">
                  <el-icon><Plus /></el-icon>
                  新建规则
                </el-button>
              </div>
            </div>
          </template>

          <el-table :data="ruleList" v-loading="loading" stripe>
            <el-table-column prop="name" label="规则名称" min-width="150" show-overflow-tooltip />
            <el-table-column prop="type" label="类型" width="100">
              <template #default="{ row }">
                <el-tag size="small">{{ getTypeLabel(row.type) }}</el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="action" label="动作" width="100">
              <template #default="{ row }">
                <el-tag size="small" :type="row.action === 'alert' ? 'warning' : 'info'">
                  {{ row.action === 'alert' ? '提醒' : row.action === 'block' ? '阻止' : '记录' }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="priority" label="优先级" width="80" sortable />
            <el-table-column prop="enabled" label="状态" width="80">
              <template #default="{ row }">
                <el-switch
                  :model-value="row.enabled"
                  size="small"
                  @change="toggleRule(row)"
                />
              </template>
            </el-table-column>
            <el-table-column prop="description" label="描述" min-width="160" show-overflow-tooltip />
            <el-table-column label="操作" width="140" fixed="right">
              <template #default="{ row }">
                <el-button type="primary" text size="small" @click="editRule(row)">编辑</el-button>
                <el-button type="danger" text size="small" @click="removeRule(row)">删除</el-button>
              </template>
            </el-table-column>
          </el-table>
        </el-card>
      </el-col>

      <el-col :span="8">
        <el-card shadow="never" style="margin-bottom: 16px;">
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
                <div v-for="(v, i) in checkResult.violations" :key="i" class="violation-item">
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
          <el-empty v-else description="点击运行检查验证规则" :image-size="80" />
        </el-card>

        <el-card shadow="never">
          <template #header>
            <span>规则模板</span>
          </template>
          <div v-if="templates.length > 0">
            <div
              v-for="t in templates"
              :key="t._id"
              class="template-item"
            >
              <div class="template-header">
                <span class="template-name">{{ t.name }}</span>
                <el-button size="small" text type="primary" @click="useTemplate(t)">使用</el-button>
              </div>
              <div class="template-desc">{{ t.description }}</div>
            </div>
          </div>
          <el-empty v-else description="暂无模板" :image-size="60" />
        </el-card>
      </el-col>
    </el-row>

    <el-dialog
      v-model="showAddDialog"
      :title="editingRule ? '编辑规则' : '新建规则'"
      width="550px"
      @closed="resetForm"
    >
      <el-form :model="form" label-width="80px">
        <el-form-item label="规则名称" required>
          <el-input v-model="form.name" placeholder="如：单股集中度监控" />
        </el-form-item>
        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item label="类型">
              <el-select v-model="form.type" style="width: 100%">
                <el-option label="风险控制" value="risk" />
                <el-option label="收益优化" value="return" />
                <el-option label="合规检查" value="compliance" />
                <el-option label="自定义" value="custom" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="动作">
              <el-select v-model="form.action" style="width: 100%">
                <el-option label="提醒" value="alert" />
                <el-option label="阻止" value="block" />
                <el-option label="记录" value="log" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
        <el-form-item label="优先级">
          <el-input-number v-model="form.priority" :min="0" :max="100" style="width: 100%" />
        </el-form-item>
        <el-form-item label="描述">
          <el-input v-model="form.description" type="textarea" :rows="2" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showAddDialog = false">取消</el-button>
        <el-button type="primary" @click="saveRule" :loading="saving">
          {{ editingRule ? '更新' : '创建' }}
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Setting, Plus, Collection, Finished } from '@element-plus/icons-vue'
import { rulesApi, type TradingRule, type RuleTemplate } from '@/api/rules'

const loading = ref(false)
const ruleList = ref<TradingRule[]>([])
const templates = ref<RuleTemplate[]>([])
const showAddDialog = ref(false)
const editingRule = ref<TradingRule | null>(null)
const saving = ref(false)
const checkLoading = ref(false)
const checkResult = ref<any>(null)

const form = reactive({
  name: '',
  type: 'risk',
  action: 'alert',
  priority: 0,
  description: '',
})

function getTypeLabel(type: string): string {
  const map: Record<string, string> = {
    risk: '风险控制',
    return: '收益优化',
    compliance: '合规检查',
    custom: '自定义',
  }
  return map[type] || type
}

async function loadRules() {
  loading.value = true
  try {
    const res = await rulesApi.list()
    if (res.success) {
      ruleList.value = res.data || []
    }
  } finally {
    loading.value = false
  }
}

async function loadTemplates() {
  const res = await rulesApi.templates()
  if (res.success) {
    templates.value = res.data || []
  }
}

function editRule(rule: TradingRule) {
  editingRule.value = rule
  form.name = rule.name
  form.type = rule.type
  form.action = rule.action
  form.priority = rule.priority
  form.description = rule.description || ''
  showAddDialog.value = true
}

function resetForm() {
  editingRule.value = null
  form.name = ''
  form.type = 'risk'
  form.action = 'alert'
  form.priority = 0
  form.description = ''
}

async function saveRule() {
  if (!form.name) {
    ElMessage.warning('请填写规则名称')
    return
  }
  saving.value = true
  try {
    if (editingRule.value) {
      await rulesApi.update(editingRule.value._id, { ...form })
      ElMessage.success('更新成功')
    } else {
      await rulesApi.create({ ...form })
      ElMessage.success('创建成功')
    }
    showAddDialog.value = false
    await loadRules()
  } finally {
    saving.value = false
  }
}

async function removeRule(rule: TradingRule) {
  try {
    await ElMessageBox.confirm(`确定删除规则"${rule.name}"吗？`, '确认删除', { type: 'warning' })
    await rulesApi.remove(rule._id)
    ElMessage.success('删除成功')
    await loadRules()
  } catch {
    // cancelled
  }
}

async function toggleRule(rule: TradingRule) {
  const res = await rulesApi.toggle(rule._id)
  if (res.success) {
    rule.enabled = res.data.enabled
  }
}

async function runCheck() {
  checkLoading.value = true
  try {
    const res = await rulesApi.check()
    if (res.success) {
      checkResult.value = res.data
    }
  } finally {
    checkLoading.value = false
  }
}

function useTemplate(t: RuleTemplate) {
  form.name = t.name
  form.type = t.type
  form.action = t.action
  form.description = t.description || ''
  showAddDialog.value = true
}

loadRules()
</script>

<style lang="scss" scoped>
.trading-rules {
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

    .header-actions {
      display: flex;
      gap: 8px;
    }
  }

  .violation-item {
    display: flex;
    align-items: flex-start;
    gap: 8px;
    margin-bottom: 10px;
    text-align: left;

    .violation-info {
      flex: 1;

      .violation-rule {
        font-weight: 600;
        font-size: 14px;
      }

      .violation-reason {
        color: var(--el-text-color-secondary);
        font-size: 12px;
        margin-top: 2px;
      }
    }
  }

  .template-item {
    padding: 10px 0;
    border-bottom: 1px solid var(--el-border-color-lighter);

    &:last-child {
      border-bottom: none;
    }

    .template-header {
      display: flex;
      justify-content: space-between;
      align-items: center;

      .template-name {
        font-weight: 600;
        font-size: 14px;
      }
    }

    .template-desc {
      color: var(--el-text-color-secondary);
      font-size: 12px;
      margin-top: 4px;
    }
  }
}
</style>
