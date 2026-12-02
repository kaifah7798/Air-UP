// AQI utility helpers
import type { AQICategory } from '../types'

export const AQI_CONFIG: Record<string, {
  color: string; bg: string; border: string; textColor: string; label: string; range: string
}> = {
  'Good':          { color: '#10b981', bg: 'bg-emerald-50',  border: 'border-emerald-200', textColor: 'text-emerald-700', label: 'Good',          range: '0–50' },
  'Satisfactory':  { color: '#84cc16', bg: 'bg-lime-50',     border: 'border-lime-200',    textColor: 'text-lime-700',    label: 'Satisfactory',  range: '51–100' },
  'Moderate':      { color: '#f59e0b', bg: 'bg-amber-50',    border: 'border-amber-200',   textColor: 'text-amber-700',   label: 'Moderate',      range: '101–200' },
  'Poor':          { color: '#f97316', bg: 'bg-orange-50',   border: 'border-orange-200',  textColor: 'text-orange-700',  label: 'Poor',          range: '201–300' },
  'Very Poor':     { color: '#ef4444', bg: 'bg-red-50',      border: 'border-red-200',     textColor: 'text-red-700',     label: 'Very Poor',     range: '301–400' },
  'Severe':        { color: '#7c3aed', bg: 'bg-purple-50',   border: 'border-purple-200',  textColor: 'text-purple-700',  label: 'Severe',        range: '401+' },
}

export function getAQIConfig(category: string) {
  return AQI_CONFIG[category] ?? AQI_CONFIG['Moderate']
}

export function getAQIPercent(aqi: number): number {
  return Math.min(100, (aqi / 500) * 100)
}

export function formatAgo(timestamp: string): string {
  const diff = Date.now() - new Date(timestamp).getTime()
  const mins = Math.floor(diff / 60000)
  if (mins < 1) return 'just now'
  if (mins < 60) return `${mins}m ago`
  const hrs = Math.floor(mins / 60)
  if (hrs < 24) return `${hrs}h ago`
  return `${Math.floor(hrs / 24)}d ago`
}

export function pollutantLabel(key: string): string {
  const labels: Record<string, string> = {
    pm25: 'PM2.5', pm10: 'PM10', no2: 'NO₂', so2: 'SO₂', co: 'CO', o3: 'O₃', nh3: 'NH₃'
  }
  return labels[key] ?? key.toUpperCase()
}

export function pollutantUnit(key: string): string {
  if (key === 'co') return 'mg/m³'
  return 'µg/m³'
}

export const INDIAN_CITIES = [
  'Delhi', 'Mumbai', 'Bengaluru', 'Chennai', 'Kolkata',
  'Hyderabad', 'Pune', 'Ahmedabad', 'Jaipur', 'Lucknow',
  'Kanpur', 'Nagpur', 'Indore', 'Bhopal', 'Patna',
  'Vadodara', 'Surat', 'Coimbatore', 'Visakhapatnam', 'Agra',
]
