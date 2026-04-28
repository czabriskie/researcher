export type RunStatus = 'pending' | 'running' | 'complete' | 'failed'
export type StepStatus = 'pending' | 'running' | 'complete' | 'failed' | 'skipped'

export interface AgentRun {
  id: string
  status: RunStatus
  task_description: string
  config: Record<string, unknown>
  correlation_id: string
  created_at: string
  updated_at: string
}

export interface AgentStep {
  id: string
  run_id: string
  step_name: string
  status: StepStatus
  result: Record<string, unknown> | null
  error_message: string | null
  created_at: string
  updated_at: string
}

export interface LeadCandidate {
  id: string
  run_id: string
  company_name: string
  website: string | null
  contact_name: string | null
  contact_email: string | null
  contact_phone: string | null
  address: string | null
  state: string | null
  industry: string | null
  equipment_types: string[]
  source_url: string | null
  source_type: string
  score: number | null
  confidence: number | null
  reasoning: string | null
  signals: Record<string, boolean> | null
}

export interface CreateRunRequest {
  task_description: string
  config: Record<string, unknown>
}
