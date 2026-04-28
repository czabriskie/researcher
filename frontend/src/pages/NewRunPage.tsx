import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { createRun } from '../lib/api'

export default function NewRunPage() {
  const navigate = useNavigate()
  const [taskDescription, setTaskDescription] = useState('')
  const [maxLeads, setMaxLeads] = useState(50)
  const [states, setStates] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState<string | null>(null)

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault()
    setError(null)
    setSubmitting(true)
    try {
      const config: Record<string, unknown> = { max_leads: maxLeads }
      if (states.trim()) {
        config.states = states
          .split(',')
          .map((s) => s.trim().toUpperCase())
          .filter(Boolean)
      }
      const run = await createRun({ task_description: taskDescription, config })
      navigate(`/runs/${run.id}`)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unexpected error')
      setSubmitting(false)
    }
  }

  return (
    <div className="max-w-2xl">
      <h1 className="text-2xl font-bold text-gray-900 mb-6">New Research Run</h1>

      <form onSubmit={(e) => void handleSubmit(e)} className="space-y-6">
        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1">
            What leads are you looking for?
          </label>
          <textarea
            required
            rows={4}
            value={taskDescription}
            onChange={(e) => setTaskDescription(e.target.value)}
            placeholder="Find banks and lenders offering high-interest equipment loans for semis, trailers, and heavy construction machinery in the Southeast US"
            className="w-full rounded-md border border-gray-300 px-3 py-2 text-sm text-gray-900 placeholder-gray-400 focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-transparent"
          />
        </div>

        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1">
            Max leads to discover
          </label>
          <input
            type="number"
            min={1}
            max={500}
            value={maxLeads}
            onChange={(e) => setMaxLeads(Number(e.target.value))}
            className="w-32 rounded-md border border-gray-300 px-3 py-2 text-sm text-gray-900 focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-transparent"
          />
        </div>

        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1">
            States (optional, comma-separated)
          </label>
          <input
            type="text"
            value={states}
            onChange={(e) => setStates(e.target.value)}
            placeholder="GA, FL, AL, TN"
            className="w-full rounded-md border border-gray-300 px-3 py-2 text-sm text-gray-900 placeholder-gray-400 focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-transparent"
          />
        </div>

        {error && (
          <p className="text-sm text-red-600 bg-red-50 rounded px-3 py-2">{error}</p>
        )}

        <div className="flex items-center gap-3">
          <button
            type="submit"
            disabled={submitting}
            className="px-4 py-2 rounded-md font-medium transition-colors bg-indigo-600 hover:bg-indigo-700 text-white text-sm disabled:opacity-50 disabled:cursor-not-allowed"
          >
            {submitting ? 'Starting…' : 'Start Research Run'}
          </button>
          <button
            type="button"
            onClick={() => navigate('/dashboard')}
            className="px-4 py-2 rounded-md font-medium transition-colors bg-white hover:bg-gray-50 text-gray-700 border border-gray-300 text-sm"
          >
            Cancel
          </button>
        </div>
      </form>
    </div>
  )
}
