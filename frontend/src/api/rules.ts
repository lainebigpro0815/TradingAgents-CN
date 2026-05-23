import { ApiClient } from './request'

export interface TradingRule {
  _id: string
  name: string
  type: string
  action: string
  enabled: boolean
  priority: number
  config?: Record<string, any>
  description?: string
  created_at?: string
  updated_at?: string
}

export interface RuleCreateData {
  name: string
  type: string
  action: string
  enabled?: boolean
  priority?: number
  config?: Record<string, any>
  description?: string
}

export interface RuleUpdateData {
  name?: string
  type?: string
  action?: string
  enabled?: boolean
  priority?: number
  config?: Record<string, any>
  description?: string
}

export interface RuleTemplate {
  _id: string
  name: string
  type: string
  action: string
  config?: Record<string, any>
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

export const rulesApi = {
  list: () => ApiClient.get<TradingRule[]>('/api/rules'),

  create: (data: RuleCreateData) => ApiClient.post<TradingRule>('/api/rules', data),

  update: (id: string, data: RuleUpdateData) =>
    ApiClient.put<TradingRule>(`/api/rules/${id}`, data),

  remove: (id: string) => ApiClient.delete<{ success: boolean }>(`/api/rules/${id}`),

  toggle: (id: string) => ApiClient.put<{ enabled: boolean }>(`/api/rules/${id}/toggle`),

  check: () => ApiClient.post<RuleCheckResult>('/api/rules/check'),

  templates: () => ApiClient.get<RuleTemplate[]>('/api/rules/templates'),
}
