import { ApiClient } from './request'

export interface FundBrief {
  code: string
  name: string
  sector: string
  fund_type: string
  return_1y?: number
  return_6m?: number
  match_score: number
}

export interface KondratievCycle {
  current_phase: string
  phase_description: string
  timeline: string
  key_drivers: string[]
}

// 四维度分析
export interface MacroPolicyDim {
  inventory_cycle: string
  ppi_trend: string
  social_finance_trend: string
  key_policies: string[]
  summary: string
}

export interface CapitalFlowDim {
  northbound_focus: string[]
  main_force_top5: string[]
  mutual_fund_overweight: string
  mutual_fund_underweight: string
  summary: string
}

export interface IndustryProsperityDim {
  earnings_upgrade_sectors: string[]
  earnings_downgrade_sectors: string[]
  undeniable_trends: string[]
  summary: string
}

export interface TechnicalValuationDim {
  weekly_uptrend_sectors: string[]
  weekly_downtrend_sectors: string[]
  high_valuation_sectors: string
  low_valuation_sectors: string
  summary: string
}

export interface FourDimensionAnalysis {
  macro_policy: MacroPolicyDim
  capital_flow: CapitalFlowDim
  industry_prosperity: IndustryProsperityDim
  technical_valuation: TechnicalValuationDim
}

export interface IndustryChainItem {
  name: string
  position: string
  analysis: string
  fund_keywords: string[]
  signal: 'green' | 'yellow' | 'red'
  matched_funds?: FundBrief[]
}

export interface PhaseStrategy {
  phase: string
  strategy: string
  allocation: string
  focus_sectors: string[]
}

export interface CurrentJudgment {
  market_stage: string
  core_logic: string
  confidence: number
}

export interface StrategyData {
  enabled: boolean
  error?: string
  kondratiev_cycle?: KondratievCycle
  four_dimension_analysis?: FourDimensionAnalysis
  industry_chain?: IndustryChainItem[]
  phase_strategies?: PhaseStrategy[]
  current_judgment?: CurrentJudgment
  risk_alerts?: string[]
}

export interface FourSignal {
  name: string
  status: 'green' | 'yellow' | 'red'
  detail: string
  affected_sectors: string[]
}

export interface MainlineItem {
  rank: number
  name: string
  echelon: string
  core_logic: string
  phase: string
  phase_reason: string
  fund_keywords: string[]
  confidence: number
  time_horizon: string
  catalyst: string
  matched_funds?: FundBrief[]
}

export interface EchelonSummary {
  first_echelon: string
  second_echelon: string
  watch_list: string
}

export interface KeyRisk {
  risk_name: string
  risk_detail: string
  severity: 'high' | 'medium'
}

export interface ObservationIndicator {
  indicator_name: string
  what_to_watch: string
  bullish_scenario: string
  bearish_scenario: string
}

export interface HoldDiscipline {
  rule: string
  description: string
  trigger_condition: string
}

export interface SellSignal {
  signal: string
  description: string
  severity: 'high' | 'medium' | 'low'
}

export interface TacticsData {
  enabled: boolean
  error?: string
  mainline_ranking?: MainlineItem[]
  echelon_summary?: EchelonSummary
  four_signals?: FourSignal[]
  key_risk?: KeyRisk
  observation_indicator?: ObservationIndicator
  hold_discipline?: HoldDiscipline[]
  sell_signals?: SellSignal[]
  industry_chain_with_funds?: IndustryChainItem[]
}

export interface AnalysisResult {
  enabled: boolean
  error?: string
  strategy?: StrategyData
  tactics?: TacticsData
  generated_at?: string
}

export const marketAnalysisApi = {
  status: () => ApiClient.get<{ deepseek_available: boolean }>('/api/market-analysis/status'),

  getStrategy: () => ApiClient.get<StrategyData>('/api/market-analysis/strategy'),

  getTactics: () => ApiClient.get<TacticsData>('/api/market-analysis/tactics'),

  analyze: () => ApiClient.post<AnalysisResult>('/api/market-analysis/analyze')
}
