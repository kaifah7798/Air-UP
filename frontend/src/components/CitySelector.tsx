// CitySelector dropdown component
import { INDIAN_CITIES } from '../services/utils'

interface Props {
  value: string
  onChange: (city: string) => void
  className?: string
}

export default function CitySelector({ value, onChange, className = '' }: Props) {
  return (
    <select
      value={value}
      onChange={(e) => onChange(e.target.value)}
      className={`input text-sm py-2 ${className}`}
      aria-label="Select city"
    >
      {INDIAN_CITIES.map(city => (
        <option key={city} value={city}>{city}</option>
      ))}
    </select>
  )
}
