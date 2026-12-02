// Forecast Chart – 72h area chart with confidence bands
import {
  AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip,
  ResponsiveContainer, ReferenceLine
} from 'recharts'
import { format, parseISO } from 'date-fns'
import type { ForecastPoint } from '../types'
import { getAQIConfig } from '../services/utils'

interface Props {
  data: ForecastPoint[]
  height?: number
}

export default function ForecastChart({ data, height = 240 }: Props) {
  const chartData = data.map(p => ({
    label: `+${p.horizon_hours}h`,
    aqi: Math.round(p.predicted_aqi),
    low: Math.round(p.confidence_low),
    high: Math.round(p.confidence_high),
    category: p.predicted_category,
    forecast_for: format(parseISO(p.forecast_for), 'EEE HH:mm'),
  }))

  const CustomTooltip = ({ active, payload }: any) => {
    if (!active || !payload?.length) return null
    const d = payload[0]?.payload
    if (!d) return null
    const cfg = getAQIConfig(d.category)
    return (
      <div className="bg-white border border-gray-100 shadow-lg rounded-xl px-3 py-2 text-xs">
        <div className="font-medium text-gray-500 mb-1">{d.forecast_for}</div>
        <div className="font-bold text-base" style={{ color: cfg.color }}>{d.aqi}</div>
        <div className={cfg.textColor}>{d.category}</div>
        <div className="text-gray-400 mt-1">Range: {d.low}–{d.high}</div>
        <div className="text-amber-500 text-xs mt-1">Prediction — not measured</div>
      </div>
    )
  }

  return (
    <ResponsiveContainer width="100%" height={height}>
      <AreaChart data={chartData} margin={{ top: 10, right: 10, left: -20, bottom: 5 }}>
        <defs>
          <linearGradient id="aqiGradient" x1="0" y1="0" x2="0" y2="1">
            <stop offset="5%"  stopColor="#3b82f6" stopOpacity={0.3} />
            <stop offset="95%" stopColor="#3b82f6" stopOpacity={0.02} />
          </linearGradient>
        </defs>
        <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
        <XAxis dataKey="label" tick={{ fontSize: 11, fill: '#9ca3af' }} tickLine={false} axisLine={false} />
        <YAxis tick={{ fontSize: 11, fill: '#9ca3af' }} tickLine={false} axisLine={false} domain={[0, 'auto']} />
        <Tooltip content={<CustomTooltip />} />
        <ReferenceLine y={100} stroke="#f59e0b" strokeDasharray="4 4" strokeOpacity={0.4} />
        <ReferenceLine y={200} stroke="#f97316" strokeDasharray="4 4" strokeOpacity={0.4} />
        <ReferenceLine y={300} stroke="#ef4444" strokeDasharray="4 4" strokeOpacity={0.4} />
        <Area type="monotone" dataKey="high" stroke="transparent" fill="url(#aqiGradient)" />
        <Area type="monotone" dataKey="aqi"  stroke="#3b82f6" strokeWidth={2} fill="url(#aqiGradient)" dot={{ r: 4, fill: '#3b82f6' }} />
        <Area type="monotone" dataKey="low"  stroke="transparent" fill="white" />
      </AreaChart>
    </ResponsiveContainer>
  )
}
