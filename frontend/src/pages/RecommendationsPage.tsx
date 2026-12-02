// Recommendations / Daily Actions Page
import { useState } from 'react'
import { useQuery } from 'react-query'
import { Heart, Sun, Cloud, Moon, CheckCircle, AlertTriangle } from 'lucide-react'
import { recommendationsApi } from '../services/api'
import { useAppStore } from '../context/store'
import { getAQIConfig } from '../services/utils'

export default function RecommendationsPage() {
  const { selectedCity, preferences } = useAppStore()
  const [completed, setCompleted] = useState<Set<number>>(new Set())

  const { data, isLoading } = useQuery(
    ['recommendations', selectedCity, preferences.age_group],
    () => recommendationsApi.getDaily({
      city: selectedCity,
      age_group: preferences.age_group,
      health_conditions: preferences.health_conditions?.join(','),
      outdoor_frequency: preferences.outdoor_frequency,
    }),
    { staleTime: 300_000 }
  )

  if (isLoading) return (
    <div className="space-y-4 animate-pulse">
      <div className="h-8 bg-gray-100 rounded w-56" />
      {[1,2,3].map(i => <div key={i} className="h-24 bg-gray-100 rounded-2xl" />)}
    </div>
  )

  if (!data) return (
    <div className="text-center py-16 text-gray-400">
      <Heart size={40} className="mx-auto mb-3 opacity-30" />
      <p>Recommendations unavailable. Check backend connection.</p>
    </div>
  )

  const cfg = getAQIConfig(data.aqi_category)
  const morningActions = data.actions.filter(a => a.time_of_day === 'morning')
  const afternoonActions = data.actions.filter(a => a.time_of_day === 'afternoon')
  const eveningActions = data.actions.filter(a => a.time_of_day === 'evening')

  const toggleComplete = (idx: number) =>
    setCompleted(prev => {
      const next = new Set(prev)
      next.has(idx) ? next.delete(idx) : next.add(idx)
      return next
    })

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">My Daily Actions</h1>
        <p className="text-gray-500 text-sm mt-1">
          Personalized for {preferences.age_group} in {selectedCity} · AQI {data.aqi_value} ({data.aqi_category})
        </p>
      </div>

      {/* Summary card */}
      <div className={`card border ${cfg.border} ${cfg.bg}`}>
        <p className="text-gray-800 leading-relaxed mb-4">{data.summary}</p>
        <div className="flex flex-wrap gap-2">
          <span className={`badge ${data.outdoor_safe ? 'bg-emerald-100 text-emerald-700' : 'bg-red-100 text-red-700'}`}>
            {data.outdoor_safe ? '✓ Safe to go outdoors' : '⚠ Limit outdoor time'}
          </span>
          {data.wear_mask && (
            <span className="badge bg-orange-100 text-orange-700">😷 N95 mask recommended</span>
          )}
        </div>
        <p className="text-xs text-gray-400 mt-3">{data.disclaimer}</p>
      </div>

      {/* Action sections */}
      {[
        { label: 'Morning', icon: Sun, color: 'text-amber-500', actions: morningActions, offset: 0 },
        { label: 'Afternoon', icon: Cloud, color: 'text-blue-500', actions: afternoonActions, offset: morningActions.length },
        { label: 'Evening', icon: Moon, color: 'text-indigo-500', actions: eveningActions, offset: morningActions.length + afternoonActions.length },
      ].map(({ label, icon: Icon, color, actions, offset }) => (
        <div key={label} className="card">
          <div className="flex items-center gap-2 mb-4">
            <Icon size={18} className={color} />
            <h3 className="font-semibold text-gray-800">{label}</h3>
            <span className="text-xs text-gray-400 ml-auto">
              {actions.filter((_, i) => completed.has(offset + i)).length}/{actions.length} done
            </span>
          </div>
          <div className="space-y-3">
            {actions.length === 0 ? (
              <p className="text-sm text-gray-400">No specific actions for this time of day.</p>
            ) : actions.map((action, i) => {
              const globalIdx = offset + i
              const done = completed.has(globalIdx)
              return (
                <div
                  key={i}
                  className={`flex items-start gap-3 p-3 rounded-xl transition-all cursor-pointer
                    ${done ? 'bg-emerald-50 opacity-70' : 'bg-gray-50 hover:bg-blue-50'}`}
                  onClick={() => toggleComplete(globalIdx)}
                >
                  <div className={`w-5 h-5 rounded-full border-2 flex items-center justify-center flex-shrink-0 mt-0.5 transition-all ${
                    done ? 'bg-emerald-500 border-emerald-500' : 'border-gray-300'
                  }`}>
                    {done && <CheckCircle size={12} className="text-white" />}
                  </div>
                  <div className="flex-1">
                    <p className={`text-sm ${done ? 'line-through text-gray-400' : 'text-gray-800'}`}>
                      {action.action}
                    </p>
                    {action.rationale && (
                      <p className="text-xs text-gray-400 mt-0.5">{action.rationale}</p>
                    )}
                  </div>
                  <div className={`w-2 h-2 rounded-full flex-shrink-0 mt-2 ${
                    action.priority === 'high' ? 'bg-red-400' :
                    action.priority === 'medium' ? 'bg-amber-400' : 'bg-gray-300'
                  }`} />
                </div>
              )
            })}
          </div>
        </div>
      ))}

      <div className="card border border-blue-100 bg-blue-50">
        <div className="flex items-start gap-3">
          <AlertTriangle size={16} className="text-blue-500 flex-shrink-0 mt-0.5" />
          <div>
            <div className="text-sm font-medium text-blue-800 mb-1">About these recommendations</div>
            <p className="text-xs text-blue-700">
              These are general guidance based on current AQI data and your profile.
              They are not medical advice. Health conditions vary significantly between individuals.
              Always consult a qualified healthcare professional for personal medical decisions.
            </p>
          </div>
        </div>
      </div>
    </div>
  )
}
