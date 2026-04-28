import type { AgentStep } from '../types'
import StatusBadge from './StatusBadge'
import { statusColor } from '../lib/utils'

interface RunStepsTimelineProps {
  steps: AgentStep[]
}

const dotColor: Record<string, string> = {
  gray: 'bg-gray-400',
  blue: 'bg-blue-500',
  green: 'bg-green-500',
  red: 'bg-red-500',
  yellow: 'bg-yellow-400',
}

export default function RunStepsTimeline({ steps }: RunStepsTimelineProps) {
  if (steps.length === 0) {
    return <p className="text-sm text-gray-500">No steps recorded yet.</p>
  }

  return (
    <ol className="relative border-l border-gray-200 ml-3 space-y-6">
      {steps.map((step) => {
        const color = statusColor(step.status)
        return (
          <li key={step.id} className="ml-6">
            <span
              className={`absolute -left-[9px] flex h-4 w-4 items-center justify-center rounded-full ring-4 ring-white ${dotColor[color]}`}
            />
            <div className="flex items-center gap-2 mb-1">
              <span className="text-sm font-medium text-gray-800">{step.step_name}</span>
              <StatusBadge status={step.status} />
              {step.status === 'complete' && (
                <svg
                  className="h-4 w-4 text-green-500"
                  fill="none"
                  viewBox="0 0 24 24"
                  stroke="currentColor"
                  strokeWidth={2}
                >
                  <path strokeLinecap="round" strokeLinejoin="round" d="M5 13l4 4L19 7" />
                </svg>
              )}
            </div>
            {step.error_message && (
              <p className="text-xs text-red-600 bg-red-50 rounded px-2 py-1 mt-1">
                {step.error_message}
              </p>
            )}
          </li>
        )
      })}
    </ol>
  )
}
