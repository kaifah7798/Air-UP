// Community Insights Page
import { useQuery } from 'react-query'
import { Users, Megaphone, Building2, Landmark, GraduationCap, TreePine, MapPin } from 'lucide-react'
import { recommendationsApi } from '../services/api'
import { useAppStore } from '../context/store'
import { getAQIConfig } from '../services/utils'

const ROLE_CONFIG = [
  { key: 'citizens',    label: 'Citizens',        icon: Users,        color: 'text-blue-600',   bg: 'bg-blue-50' },
  { key: 'schools',     label: 'Schools',         icon: GraduationCap,color: 'text-teal-600',   bg: 'bg-teal-50' },
  { key: 'businesses',  label: 'Businesses',      icon: Building2,    color: 'text-purple-600', bg: 'bg-purple-50' },
  { key: 'municipal',   label: 'Municipal',        icon: Landmark,     color: 'text-amber-600',  bg: 'bg-amber-50' },
  { key: 'policymakers',label: 'Policymakers',    icon: Landmark,     color: 'text-red-600',    bg: 'bg-red-50' },
]

export default function CommunityPage() {
  const { selectedCity } = useAppStore()

  const { data, isLoading } = useQuery(
    ['community', selectedCity],
    () => recommendationsApi.getCommunity(selectedCity),
    { staleTime: 3_600_000 }
  )

  if (isLoading) return (
    <div className="space-y-4 animate-pulse">
      {[1,2,3].map(i => <div key={i} className="h-32 bg-gray-100 rounded-2xl" />)}
    </div>
  )

  if (!data) return (
    <div className="text-center py-16 text-gray-400">
      <Users size={40} className="mx-auto mb-3 opacity-30" />
      <p>Community data unavailable.</p>
    </div>
  )

  const cfg = getAQIConfig(data.aqi_category)

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">Community Insights</h1>
        <p className="text-sm text-gray-500 mt-1">
          {selectedCity} · Current AQI category: <span className={`font-medium ${cfg.textColor}`}>{data.aqi_category}</span>
        </p>
      </div>

      {/* Awareness campaigns */}
      <div className="card">
        <div className="flex items-center gap-2 mb-4">
          <Megaphone size={18} className="text-blue-600" />
          <h3 className="font-semibold text-gray-800">Awareness Campaigns</h3>
        </div>
        <div className="space-y-3">
          {data.awareness_campaigns.map((campaign, i) => (
            <div key={i} className="flex items-start gap-3 bg-blue-50 rounded-xl p-3 border border-blue-100">
              <span className="text-blue-500 text-lg flex-shrink-0">📢</span>
              <p className="text-sm text-gray-700">{campaign}</p>
            </div>
          ))}
        </div>
      </div>

      {/* Recommendations by role */}
      <div className="grid md:grid-cols-2 gap-5">
        {ROLE_CONFIG.map(({ key, label, icon: Icon, color, bg }) => {
          const recs = data.recommendations_by_role[key] ?? []
          return (
            <div key={key} className="card">
              <div className="flex items-center gap-2 mb-4">
                <div className={`w-8 h-8 ${bg} rounded-lg flex items-center justify-center`}>
                  <Icon size={16} className={color} />
                </div>
                <h3 className="font-semibold text-gray-800">{label}</h3>
              </div>
              {recs.length === 0 ? (
                <p className="text-sm text-gray-400">No specific recommendations.</p>
              ) : (
                <ul className="space-y-2">
                  {recs.map((rec, i) => (
                    <li key={i} className="text-sm text-gray-700 flex items-start gap-2">
                      <span className={`${color} flex-shrink-0 mt-0.5`}>•</span>
                      <span>{rec}</span>
                    </li>
                  ))}
                </ul>
              )}
            </div>
          )
        })}
      </div>

      {/* Pollution hotspots */}
      {data.hotspots && data.hotspots.length > 0 && (
        <div className="card">
          <div className="flex items-center gap-2 mb-4">
            <MapPin size={18} className="text-red-500" />
            <h3 className="font-semibold text-gray-800">Identified Pollution Areas</h3>
          </div>
          <div className="grid md:grid-cols-2 gap-3">
            {data.hotspots.map((spot, i) => (
              <div key={i} className="bg-orange-50 border border-orange-200 rounded-xl p-3">
                <div className="font-medium text-sm text-gray-800">{spot.name}</div>
                <div className="text-xs text-gray-500 mt-1">{spot.note}</div>
              </div>
            ))}
          </div>
          <p className="text-xs text-gray-400 mt-3">
            ⚠ Hotspot identification is based on historical monitoring data.
            Attribution to specific pollution sources requires detailed scientific investigation.
          </p>
        </div>
      )}

      {/* Green space CTA */}
      <div className="bg-gradient-to-r from-emerald-50 to-teal-50 border border-emerald-200 rounded-2xl p-5">
        <div className="flex items-start gap-3">
          <TreePine size={20} className="text-emerald-600 flex-shrink-0 mt-0.5" />
          <div>
            <div className="font-semibold text-emerald-800 mb-1">Plant Trees, Breathe Better</div>
            <p className="text-sm text-emerald-700">
              Urban tree planting can help reduce local temperatures and intercept some particulate matter.
              Contact your municipal corporation to participate in city greening initiatives.
            </p>
          </div>
        </div>
      </div>
    </div>
  )
}
