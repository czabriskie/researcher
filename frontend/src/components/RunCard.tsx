import { useNavigate } from 'react-router-dom'
import type { AgentRun } from '../types'
import StatusBadge from './StatusBadge'
import { formatDate } from '../lib/utils'

interface RunCardProps {
  run: AgentRun
}

export default function RunCard({ run }: RunCardProps) {
  const navigate = useNavigate()
  const shortId = run.id.slice(0, 8)
  const description =
    run.task_description.length > 80
      ? run.task_description.slice(0, 80) + '…'
      : run.task_description

  return (
    <button
      onClick={() => navigate(`/runs/${run.id}`)}
      className="w-full text-left bg-white rounded-lg shadow-sm border border-gray-200 p-4 hover:shadow-md transition-shadow"
    >
      <div className="flex items-center justify-between mb-2">
        <span className="text-sm font-mono text-gray-500">#{shortId}</span>
        <StatusBadge status={run.status} />
      </div>
      <p className="text-gray-800 text-sm leading-relaxed mb-3">{description}</p>
      <p className="text-xs text-gray-400">{formatDate(run.created_at)}</p>
    </button>
  )
}
