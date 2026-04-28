import { getAccessToken } from './auth'
import type { AgentRun, AgentStep, CreateRunRequest, LeadCandidate } from '../types'

const BASE_URL = (import.meta.env.VITE_API_BASE_URL as string).replace(/\/$/, '')

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const token = await getAccessToken()
  const res = await fetch(`${BASE_URL}${path}`, {
    ...init,
    headers: {
      'Content-Type': 'application/json',
      Authorization: `Bearer ${token}`,
      ...(init.headers ?? {}),
    },
  })
  if (!res.ok) {
    const text = await res.text()
    throw new Error(`API error ${res.status}: ${text}`)
  }
  return res.json() as Promise<T>
}

export async function createRun(req: CreateRunRequest): Promise<AgentRun> {
  return request<AgentRun>('/runs', {
    method: 'POST',
    body: JSON.stringify(req),
  })
}

export async function listRuns(): Promise<AgentRun[]> {
  return request<AgentRun[]>('/runs')
}

export async function getRun(
  runId: string,
): Promise<AgentRun & { steps: AgentStep[] }> {
  return request<AgentRun & { steps: AgentStep[] }>(`/runs/${runId}`)
}

export async function getLeads(runId: string): Promise<LeadCandidate[]> {
  return request<LeadCandidate[]>(`/runs/${runId}/leads`)
}

export function getLeadsExportUrl(runId: string): string {
  return `${BASE_URL}/runs/${runId}/leads/export`
}
