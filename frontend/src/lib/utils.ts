import type { LeadCandidate, RunStatus, StepStatus } from '../types'

export function formatDate(iso: string): string {
  return new Date(iso).toLocaleString('en-US', {
    month: 'short',
    day: 'numeric',
    year: 'numeric',
    hour: 'numeric',
    minute: '2-digit',
    hour12: true,
  })
}

export function exportToCsv(leads: LeadCandidate[], filename: string): void {
  const headers: (keyof LeadCandidate)[] = [
    'company_name',
    'website',
    'contact_name',
    'contact_email',
    'contact_phone',
    'address',
    'state',
    'industry',
    'equipment_types',
    'source_url',
    'source_type',
    'score',
    'confidence',
    'reasoning',
  ]

  const escape = (val: unknown): string => {
    if (val === null || val === undefined) return ''
    const str = Array.isArray(val) ? val.join('; ') : String(val)
    return str.includes(',') || str.includes('"') || str.includes('\n')
      ? `"${str.replace(/"/g, '""')}"`
      : str
  }

  const rows = [
    headers.join(','),
    ...leads.map((lead) => headers.map((h) => escape(lead[h])).join(',')),
  ]

  const blob = new Blob([rows.join('\n')], { type: 'text/csv;charset=utf-8;' })
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = filename
  link.click()
  URL.revokeObjectURL(url)
}

export function statusColor(status: RunStatus | StepStatus): string {
  switch (status) {
    case 'pending':
      return 'gray'
    case 'running':
      return 'blue'
    case 'complete':
      return 'green'
    case 'failed':
      return 'red'
    case 'skipped':
      return 'yellow'
    default:
      return 'gray'
  }
}
