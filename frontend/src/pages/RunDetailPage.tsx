import { useParams, useNavigate } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { getRun } from '../lib/api'
import StatusBadge from '../components/StatusBadge'
import RunStepsTimeline from '../components/RunStepsTimeline'
import LoadingSpinner from '../components/LoadingSpinner'
import { formatDate } from '../lib/utils'

export default function RunDetailPage() {
  const { runId } = useParams<{ runId: string }>()
  const navigate = useNavigate()

  const { data, isLoading, isError } = useQuery({
    queryKey: ['run', runId],
    queryFn: () => getRun(runId!),
    refetchInterval: (query) => {
      const status = query.state.data?.status
      return status === 'pending' || status === 'running' ? 5_000 : false
    },
    enabled: !!runId,
  })

  if (isLoading) return <LoadingSpinner />

  if (isError || !data) {
    return <p className="text-red-600 text-sm">Failed to load run details.</p>
  }

  return (
    <div className="max-w-3xl">
      <div className="flex items-center gap-3 mb-1">
        <button
          onClick={() => navigate('/dashboard')}
          className="text-sm text-indigo-600 hover:underline"
        >
          ← Runs
        </button>
      </div>

      <div className="bg-white rounded-lg shadow-sm border border-gray-200 p-6 mb-6">
        <div className="flex items-start justify-between gap-4 mb-3">
          <h1 className="text-lg font-semibold text-gray-900 leading-snug">
            {data.task_description}
          </h1>
          <StatusBadge status={data.status} />
        </div>
        <div className="flex items-center gap-4 text-xs text-gray-400">
          <span>ID: {data.id}</span>
          <span>Created: {formatDate(data.created_at)}</span>
          <span>Updated: {formatDate(data.updated_at)}</span>
        </div>

        {data.status === 'failed' && (
          <p className="mt-4 text-sm text-red-600 bg-red-50 rounded px-3 py-2">
            This run encountered an error. Check the steps below for details.
          </p>
        )}

        {data.status === 'complete' && (
          <div className="mt-4">
            <button
              onClick={() => navigate(`/runs/${data.id}/leads`)}
              className="px-4 py-2 rounded-md font-medium transition-colors bg-indigo-600 hover:bg-indigo-700 text-white text-sm"
            >
              View Leads →
            </button>
          </div>
        )}
      </div>

      <div className="bg-white rounded-lg shadow-sm border border-gray-200 p-6">
        <h2 className="text-sm font-semibold text-gray-700 uppercase tracking-wider mb-4">
          Agent Steps
        </h2>
        <RunStepsTimeline steps={data.steps} />
      </div>
    </div>
  )
}
