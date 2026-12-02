// Forecast & Alerts Page
import { useQuery } from 'react-query'
import { TrendingUp, Bell, AlertTriangle, Info, Shield, CheckCircle } from 'lucide-react'
import { aqiApi, alertsApi } from '../services/api'
import { useAppStore } from '../context/store'
import { getAQIConfig } from '../services/utils'
import ForecastChart from '../charts/ForecastChart'
import { format, parseISO } from 'date-fns'

export default function ForecastAlertsPage() {
  const { selectedCity } = useAppStore()

  const { data: forecast, isLoading: fLoading } = useQuery(
    ['forecast', selectedCity],
    () => aqiApi.getForecast(selectedCity, 72),
    { staleTime: 1_800_000 }
  )

  const { data: alerts, isLoading: aLoading } = useQuery(
    ['alerts', selectedCity],
    () => alertsApi.getAlerts(selectedCity),
    { staleTime: 300_000 }
  )

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold text-gray-900">Forecast & Alerts</h1>

      {/* Active Alerts */}
      <div className="card">
        <div className="flex items-center gap-2 mb-4">
          <Bell size={18} className="text-blue-600" />
          <h3 className="font-semibold text-gray-800">Active Alerts</h3>
          {alerts && alerts.length > 0 && (
            <span className="badge bg-red-100 text-red-700 ml-auto">{alerts.length} active</span>
          )}
        </div>
        {aLoading && <div className="h-16 bg-gray-100 rounded-xl animate-pulse" />}
        {!aLoading && (!alerts || alerts.length === 0) && (
          <div className="flex items-center gap-3 p-4 bg-emerald-50 rounded-xl border border-emerald-200">
            <CheckCircle size={18} className="text-emerald-600" />
            <div>
              <div className="text-sm font-medium text-emerald-800">No active alerts</div>
              <div className="text-xs text-emerald-600">Air quality is within acceptable levels</div>
            </div>
          </div>
        )}
        {alerts && alerts.length > 0 && (
          <div className="space-y-3">
            {alerts.map((alert, i) => (
              <div key={i} className={`p-4 rounded-xl border ${
                alert.severity === 'critical' ? 'bg-red-50 border-red-200' :
                alert.severity === 'warning' ? 'bg-amber-50 border-amber-200' :
                'bg-blue-50 border-blue-200'
              }`}>
                <div className="flex items-start gap-3">
                  <AlertTriangle size={16} className={`flex-shrink-0 mt-0.5 ${
                    alert.severity === 'critical' ? 'text-red-600' :
                    alert.severity === 'warning' ? 'text-amber-600' : 'text-blue-600'
                  }`} />
                  <div className="flex-1">
                    <div className="text-sm font-semibold text-gray-800">{alert.title}</div>
                    <p className="text-xs text-gray-600 mt-1">{alert.message}</p>
                    {alert.aqi_value && (
                      <div className="text-xs text-gray-500 mt-1">AQI: {Math.round(alert.aqi_value)}</div>
                    )}
                  </div>
                  <span className={`badge text-xs ${
                    alert.severity === 'critical' ? 'bg-red-200 text-red-800' :
                    alert.severity === 'warning' ? 'bg-amber-200 text-amber-800' :
                    'bg-blue-200 text-blue-800'
                  }`}>
                    {alert.severity}
                  </span>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Forecast Chart */}
      <div className="card">
        <div className="flex items-center gap-2 mb-2">
          <TrendingUp size={18} className="text-blue-600" />
          <h3 className="font-semibold text-gray-800">72-Hour AQI Forecast</h3>
        </div>
        {forecast && (
          <p className="text-xs text-amber-600 mb-4 flex items-center gap-1">
            <Info size={12} /> {forecast.disclaimer}
          </p>
        )}
        {fLoading && <div className="h-56 bg-gray-100 rounded-xl animate-pulse" />}
        {forecast && <ForecastChart data={forecast.forecast_points} height={280} />}
      </div>

      {/* Forecast detail cards */}
      {forecast && (
        <div className="grid md:grid-cols-3 gap-4">
          {forecast.forecast_points.map(point => {
            const cfg = getAQIConfig(point.predicted_category)
            return (
              <div key={point.horizon_hours} className={`card border ${cfg.border} ${cfg.bg}`}>
                <div className="text-xs text-gray-500 mb-2">
                  {format(parseISO(point.forecast_for), 'EEE, d MMM HH:mm')}
                  <span className="ml-1 text-gray-400">(+{point.horizon_hours}h)</span>
                </div>
                <div className="text-3xl font-bold mb-1" style={{ color: cfg.color }}>
                  {Math.round(point.predicted_aqi)}
                </div>
                <div className={`text-sm font-medium ${cfg.textColor} mb-2`}>
                  {point.predicted_category}
                </div>
                <div className="text-xs text-gray-500 mb-3">
                  Confidence range: {Math.round(point.confidence_low)}–{Math.round(point.confidence_high)}
                </div>
                <p className="text-xs text-gray-600 leading-relaxed mb-3">
                  {point.explanation}
                </p>
                <div className="space-y-1">
                  {point.key_factors.map((f, i) => (
                    <div key={i} className="text-xs text-gray-500 flex items-center gap-1.5">
                      <span className="text-gray-300">•</span> {f}
                    </div>
                  ))}
                </div>
              </div>
            )
          })}
        </div>
      )}

      {/* Alert preferences */}
      <div className="card border border-blue-100">
        <div className="flex items-start gap-3">
          <Shield size={18} className="text-blue-500 flex-shrink-0 mt-0.5" />
          <div>
            <div className="text-sm font-semibold text-gray-800 mb-1">Alert Preferences</div>
            <p className="text-xs text-gray-600">
              Configure your notification preferences in Settings.
              You can receive alerts via email when AQI exceeds your chosen threshold.
            </p>
          </div>
        </div>
      </div>
    </div>
  )
}
