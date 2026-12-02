// Reports & Analytics Page
import { useState } from 'react'
import { useQuery } from 'react-query'
import { FileText, Download, BarChart2, Calendar } from 'lucide-react'
import { reportsApi } from '../services/api'
import { useAppStore } from '../context/store'
import CitySelector from '../components/CitySelector'

export default function ReportsPage() {
  const { selectedCity } = useAppStore()
  const [reportCity, setReportCity] = useState(selectedCity)
  const [days, setDays] = useState(7)

  const { data, isLoading, refetch } = useQuery(
    ['report', reportCity, days],
    () => reportsApi.generate(reportCity, days),
    { enabled: false }
  )

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">Reports & Analytics</h1>
        <p className="text-sm text-gray-500 mt-1">Generate air quality reports for download and sharing</p>
      </div>

      {/* Report generator */}
      <div className="card">
        <h3 className="font-semibold text-gray-800 mb-4">Generate Report</h3>
        <div className="grid md:grid-cols-3 gap-4">
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">City</label>
            <CitySelector value={reportCity} onChange={setReportCity} />
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">Period</label>
            <select value={days} onChange={e => setDays(Number(e.target.value))} className="input">
              <option value={7}>Last 7 days</option>
              <option value={14}>Last 14 days</option>
              <option value={30}>Last 30 days</option>
            </select>
          </div>
          <div className="flex items-end">
            <button onClick={() => refetch()} disabled={isLoading} className="btn-primary w-full flex items-center justify-center gap-2">
              <BarChart2 size={16} />
              {isLoading ? 'Generating...' : 'Generate'}
            </button>
          </div>
        </div>
      </div>

      {/* Report output */}
      {data && (
        <div className="space-y-4 animate-fade-in">
          <div className="card">
            <div className="flex items-center justify-between mb-4">
              <div>
                <h3 className="font-semibold text-gray-800">Air Quality Report – {data.city}</h3>
                <div className="text-xs text-gray-500 mt-0.5">
                  {data.period_days}-day period · Generated {new Date(data.generated_at).toLocaleString()}
                </div>
              </div>
              <button className="btn-secondary text-sm flex items-center gap-2 py-2">
                <Download size={14} />
                Download PDF
              </button>
            </div>
            <p className="text-sm text-gray-700 leading-relaxed mb-4">{data.summary}</p>
          </div>

          {data.sections?.statistics && (
            <div className="card">
              <h4 className="font-semibold text-gray-800 mb-3">Statistics</h4>
              <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                {Object.entries(data.sections.statistics).map(([key, val]) => (
                  <div key={key} className="bg-gray-50 rounded-xl p-3 text-center">
                    <div className="text-lg font-bold text-gray-800">{String(val)}</div>
                    <div className="text-xs text-gray-500 capitalize">{key.replace('_', ' ')}</div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {data.sections?.community_actions && (
            <div className="card">
              <h4 className="font-semibold text-gray-800 mb-3">Recommended Community Actions</h4>
              <ul className="space-y-2">
                {data.sections.community_actions.map((action: string, i: number) => (
                  <li key={i} className="text-sm text-gray-700 flex items-start gap-2">
                    <span className="text-blue-500">•</span> {action}
                  </li>
                ))}
              </ul>
            </div>
          )}

          {data.sections?.policy_references && (
            <div className="card">
              <h4 className="font-semibold text-gray-800 mb-3">Policy References</h4>
              <div className="space-y-2">
                {data.sections.policy_references.map((ref: any, i: number) => (
                  <div key={i} className="text-sm text-gray-700">
                    <a href={ref.url} target="_blank" rel="noopener noreferrer"
                       className="text-blue-600 hover:underline font-medium">
                      {ref.title}
                    </a>
                    <span className="text-gray-400 text-xs ml-2">— {ref.source} ({ref.year})</span>
                  </div>
                ))}
              </div>
            </div>
          )}

          {data.sections?.disclaimer && (
            <div className="text-xs text-gray-400 p-4 bg-gray-50 rounded-xl">
              {data.sections.disclaimer}
            </div>
          )}
        </div>
      )}

      {!data && !isLoading && (
        <div className="text-center py-16 text-gray-400">
          <FileText size={40} className="mx-auto mb-3 opacity-30" />
          <p>Select a city and period, then click Generate.</p>
        </div>
      )}
    </div>
  )
}
