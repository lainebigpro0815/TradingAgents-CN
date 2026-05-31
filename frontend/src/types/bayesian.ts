/**
 * 贝叶斯投资分析 — TypeScript 类型定义
 * 对应后端 app/models/bayesian.py 中的 Pydantic V2 模型
 */

export type BottleneckType =
  | 'supply_chain'
  | 'technology'
  | 'regulatory'
  | 'capacity'
  | 'geopolitical'
  | 'talent'
  | 'patent'

export type EvidenceType =
  | 'patent'
  | 'long_term_contract'
  | 'yield_rate'
  | 'management_quality'
  | 'academic_paper'
  | 'bom_analysis'
  | 'capacity_expansion'
  | 'regulatory_filing'
  | 'customer_win'
  | 'competitive_moat'
  | 'industry_news'
  | 'financial_report'
  | 'insider_transaction'

export type EvidenceDirection = 'bullish' | 'bearish'
export type ThesisStatus = 'active' | 'paused' | 'closed_won' | 'closed_loss'

export interface SupplyChainNode {
  name: string
  tier: number
  criticality_score: number
  substitution_difficulty: number
  geopolitical_risk: number
  concentration_risk: number
  country?: string
}

export interface BOMComponent {
  name: string
  material?: string
  is_single_source: boolean
  criticality_score: number
  substitution_difficulty: number
  lead_time_days: number
  annual_cost: number
  supplier_count: number
}

export interface AcademicPaper {
  title: string
  trl: number
  credibility: number
  bottleneck_relevance: number
  key_findings?: string
  url?: string
}

export interface EvidencePiece {
  evidence_id: string
  evidence_type: EvidenceType
  direction: EvidenceDirection
  strength: number
  source_reliability: number
  description: string
  source_url?: string
  timestamp: string
}

export interface BayesianLogEntry {
  evidence_id: string
  old_posterior: number
  new_posterior: number
  likelihood: number
  marginal_likelihood: number
  update_magnitude: number
  direction: string
  timestamp: string
}

export interface Bottleneck {
  _id?: string
  bottleneck_id: string
  name: string
  bottleneck_type: BottleneckType
  description: string
  stock_symbols: string[]
  prior_probability: number
  confidence_interval?: [number, number]
  supply_chain_nodes: SupplyChainNode[]
  bom_components: BOMComponent[]
  academic_papers: AcademicPaper[]
  created_at: string
  updated_at: string
}

export interface InvestmentThesis {
  _id?: string
  thesis_id: string
  user_id: string
  stock_symbol: string
  stock_name: string
  bottleneck_id: string
  bottleneck_name: string
  prior_probability: number
  current_posterior: number
  confidence_interval?: [number, number]
  evidence_history: EvidencePiece[]
  bayesian_log: BayesianLogEntry[]
  position_size_pct: number
  entry_price?: number
  stop_loss_threshold: number
  conviction_threshold: number
  status: ThesisStatus
  kelly_fraction: number
  created_at: string
  updated_at: string
  tags: string[]
}

export interface PortfolioAllocation {
  thesis_id: string
  stock_symbol: string
  stock_name: string
  posterior_probability: number
  kelly_fraction: number
  suggested_allocation_pct: number
  current_allocation_pct: number
  rebalance_needed: boolean
  ranking: number
}

export interface BayesianPortfolioSnapshot {
  user_id: string
  allocations: PortfolioAllocation[]
  total_capital: number
  timestamp: string
  rebalance_recommendations: string[]
  summary?: string
}

export interface PriorCalculationResult {
  bottleneck_id?: string
  combined_prior: number
  bom_prior?: number
  supply_chain_prior?: number
  papers_prior?: number
  confidence_interval: [number, number]
  methodology: string
}

export interface EvidenceSubmissionResult {
  update: BayesianLogEntry
  new_posterior: number
  recommendation: string
  thesis_id: string
}

// API 请求类型
export interface CreateThesisRequest {
  stock_symbol: string
  stock_name?: string
  bottleneck_id: string
  prior_override?: number
  position_size_pct?: number
  tags?: string[]
}

export interface SubmitEvidenceRequest {
  evidence_type: EvidenceType
  direction: EvidenceDirection
  strength?: number
  source_reliability?: number
  description?: string
  source_url?: string
}

export interface CreateBottleneckRequest {
  name: string
  bottleneck_type: BottleneckType
  description?: string
  stock_symbols?: string[]
  supply_chain_nodes?: SupplyChainNode[]
  bom_components?: BOMComponent[]
  academic_papers?: AcademicPaper[]
}

export interface CalculatePriorRequest {
  bottleneck_id?: string
  use_bom?: boolean
  use_supply_chain?: boolean
  use_papers?: boolean
  bom_data?: any
  supply_chain_data?: any
  papers_data?: AcademicPaper[]
}
