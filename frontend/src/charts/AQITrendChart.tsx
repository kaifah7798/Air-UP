// AQI Trend Chart – 24/48h history line chart using Recharts
import {
  LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip,
  ResponsiveContainer, ReferenceLine
} from 'recharts'
import { format, parseISO } from 'date-fns'
import type { AQIHistoryPoint } from '../types'
import { getAQIConfig } from '../services/utils'

interface Props {
  data: AQIHistoryPoint[]
  height?: number
}

const CustomTooltip = ({ active, payload, label }: any) => {
  if (!active || !payload?.length) return null
  const aqi = payload[0]?.value
  const config = getAQIConfig(payload[0]?.payload?.aqi_category ?? '')
  return (
    <div className="bg-white border border-gray-100 shadow-lg rounded-xl px-3 py-2 text-xs">
      <div className="font-medium text-gray-600 mb-1">{label}</div>
      <div className="font-bold text-lg" style={{ color: config.color }}>{aqi}</div>
      <div className={`text-xs ${config.textColor}`}>{payload[0]?.payload?.aqi_category}</div>
    </div>
  )
}

export default function AQITrendChart({ data, height = 220 }: Props) {
  const chartData = data.map(p => ({
    time: format(parseISO(p.timestamp), 'HH:mm'),
    aqi: Math.round(p.aqi_value),
    aqi_category: p.aqi_category,
    pm25: p.pm25 ? Math.round(p.pm25) : null,
  }))

  return (
    <ResponsiveContainer width="100%" height={height}>
      <LineChart data={chartData} margin={{ top: 5, right: 10, left: -20, bottom: 5 }}>
        <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
        <XAxis
          dataKey="time"
          tick={{ fontSize: 11, fill: '#9ca3af' }}
          tickLine={false}
          axisLine={false}
          interval={Math.floor(chartData.length / 6)}
        />
        <YAxis
          tick={{ fontSize: 11, fill: '#9ca3af' }}
          tickLine={false}
          axisLine={false}
          domain={[0, 'auto']}
        />
        <Tooltip content={<CustomTooltip />} />

        {/* AQI category reference lines */}
        <ReferenceLine y={50}  stroke="#10b981" strokeDasharray="3 3" strokeOpacity={0.5} />
        <ReferenceLine y={100} stroke="#84cc16" strokeDasharray="3 3" strokeOpacity={0.5} />
        <ReferenceLine y={200} stroke="#f59e0b" strokeDasharray="3 3" strokeOpacity={0.5} />
        <ReferenceLine y={300} stroke="#f97316" strokeDasharray="3 3" strokeOpacity={0.5} />
        <ReferenceLine y={400} stroke="#ef4444" strokeDasharray="3 3" strokeOpacity={0.5} />

        <Line
          type="monotone"
          dataKey="aqi"
          stroke="#3b82f6"
          strokeWidth={2}
          dot={false}
          activeDot={{ r: 4, fill: '#3b82f6' }}
        />
      </LineChart>
    </ResponsiveContainer>
  )
}
