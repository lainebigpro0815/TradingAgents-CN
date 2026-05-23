import { ApiClient } from './request'

export interface ScreeningParams {
  use_4433?: boolean
  fund_types?: string
  min_scale?: number
  min_years?: number
  max_drawdown?: number
  min_sharpe?: number
  sort_by?: string
  page?: number
  page_size?: number
}

export interface FundInfo {
  code: string
  name: string
  type: string
  scale?: number
  years?: number
  return_1m?: number
  return_3m?: number
  return_6m?: number
  return_1y?: number
  return_3y?: number
  max_drawdown?: number
  sharpe?: number
  manager?: string
  company?: string
}

export interface FundNav {
  date: string
  nav: number
  acc_nav: number
}

export interface FundHolding {
  stock_code: string
  stock_name: string
  ratio: number
  market_value?: number
}

export interface FundManager {
  name: string
  tenure?: string
  description?: string
  funds?: string[]
}

export const fundApi = {
  getCategories: () => ApiClient.get<string[]>('/api/funds/categories'),

  screening: (params: ScreeningParams) =>
    ApiClient.get<{ items: FundInfo[]; total: number }>('/api/funds/screening', { params }),

  getInfo: (code: string) => ApiClient.get<FundInfo>(`/api/funds/${code}`),

  getNav: (code: string) => ApiClient.get<FundNav[]>(`/api/funds/${code}/nav`),

  getHoldings: (code: string, year?: string) =>
    ApiClient.get<FundHolding[]>(`/api/funds/${code}/holdings`, { params: { year } }),

  getManager: (code: string) => ApiClient.get<FundManager>(`/api/funds/${code}/manager`),
}
