// AQI Card component – displays current AQI with color coding
import { Wind, Clock, MapPin, AlertTriangle, CheckCircle } from 'lucide-react'
import { getAQIConfig, formatAgo } from '../services/utils'
import type { AQICurrentData } from '../types'
import AQIGauge from '../charts/AQIGauge'

interface Props {
  data: AQICurrentData
  compact?: boolean
}

export default function AQICard({ data, compact }: Props) {
  const config = getAQIConfig(data.aqi_category)

  return (
    <div className={`card ${config.bg} border ${config.border} animate-fade-in`}>
      {/* Header */}
      <div className="flex items-start justify-between mb-4">
        <div>
          <div className="flex items-center gap-2 mb-1">
            <MapPin size={14} className="text-gray-500" />
            <span className="text-sm font-medium text-gray-700">{data.city}</span>
          </div>
          <div className={`text-xs font-medium px-2 py-0.5 rounded-full inline-block ${config.bg} ${config.textColor} border ${config.border}`}>
            {data.aqi_category} · {data.aqi_standard}
          </div>
        </div>
        <div className="flex items-center gap-1.5 text-xs text-gray-500">
          <Clock size={12} />
          {formatAgo(data.timestamp)}
          {data.is_fresh
            ? <CheckCircle size={12} className="text-emerald-500" />
            : <AlertTriangle size={12} className="text-amber-500" />
          }
        </div>
      </div>

      {/* Gauge */}
      {!compact && (
        <div className="flex justify-center my-2">
          <AQIGauge aqi={data.aqi_value} category={data.aqi_category} size={200} />
        </div>
      )}

      {compact && (
        <div className="flex items-center gap-4 my-3">
          <div className="text-5xl font-bold" style={{ color: config.color }}>
            {Math.round(data.aqi_value)}
          </div>
          <div>
            <div className="text-lg font-semibold" style={{ color: config.color }}>
              {data.aqi_category}
            </div>
            <div className="text-xs text-gray-500">on {data.aqi_standard} scale</div>
          </div>
        </div>
      )}

      {/* Pollutants */}
      <div className="grid grid-cols-3 gap-2 mt-3">
        {[
          ['PM2.5', data.pollutants.pm25, 'µg/m³'],
          ['PM10',  data.pollutants.pm10,  'µg/m³'],
          ['NO₂',   data.pollutants.no2,   'µg/m³'],
          ['SO₂',   data.pollutants.so2,   'µg/m³'],
          ['CO',    data.pollutants.co,    'mg/m³'],
          ['O₃',    data.pollutants.o3,    'µg/m³'],
        ].filter(([, v]) => v != null).map(([label, value, unit]) => (
          <div key={label as string} className="bg-white bg-opacity-70 rounded-xl p-2 text-center">
            <div className="text-xs text-gray-500 font-medium">{label}</div>
            <div className="text-sm font-bold text-gray-800">{(value as number).toFixed(1)}</div>
            <div className="text-xs text-gray-400">{unit}</div>
          </div>
        ))}
      </div>

      {/* Source & disclaimer */}
      <div className="mt-3 pt-3 border-t border-gray-100">
        <div className="text-xs text-gray-400">
          Source: {data.source}
          {data.measurement_type !== 'measured' && (
            <span className="ml-2 text-amber-600">({data.measurement_type})</span>
          )}
        </div>
        {data.source.includes('mock') && (
          <div className="text-xs text-amber-600 mt-1 flex items-center gap-1">
            <AlertTriangle size={11} />
            {data.disclaimer}
          </div>
        )}
      </div>
    </div>
  )
}
