import { ApiClient } from './request'

export interface ScreeningParams {
  use_4433?: boolean
  fund_types?: string
  sectors?: string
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
  fund_type: string
  sector?: string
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

export interface NewsSentiment {
  enabled: boolean
  fund_code?: string
  fund_name?: string
  sector?: string
  signal?: 'bullish' | 'neutral' | 'bearish'
  confidence?: number
  score?: number
  key_factors?: string[]
  sector_outlook?: string
  action_suggestion?: string
  risk_warning?: string
  error?: string
  message?: string
}

export interface HoldingsAnalysis {
  enabled: boolean
  fund_code?: string
  fund_name?: string
  holdings_count?: number
  agents?: {
    market_analyst?: string
    fundamental_analyst?: string
    technical_analyst?: string
    risk_analyst?: string
    strategist?: string
  }
  consensus?: 'bullish' | 'neutral' | 'bearish'
  confidence?: number
  score?: number
  strengths?: string[]
  weaknesses?: string[]
  recommendation?: string
  risk_level?: string
  error?: string
  message?: string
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

  getSectors: () => ApiClient.get<string[]>('/api/funds/sectors'),

  screening: (params: ScreeningParams) =>
    ApiClient.get<{ funds: FundInfo[]; total: number; page: number; page_size: number }>(
      '/api/funds/screening',
      params
    ),

  getInfo: (code: string) => ApiClient.get<FundInfo>(`/api/funds/${code}`),

  getNav: (code: string) => ApiClient.get<FundNav[]>(`/api/funds/${code}/nav`),

  getHoldings: (code: string, year?: string) =>
    ApiClient.get<FundHolding[]>(`/api/funds/${code}/holdings`, { year }),

  getManager: (code: string) => ApiClient.get<FundManager>(`/api/funds/${code}/manager`),

  getNewsSentiment: (code: string) =>
    ApiClient.get<NewsSentiment>(`/api/funds/${code}/news-sentiment`),

  getHoldingsAnalysis: (code: string) =>
    ApiClient.get<HoldingsAnalysis>(`/api/funds/${code}/holdings-analysis`)
}
