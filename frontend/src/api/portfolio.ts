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

export interface LLMAnalysis {
  enabled: boolean
  concentration_risk?: {
    level: string
    score: number
    detail: string
  }
  overlap_analysis?: {
    level: string
    score: number
    detail: string
  }
  diversification?: {
    level: string
    score: number
    detail: string
  }
  risk_assessment?: {
    overall_risk: string
    key_risks: string[]
    detail: string
  }
  rebalance_suggestions?: Array<{
    action: string
    target: string
    reason: string
    priority: string
  }>
  summary?: string
}

export interface PenetrationResult {
  stocks: Array<{
    stock_code: string
    stock_name: string
    ratio: number
    source_funds: string[]
    market_value?: number
  }>
  fund_overlap?: Array<{
    fund_a: string
    fund_b: string
    common_stocks: string[]
    similarity: number
  }>
  summary?: {
    total_funds: number
    total_stocks: number
    total_value: number
  }
  concentration_risk?: string
  llm_analysis?: LLMAnalysis
}

export interface LLMAdvice {
  enabled: boolean
  portfolio_score?: number
  risk_assessment?: {
    level: string
    detail: string
  }
  market_outlook?: string
  allocation_advice?: {
    current_issues: string[]
    suggested_adjustments: Array<{
      fund: string
      action: string
      ratio_change: string
      reason: string
    }>
  }
  timing_advice?: string
  key_warnings?: string[]
  summary?: string
  error?: string
  message?: string
}

export interface PortfolioAdvice {
  advice: string
  risks?: string[]
  suggestions?: string[]
  llm_advice?: LLMAdvice
}

export interface NewsItem {
  stock_code: string
  stock_name: string
  title: string
  content: string
  date: string
  source: string
  url: string
}

export interface NewsAnalysis {
  enabled: boolean
  fund_count?: number
  stock_count?: number
  total_amount?: number
  message?: string
  news: NewsItem[]
  llm_analysis?: {
    overall_sentiment?: 'bullish' | 'bearish' | 'neutral'
    sentiment_score?: number
    summary?: string
    news_analysis?: Array<{
      news_index: number
      sentiment: 'bullish' | 'bearish' | 'neutral'
      impact: '高' | '中' | '低'
      affected_funds: string[]
      reason: string
    }>
    trading_advice?: {
      direction: string
      confidence: number
      detail: string
    }
    key_points?: string[]
    risk_alerts?: string[]
    error?: string
  }
}

export interface MultiAgentAnalysis {
  enabled: boolean
  fund_count?: number
  total_amount?: number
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
  message?: string
  error?: string
}

export const portfolioApi = {
  list: () => ApiClient.get<PortfolioItem[]>('/api/portfolio'),

  add: (data: PortfolioAddData) => ApiClient.post<PortfolioItem>('/api/portfolio', data),

  update: (id: string, data: PortfolioUpdateData) =>
    ApiClient.put<PortfolioItem>(`/api/portfolio/${id}`, data),

  remove: (id: string) => ApiClient.delete<{ success: boolean }>(`/api/portfolio/${id}`),

  penetration: () => ApiClient.get<PenetrationResult>('/api/portfolio/penetration'),

  advice: () => ApiClient.get<PortfolioAdvice>('/api/portfolio/advice'),

  multiAgentAnalysis: () =>
    ApiClient.get<MultiAgentAnalysis>('/api/portfolio/multi-agent-analysis'),

  newsAnalysis: () => ApiClient.get<NewsAnalysis>('/api/portfolio/news-analysis')
}
