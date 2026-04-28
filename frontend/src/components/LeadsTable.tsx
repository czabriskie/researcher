import { useState } from 'react'
import type { LeadCandidate } from '../types'

interface LeadsTableProps {
  leads: LeadCandidate[]
}

function scoreClass(score: number | null): string {
  if (score === null) return 'text-gray-400'
  if (score >= 70) return 'text-green-600 font-semibold'
  if (score >= 40) return 'text-yellow-600 font-semibold'
  return 'text-red-600 font-semibold'
}

export default function LeadsTable({ leads }: LeadsTableProps) {
  const [sortAsc, setSortAsc] = useState(false)
  const [expandedId, setExpandedId] = useState<string | null>(null)

  const sorted = [...leads].sort((a, b) => {
    const aScore = a.score ?? -1
    const bScore = b.score ?? -1
    return sortAsc ? aScore - bScore : bScore - aScore
  })

  return (
    <div className="overflow-x-auto rounded-lg border border-gray-200 shadow-sm">
      <table className="min-w-full divide-y divide-gray-200 text-sm">
        <thead className="bg-gray-50">
          <tr>
            <th className="px-4 py-3 text-left font-medium text-gray-500 uppercase tracking-wider">
              Company
            </th>
            <th className="px-4 py-3 text-left font-medium text-gray-500 uppercase tracking-wider">
              Website
            </th>
            <th className="px-4 py-3 text-left font-medium text-gray-500 uppercase tracking-wider">
              State
            </th>
            <th className="px-4 py-3 text-left font-medium text-gray-500 uppercase tracking-wider">
              Equipment Types
            </th>
            <th
              className="px-4 py-3 text-left font-medium text-gray-500 uppercase tracking-wider cursor-pointer select-none hover:text-gray-700"
              onClick={() => setSortAsc((v) => !v)}
            >
              Score {sortAsc ? '↑' : '↓'}
            </th>
            <th className="px-4 py-3 text-left font-medium text-gray-500 uppercase tracking-wider">
              Confidence
            </th>
            <th className="px-4 py-3 text-left font-medium text-gray-500 uppercase tracking-wider">
              Actions
            </th>
          </tr>
        </thead>
        <tbody className="bg-white divide-y divide-gray-100">
          {sorted.map((lead) => (
            <>
              <tr key={lead.id} className="hover:bg-gray-50 transition-colors">
                <td className="px-4 py-3 font-medium text-gray-900">{lead.company_name}</td>
                <td className="px-4 py-3">
                  {lead.website ? (
                    <a
                      href={lead.website}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="text-indigo-600 hover:underline truncate max-w-[150px] block"
                    >
                      {lead.website.replace(/^https?:\/\//, '')}
                    </a>
                  ) : (
                    <span className="text-gray-400">—</span>
                  )}
                </td>
                <td className="px-4 py-3 text-gray-600">{lead.state ?? '—'}</td>
                <td className="px-4 py-3 text-gray-600">
                  {lead.equipment_types.length > 0 ? lead.equipment_types.join(', ') : '—'}
                </td>
                <td className={`px-4 py-3 ${scoreClass(lead.score)}`}>
                  {lead.score !== null ? `${lead.score}%` : '—'}
                </td>
                <td className="px-4 py-3 text-gray-600">
                  {lead.confidence !== null ? `${Math.round(lead.confidence * 100)}%` : '—'}
                </td>
                <td className="px-4 py-3">
                  <button
                    onClick={() => setExpandedId(expandedId === lead.id ? null : lead.id)}
                    className="px-3 py-1 rounded-md font-medium transition-colors bg-white hover:bg-gray-50 text-gray-700 border border-gray-300 text-xs"
                  >
                    {expandedId === lead.id ? 'Hide' : 'View'}
                  </button>
                </td>
              </tr>
              {expandedId === lead.id && (
                <tr key={`${lead.id}-detail`} className="bg-indigo-50">
                  <td colSpan={7} className="px-4 py-3 text-sm text-gray-700">
                    <div className="grid grid-cols-2 gap-4">
                      {lead.reasoning && (
                        <div>
                          <p className="font-medium text-gray-500 mb-1">Reasoning</p>
                          <p>{lead.reasoning}</p>
                        </div>
                      )}
                      {lead.signals && Object.keys(lead.signals).length > 0 && (
                        <div>
                          <p className="font-medium text-gray-500 mb-1">Signals</p>
                          <ul className="space-y-0.5">
                            {Object.entries(lead.signals).map(([key, val]) => (
                              <li key={key} className="flex items-center gap-1.5">
                                <span
                                  className={val ? 'text-green-500' : 'text-red-400'}
                                >
                                  {val ? '✓' : '✗'}
                                </span>
                                <span className="capitalize">{key.replace(/_/g, ' ')}</span>
                              </li>
                            ))}
                          </ul>
                        </div>
                      )}
                    </div>
                  </td>
                </tr>
              )}
            </>
          ))}
        </tbody>
      </table>
      {sorted.length === 0 && (
        <p className="text-center text-gray-500 py-8">No leads found.</p>
      )}
    </div>
  )
}
