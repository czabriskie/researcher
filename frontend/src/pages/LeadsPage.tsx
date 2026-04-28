import { useParams, useNavigate } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { getLeads } from '../lib/api'
import LeadsTable from '../components/LeadsTable'
import LoadingSpinner from '../components/LoadingSpinner'
import { exportToCsv } from '../lib/utils'

export default function LeadsPage() {
  const { runId } = useParams<{ runId: string }>()
  const navigate = useNavigate()

  const { data: leads, isLoading, isError } = useQuery({
    queryKey: ['leads', runId],
    queryFn: () => getLeads(runId!),
    enabled: !!runId,
  })

  return (
    <div>
      <div className="flex items-center gap-3 mb-4">
        <button
          onClick={() => navigate(`/runs/${runId}`)}
          className="text-sm text-indigo-600 hover:underline"
        >
          ← Run Details
        </button>
      </div>

      <div className="flex items-center justify-between mb-6">
        <h1 className="text-2xl font-bold text-gray-900">
          {leads ? `${leads.length} lead${leads.length !== 1 ? 's' : ''} found` : 'Leads'}
        </h1>
        {leads && leads.length > 0 && (
          <button
            onClick={() => exportToCsv(leads, `leads-${runId}.csv`)}
            className="px-4 py-2 rounded-md font-medium transition-colors bg-white hover:bg-gray-50 text-gray-700 border border-gray-300 text-sm"
          >
            Export CSV
          </button>
        )}
      </div>

      {isLoading && <LoadingSpinner />}

      {isError && (
        <p className="text-red-600 text-sm">Failed to load leads. Please refresh.</p>
      )}

      {leads && <LeadsTable leads={leads} />}
    </div>
  )
}
