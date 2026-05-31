/**
 * 贝叶斯投资分析 API — 对应后端 /api/bayesian/* 端点
 */
import { request, type ApiResponse } from './request'
import type {
  Bottleneck,
  InvestmentThesis,
  PortfolioAllocation,
  BayesianPortfolioSnapshot,
  PriorCalculationResult,
  EvidenceSubmissionResult,
  CreateThesisRequest,
  SubmitEvidenceRequest,
  CreateBottleneckRequest,
  CalculatePriorRequest
} from '@/types/bayesian'

export const bayesianApi = {
  // ── 瓶颈管理 ──────────────────────────────────────
  createBottleneck(data: CreateBottleneckRequest): Promise<ApiResponse<Bottleneck>> {
    return request.post('/api/bayesian/bottleneck', data)
  },

  listBottlenecks(params?: {
    type?: string
    page?: number
    page_size?: number
  }): Promise<ApiResponse<Bottleneck[]>> {
    return request.get('/api/bayesian/bottlenecks', { params })
  },

  getBottleneck(bottleneckId: string): Promise<ApiResponse<Bottleneck>> {
    return request.get(`/api/bayesian/bottleneck/${bottleneckId}`)
  },

  // ── 投资论文 ──────────────────────────────────────
  createThesis(data: CreateThesisRequest): Promise<ApiResponse<InvestmentThesis>> {
    return request.post('/api/bayesian/thesis', data)
  },

  getThesis(thesisId: string): Promise<ApiResponse<InvestmentThesis>> {
    return request.get(`/api/bayesian/thesis/${thesisId}`)
  },

  listTheses(params?: {
    status?: string
    stock_symbol?: string
    page?: number
    page_size?: number
  }): Promise<ApiResponse<InvestmentThesis[]>> {
    return request.get('/api/bayesian/theses', { params })
  },

  closeThesis(thesisId: string, status: 'closed_won' | 'closed_loss'): Promise<ApiResponse<null>> {
    return request.delete(`/api/bayesian/thesis/${thesisId}`, { params: { status } })
  },

  // ── 证据提交（核心贝叶斯更新） ──────────────────────
  submitEvidence(
    thesisId: string,
    data: SubmitEvidenceRequest
  ): Promise<ApiResponse<EvidenceSubmissionResult>> {
    return request.post(`/api/bayesian/thesis/${thesisId}/evidence`, data)
  },

  getThesisHistory(thesisId: string): Promise<
    ApiResponse<{
      thesis_id: string
      prior_probability: number
      current_posterior: number
      evidence_count: number
      updates: Record<string, unknown>[]
      evidence: Record<string, unknown>[]
    }>
  > {
    return request.get(`/api/bayesian/thesis/${thesisId}/history`)
  },

  // ── 先验计算 ───────────────────────────────────────
  calculatePrior(data: CalculatePriorRequest): Promise<ApiResponse<PriorCalculationResult>> {
    return request.post('/api/bayesian/prior/calculate', data)
  },

  // ── 组合管理 ───────────────────────────────────────
  getPortfolioAllocation(): Promise<ApiResponse<BayesianPortfolioSnapshot>> {
    return request.get('/api/bayesian/portfolio/allocation')
  },

  rebalancePortfolio(): Promise<
    ApiResponse<{
      needs_rebalance: boolean
      allocations: PortfolioAllocation[]
      recommendations: string[]
    }>
  > {
    return request.post('/api/bayesian/portfolio/rebalance')
  },

  compareThesis(thesisId: string): Promise<
    ApiResponse<{
      thesis: InvestmentThesis
      ranking: number | null
      total_active: number
      top_allocation: PortfolioAllocation | null
    }>
  > {
    return request.get(`/api/bayesian/thesis/${thesisId}/comparison`)
  },

  getStructureLayer(sector?: string): Promise<ApiResponse<StructureLayerData>> {
    return request.get('/api/bayesian/structure-layer', { params: { sector } })
  }
}

export interface StructureLayerData {
  sector: string
  supply_chain: string
  overall_assessment: string
  combined_prior: number
  bottlenecks: StructureBottleneck[]
  analyzed_at: string
}

export interface StructureBottleneck {
  name: string
  type: string
  description: string
  related_companies: string[]
  trigger_events: string[]
  prior_probability: number
  posterior: number
  evidence: {
    type: string
    direction: string
    strength: number
    source_reliability: number
    description: string
  }[]
  updates: { from: number; to: number; direction: string; magnitude: number }[]
  decision: {
    action: string
    hold_days: number
    rationale: string
    next_action: string
    kelly_fraction: number
    confidence_width: number
  }
  funds: { code: string; name: string; type: string; fee: string; reason: string }[]
}
