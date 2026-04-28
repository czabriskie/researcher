import { useNavigate } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { listRuns } from '../lib/api'
import RunCard from '../components/RunCard'
import LoadingSpinner from '../components/LoadingSpinner'

export default function DashboardPage() {
  const navigate = useNavigate()

  const { data: runs, isLoading, isError } = useQuery({
    queryKey: ['runs'],
    queryFn: listRuns,
    refetchInterval: 10_000,
  })

  return (
    <div>
      <div className="flex items-center justify-between mb-6">
        <h1 className="text-2xl font-bold text-gray-900">Runs</h1>
        <button
          onClick={() => navigate('/runs/new')}
          className="px-4 py-2 rounded-md font-medium transition-colors bg-indigo-600 hover:bg-indigo-700 text-white text-sm"
        >
          + New Run
        </button>
      </div>

      {isLoading && <LoadingSpinner />}

      {isError && (
        <p className="text-red-600 text-sm">Failed to load runs. Please refresh.</p>
      )}

      {runs && runs.length === 0 && (
        <div className="text-center py-16">
          <p className="text-gray-500 mb-4">No runs yet. Start discovering leads!</p>
          <button
            onClick={() => navigate('/runs/new')}
            className="px-4 py-2 rounded-md font-medium transition-colors bg-indigo-600 hover:bg-indigo-700 text-white text-sm"
          >
            Start your first run
          </button>
        </div>
      )}

      {runs && runs.length > 0 && (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {runs.map((run) => (
            <RunCard key={run.id} run={run} />
          ))}
        </div>
      )}
    </div>
  )
}
