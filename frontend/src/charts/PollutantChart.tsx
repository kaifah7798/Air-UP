// Pollutant Bar Chart – comparing pollutant levels
import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip,
  ResponsiveContainer, Cell
} from 'recharts'
import type { PollutantBreakdown } from '../types'

interface Props {
  pollutants: PollutantBreakdown
  height?: number
}

const COLORS = ['#3b82f6', '#14b8a6', '#8b5cf6', '#f59e0b', '#ef4444', '#10b981']

export default function PollutantChart({ pollutants, height = 200 }: Props) {
  const data = [
    { name: 'PM2.5', value: pollutants.pm25, limit: 60,  unit: 'µg/m³' },
    { name: 'PM10',  value: pollutants.pm10, limit: 100, unit: 'µg/m³' },
    { name: 'NO₂',   value: pollutants.no2,  limit: 80,  unit: 'µg/m³' },
    { name: 'SO₂',   value: pollutants.so2,  limit: 80,  unit: 'µg/m³' },
    { name: 'CO',    value: pollutants.co,   limit: 2,   unit: 'mg/m³' },
    { name: 'O₃',    value: pollutants.o3,   limit: 100, unit: 'µg/m³' },
  ].filter(d => d.value != null && d.value > 0)

  const CustomTooltip = ({ active, payload }: any) => {
    if (!active || !payload?.length) return null
    const d = payload[0]?.payload
    return (
      <div className="bg-white border border-gray-100 shadow-lg rounded-xl px-3 py-2 text-xs">
        <div className="font-semibold mb-1">{d.name}</div>
        <div className="font-bold text-blue-600">{d.value?.toFixed(1)} {d.unit}</div>
        <div className="text-gray-400">24h limit: {d.limit} {d.unit}</div>
        {d.value > d.limit && (
          <div className="text-red-500 mt-1">⚠ Exceeds standard</div>
        )}
      </div>
    )
  }

  return (
    <ResponsiveContainer width="100%" height={height}>
      <BarChart data={data} margin={{ top: 5, right: 10, left: -20, bottom: 5 }}>
        <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" vertical={false} />
        <XAxis dataKey="name" tick={{ fontSize: 11, fill: '#6b7280' }} tickLine={false} axisLine={false} />
        <YAxis tick={{ fontSize: 10, fill: '#9ca3af' }} tickLine={false} axisLine={false} />
        <Tooltip content={<CustomTooltip />} cursor={{ fill: 'rgba(59,130,246,0.05)' }} />
        <Bar dataKey="value" radius={[6, 6, 0, 0]} maxBarSize={40}>
          {data.map((entry, i) => (
            <Cell
              key={i}
              fill={entry.value && entry.limit && entry.value > entry.limit ? '#ef4444' : COLORS[i % COLORS.length]}
            />
          ))}
        </Bar>
      </BarChart>
    </ResponsiveContainer>
  )
}
