import { ApiClient } from './request'

export interface TradingRule {
  _id: string
  user_id?: string
  name: string
  rule_type: string
  action: string
  enabled: boolean
  priority: number
  conditions?: Array<{ field: string; operator: string; value: number }>
  description?: string
  created_at?: string
  updated_at?: string
}

export interface RuleCreateData {
  name: string
  rule_type: string
  action: string
  enabled?: boolean
  priority?: number
  conditions?: Array<{ field: string; operator: string; value: number }>
  description?: string
}

export interface RuleUpdateData {
  name?: string
  rule_type?: string
  action?: string
  enabled?: boolean
  priority?: number
  conditions?: Array<{ field: string; operator: string; value: number }>
  description?: string
}

export interface RuleTemplate {
  _id: string
  name: string
  rule_type: string
  action: string
  conditions?: Array<{ field: string; operator: string; value: number }>
  description?: string
}

export interface RuleCheckResult {
  passed: boolean
  violations?: Array<{
    rule_name: string
    reason: string
    severity: string
  }>
  summary?: string
}

export interface RuleParams {
  single_fund_max_pct: number
  total_equity_max_pct: number
  cash_min_pct: number
  max_active_funds: number
  stop_loss_a: number
  stop_loss_b: number
  stop_loss_c: number
  first_buy_min: number
  first_buy_max: number
  first_buy_pct: number
  replenish_amount: number
  replenish_drop_pct: number
  surge_1d_pct: number
  surge_3d_pct: number
  surge_2w_pct: number
  kondratiev_phase: string
  switch_cooling_weeks: number
  switch_max_pct: number
}

export const rulesApi = {
  list: () => ApiClient.get<TradingRule[]>('/api/rules'),

  create: (data: RuleCreateData) => ApiClient.post<TradingRule>('/api/rules', data),

  update: (id: string, data: RuleUpdateData) =>
    ApiClient.put<TradingRule>(`/api/rules/${id}`, data),

  remove: (id: string) => ApiClient.delete<{ success: boolean }>(`/api/rules/${id}`),

  toggle: (id: string) => ApiClient.put<{ enabled: boolean }>(`/api/rules/${id}/toggle`),

  check: () => ApiClient.post<RuleCheckResult>('/api/rules/check'),

  templates: () => ApiClient.get<RuleTemplate[]>('/api/rules/templates'),

  params: () => ApiClient.get<RuleParams>('/api/rules/params'),

  saveParams: (data: Partial<RuleParams>) => ApiClient.put<RuleParams>('/api/rules/params', data)
}
