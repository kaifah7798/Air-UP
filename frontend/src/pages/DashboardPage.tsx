// Main Dashboard Page – the core Air-UP experience
import { useQuery } from 'react-query'
import { RefreshCw, AlertTriangle, CheckCircle, TrendingUp, TrendingDown, Minus, Info } from 'lucide-react'
import { aqiApi } from '../services/api'
import { useAppStore } from '../context/store'
import { getAQIConfig } from '../services/utils'
import AQICard from '../components/AQICard'
import AQITrendChart from '../charts/AQITrendChart'
import ForecastChart from '../charts/ForecastChart'
import PollutantChart from '../charts/PollutantChart'

export default function DashboardPage() {
  const { selectedCity, preferences } = useAppStore()

  const { data: dashboard, isLoading, error, refetch } = useQuery(
    ['dashboard', selectedCity, preferences.age_group],
    () => aqiApi.getDashboard({
      city: selectedCity,
      age_group: preferences.age_group,
      health_conditions: preferences.health_conditions?.join(','),
      outdoor_frequency: preferences.outdoor_frequency,
    }),
    { refetchInterval: 300_000 } // refresh every 5 min
  )

  if (isLoading) return <DashboardSkeleton />
  if (error || !dashboard) return <DashboardError onRetry={refetch} />

  const { current_aqi, history, forecast, recommendations, community, meta } = dashboard

  const trendIcon = forecast?.overall_trend === 'improving' ? TrendingDown
    : forecast?.overall_trend === 'deteriorating' ? TrendingUp
    : Minus
  const TrendIcon = trendIcon

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Page header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">{selectedCity} Air Quality</h1>
          <div className="text-sm text-gray-500 mt-0.5">
            {meta?.granite_available
              ? '✓ IBM Granite AI active'
              : 'ℹ AI fallback mode active'}
            {meta?.generated_at && ` · Updated ${new Date(meta.generated_at).toLocaleTimeString()}`}
          </div>
        </div>
        <button
          onClick={() => refetch()}
          className="btn-secondary text-sm flex items-center gap-2 py-2"
        >
          <RefreshCw size={14} />
          Refresh
        </button>
      </div>

      {/* Simulated data banner */}
      {current_aqi?.source?.includes('mock') && (
        <div className="bg-amber-50 border border-amber-200 rounded-xl px-4 py-3 flex items-start gap-3">
          <AlertTriangle size={16} className="text-amber-600 flex-shrink-0 mt-0.5" />
          <div>
            <div className="text-sm font-medium text-amber-800">Demonstration Data</div>
            <div className="text-xs text-amber-700 mt-0.5">
              Live API keys are not configured. The data shown below is simulated for demonstration purposes.
              Configure real API keys in your .env file to see live measurements.
            </div>
          </div>
        </div>
      )}

      {/* Top grid: AQI card + summary */}
      <div className="grid lg:grid-cols-3 gap-6">
        {/* AQI Card */}
        <div className="lg:col-span-1">
          {current_aqi && <AQICard data={current_aqi} />}
        </div>

        {/* AI Summary */}
        <div className="lg:col-span-2 space-y-4">
          {recommendations && (
            <div className={`card border ${getAQIConfig(recommendations.aqi_category).border} ${getAQIConfig(recommendations.aqi_category).bg}`}>
              <div className="text-xs font-semibold text-gray-500 uppercase tracking-wide mb-2">
                AI Health Summary
              </div>
              <p className="text-gray-800 text-sm leading-relaxed mb-4">
                {recommendations.summary}
              </p>
              <div className="flex flex-wrap gap-3">
                <div className={`flex items-center gap-1.5 text-xs font-medium px-3 py-1.5 rounded-full ${
                  recommendations.outdoor_safe
                    ? 'bg-emerald-100 text-emerald-700'
                    : 'bg-red-100 text-red-700'
                }`}>
                  {recommendations.outdoor_safe ? <CheckCircle size={12} /> : <AlertTriangle size={12} />}
                  {recommendations.outdoor_safe ? 'Safe to go outdoors' : 'Limit outdoor time'}
                </div>
                {recommendations.wear_mask && (
                  <div className="flex items-center gap-1.5 text-xs font-medium px-3 py-1.5 rounded-full bg-orange-100 text-orange-700">
                    😷 N95 mask recommended
                  </div>
                )}
                {forecast?.overall_trend && (
                  <div className={`flex items-center gap-1.5 text-xs font-medium px-3 py-1.5 rounded-full ${
                    forecast.overall_trend === 'improving' ? 'bg-emerald-100 text-emerald-700' :
                    forecast.overall_trend === 'deteriorating' ? 'bg-red-100 text-red-700' :
                    'bg-gray-100 text-gray-700'
                  }`}>
                    <TrendIcon size={12} />
                    Trend: {forecast.overall_trend}
                  </div>
                )}
              </div>
              <p className="text-xs text-gray-400 mt-3">{recommendations.disclaimer}</p>
            </div>
          )}

          {/* Daily actions quick view */}
          {recommendations?.actions && (
            <div className="card">
              <div className="text-xs font-semibold text-gray-500 uppercase tracking-wide mb-3">Today's Actions</div>
              <div className="space-y-2">
                {recommendations.actions.slice(0, 3).map((action, i) => (
                  <div key={i} className="flex items-start gap-3">
                    <div className={`w-6 h-6 rounded-full flex items-center justify-center flex-shrink-0 text-xs font-bold mt-0.5 ${
                      action.priority === 'high' ? 'bg-red-100 text-red-700' :
                      action.priority === 'medium' ? 'bg-amber-100 text-amber-700' :
                      'bg-emerald-100 text-emerald-700'
                    }`}>
                      {action.time_of_day === 'morning' ? '☀' : action.time_of_day === 'afternoon' ? '🌤' : '🌙'}
                    </div>
                    <div>
                      <div className="text-xs font-medium text-gray-500 capitalize">{action.time_of_day}</div>
                      <div className="text-sm text-gray-800">{action.action}</div>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      </div>

      {/* Charts row */}
      <div className="grid lg:grid-cols-2 gap-6">
        {/* AQI Trend */}
        <div className="card">
          <div className="flex items-center justify-between mb-4">
            <h3 className="font-semibold text-gray-800">48-Hour AQI Trend</h3>
            <span className="text-xs text-gray-400">NAQI scale (0–500)</span>
          </div>
          {history?.history && history.history.length > 0
            ? <AQITrendChart data={history.history} />
            : <div className="h-56 flex items-center justify-center text-gray-400 text-sm">Historical data unavailable</div>
          }
        </div>

        {/* Pollutants */}
        <div className="card">
          <div className="flex items-center justify-between mb-4">
            <h3 className="font-semibold text-gray-800">Pollutant Levels</h3>
            <span className="text-xs text-gray-400">vs 24h standards</span>
          </div>
          {current_aqi?.pollutants
            ? <PollutantChart pollutants={current_aqi.pollutants} />
            : <div className="h-48 flex items-center justify-center text-gray-400 text-sm">Data unavailable</div>
          }
        </div>
      </div>

      {/* Forecast */}
      {forecast && (
        <div className="card">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h3 className="font-semibold text-gray-800">72-Hour AQI Forecast</h3>
              <p className="text-xs text-gray-400 mt-0.5">
                Model: {forecast.model_name} · {forecast.disclaimer}
              </p>
            </div>
          </div>
          <ForecastChart data={forecast.forecast_points} />

          {/* Forecast details */}
          <div className="grid grid-cols-3 gap-4 mt-4">
            {forecast.forecast_points.map(point => {
              const cfg = getAQIConfig(point.predicted_category)
              return (
                <div key={point.horizon_hours} className={`${cfg.bg} border ${cfg.border} rounded-xl p-3`}>
                  <div className="text-xs text-gray-500 mb-1">+{point.horizon_hours}h forecast</div>
                  <div className="text-xl font-bold" style={{ color: cfg.color }}>
                    {Math.round(point.predicted_aqi)}
                  </div>
                  <div className={`text-xs font-medium ${cfg.textColor}`}>{point.predicted_category}</div>
                  <div className="text-xs text-gray-400 mt-1">
                    Range: {Math.round(point.confidence_low)}–{Math.round(point.confidence_high)}
                  </div>
                  <p className="text-xs text-gray-500 mt-2 leading-relaxed">
                    {point.explanation.slice(0, 100)}...
                  </p>
                </div>
              )
            })}
          </div>
        </div>
      )}

      {/* Community insights preview */}
      {community && (
        <div className="card">
          <h3 className="font-semibold text-gray-800 mb-4">Community Insights</h3>
          <div className="grid md:grid-cols-2 gap-4">
            <div>
              <div className="text-xs font-semibold text-gray-500 uppercase tracking-wide mb-2">Citizen Actions</div>
              <ul className="space-y-1.5">
                {community.recommendations_by_role.citizens?.slice(0, 3).map((r, i) => (
                  <li key={i} className="text-sm text-gray-700 flex items-start gap-2">
                    <span className="text-blue-500 flex-shrink-0 mt-0.5">•</span> {r}
                  </li>
                ))}
              </ul>
            </div>
            <div>
              <div className="text-xs font-semibold text-gray-500 uppercase tracking-wide mb-2">Awareness Campaigns</div>
              <ul className="space-y-1.5">
                {community.awareness_campaigns?.slice(0, 3).map((c, i) => (
                  <li key={i} className="text-sm text-gray-700 flex items-start gap-2">
                    <span className="text-teal-500 flex-shrink-0 mt-0.5">📣</span> {c}
                  </li>
                ))}
              </ul>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}

function DashboardSkeleton() {
  return (
    <div className="space-y-6 animate-pulse">
      <div className="h-8 bg-gray-100 rounded-xl w-48" />
      <div className="grid lg:grid-cols-3 gap-6">
        <div className="h-80 bg-gray-100 rounded-2xl" />
        <div className="lg:col-span-2 space-y-4">
          <div className="h-48 bg-gray-100 rounded-2xl" />
          <div className="h-28 bg-gray-100 rounded-2xl" />
        </div>
      </div>
      <div className="grid lg:grid-cols-2 gap-6">
        <div className="h-56 bg-gray-100 rounded-2xl" />
        <div className="h-56 bg-gray-100 rounded-2xl" />
      </div>
    </div>
  )
}

function DashboardError({ onRetry }: { onRetry: () => void }) {
  return (
    <div className="flex flex-col items-center justify-center min-h-96 text-center">
      <AlertTriangle size={48} className="text-amber-500 mb-4" />
      <h2 className="text-xl font-bold text-gray-900 mb-2">Could not load air quality data</h2>
      <p className="text-gray-500 mb-6 max-w-md">
        The backend service may be unavailable or not configured.
        Make sure the Air-UP backend is running on port 8000.
      </p>
      <button onClick={onRetry} className="btn-primary flex items-center gap-2">
        <RefreshCw size={16} />
        Try Again
      </button>
    </div>
  )
}
