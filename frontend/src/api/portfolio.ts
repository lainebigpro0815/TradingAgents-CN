import { ApiClient } from './request'

export interface PortfolioItem {
  _id: string
  user_id: string
  fund_code: string
  fund_name: string
  amount: number
  cost_price?: number
  shares?: number
  add_date: string
  notes: string
}

export interface PortfolioAddData {
  fund_code: string
  fund_name: string
  amount: number
  cost_price?: number
  shares?: number
  notes?: string
}

export interface PortfolioUpdateData {
  fund_code?: string
  fund_name?: string
  amount?: number
  cost_price?: number
  shares?: number
  notes?: string
}

export interface PenetrationResult {
  stocks: Array<{
    stock_code: string
    stock_name: string
    ratio: number
    market_value?: number
  }>
  summary?: {
    total_funds: number
    total_stocks: number
    total_value: number
  }
}

export interface PortfolioAdvice {
  advice: string
  risks?: string[]
  suggestions?: string[]
}

export const portfolioApi = {
  list: () => ApiClient.get<PortfolioItem[]>('/api/portfolio'),

  add: (data: PortfolioAddData) => ApiClient.post<PortfolioItem>('/api/portfolio', data),

  update: (id: string, data: PortfolioUpdateData) =>
    ApiClient.put<PortfolioItem>(`/api/portfolio/${id}`, data),

  remove: (id: string) => ApiClient.delete<{ success: boolean }>(`/api/portfolio/${id}`),

  penetration: () => ApiClient.get<PenetrationResult>('/api/portfolio/penetration'),

  advice: () => ApiClient.get<PortfolioAdvice>('/api/portfolio/advice'),
}
