// AQI Gauge – SVG arc gauge showing current AQI value
import { getAQIConfig } from '../services/utils'

interface Props {
  aqi: number
  category: string
  size?: number
}

export default function AQIGauge({ aqi, category, size = 200 }: Props) {
  const config = getAQIConfig(category)
  const radius = 80
  const cx = size / 2
  const cy = size / 2 + 10
  const circumference = Math.PI * radius  // semicircle

  // Map AQI 0–500 to 0–180 degrees
  const angle = Math.min(180, (aqi / 500) * 180)
  const arcLength = (angle / 180) * circumference
  const offset = circumference - arcLength

  // Background arc segments
  const segments = [
    { from: 0, to: 36, color: '#10b981' },   // Good (0-50)
    { from: 36, to: 72, color: '#84cc16' },  // Satisfactory (51-100)
    { from: 72, to: 108, color: '#f59e0b' }, // Moderate (101-200)
    { from: 108, to: 126, color: '#f97316' },// Poor (201-300)
    { from: 126, to: 144, color: '#ef4444' },// Very Poor (301-400)
    { from: 144, to: 180, color: '#7c3aed' },// Severe (401+)
  ]

  const polarToCartesian = (angleDeg: number) => {
    const rad = ((angleDeg + 180) * Math.PI) / 180
    return {
      x: cx + radius * Math.cos(rad),
      y: cy + radius * Math.sin(rad),
    }
  }

  const describeArc = (startAngle: number, endAngle: number, r: number) => {
    const start = polarToCartesian2(startAngle, cx, cy, r)
    const end = polarToCartesian2(endAngle, cx, cy, r)
    const largeArc = endAngle - startAngle <= 180 ? '0' : '1'
    return `M ${start.x} ${start.y} A ${r} ${r} 0 ${largeArc} 1 ${end.x} ${end.y}`
  }

  function polarToCartesian2(angleDeg: number, cx: number, cy: number, r: number) {
    const rad = ((angleDeg - 90) * Math.PI) / 180
    return { x: cx + r * Math.cos(rad), y: cy + r * Math.sin(rad) }
  }

  return (
    <div className="flex flex-col items-center">
      <svg width={size} height={size * 0.65} viewBox={`0 0 ${size} ${size * 0.65}`}>
        {/* Background track */}
        <path
          d={`M ${cx - radius} ${cy} A ${radius} ${radius} 0 0 1 ${cx + radius} ${cy}`}
          fill="none"
          stroke="#f3f4f6"
          strokeWidth="16"
          strokeLinecap="round"
        />

        {/* Value arc */}
        <path
          d={`M ${cx - radius} ${cy} A ${radius} ${radius} 0 0 1 ${cx + radius} ${cy}`}
          fill="none"
          stroke={config.color}
          strokeWidth="16"
          strokeLinecap="round"
          strokeDasharray={circumference}
          strokeDashoffset={offset}
          className="aqi-gauge-arc"
          style={{ transformOrigin: `${cx}px ${cy}px`, transform: 'none' }}
        />

        {/* AQI value */}
        <text x={cx} y={cy - 10} textAnchor="middle" fontSize="36" fontWeight="700" fill={config.color}>
          {Math.round(aqi)}
        </text>
        <text x={cx} y={cy + 12} textAnchor="middle" fontSize="13" fill="#6b7280" fontWeight="500">
          {category}
        </text>
        <text x={cx} y={cy + 28} textAnchor="middle" fontSize="10" fill="#9ca3af">
          NAQI
        </text>

        {/* Scale labels */}
        <text x={cx - radius - 8} y={cy + 8} textAnchor="end" fontSize="10" fill="#9ca3af">0</text>
        <text x={cx + radius + 8} y={cy + 8} textAnchor="start" fontSize="10" fill="#9ca3af">500</text>
      </svg>
    </div>
  )
}
