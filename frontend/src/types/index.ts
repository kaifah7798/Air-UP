// Core TypeScript types for the Air-UP application

export interface PollutantBreakdown {
  pm25?: number
  pm10?: number
  no2?: number
  so2?: number
  co?: number
  o3?: number
  nh3?: number
}

export interface StationInfo {
  station_id: string
  name?: string
  latitude?: number
  longitude?: number
  source: string
}

export interface AQICurrentData {
  aqi_value: number
  aqi_category: AQICategory
  aqi_standard: string
  city: string
  latitude?: number
  longitude?: number
  pollutants: PollutantBreakdown
  station?: StationInfo
  measurement_type: 'measured' | 'calculated' | 'estimated'
  timestamp: string
  data_age_minutes: number
  is_fresh: boolean
  source: string
  disclaimer: string
}

export interface AQIHistoryPoint {
  timestamp: string
  aqi_value: number
  aqi_category: string
  pm25?: number
  pm10?: number
}

export interface AQIHistory {
  city: string
  history: AQIHistoryPoint[]
  period_hours: number
}

export interface ForecastPoint {
  forecast_for: string
  horizon_hours: number
  predicted_aqi: number
  predicted_category: string
  confidence_low: number
  confidence_high: number
  key_factors: string[]
  explanation: string
}

export interface ForecastData {
  city: string
  generated_at: string
  model_name: string
  forecast_points: ForecastPoint[]
  overall_trend: 'improving' | 'stable' | 'deteriorating'
  disclaimer: string
}

export interface DailyAction {
  time_of_day: 'morning' | 'afternoon' | 'evening'
  action: string
  priority: 'high' | 'medium' | 'low'
  rationale?: string
}

export interface DailyRecommendations {
  city: string
  aqi_value: number
  aqi_category: string
  age_group: string
  health_conditions: string[]
  summary: string
  actions: DailyAction[]
  outdoor_safe: boolean
  wear_mask: boolean
  generated_at: string
  disclaimer: string
}

export interface CommunityRecommendations {
  city: string
  aqi_category: string
  recommendations_by_role: Record<string, string[]>
  awareness_campaigns: string[]
  hotspots: Array<{ name: string; city: string; type: string; note: string }>
  generated_at: string
}

export interface Alert {
  id?: string
  alert_type: string
  severity: 'info' | 'warning' | 'critical'
  title: string
  message: string
  city: string
  aqi_value?: number
  source?: string
  is_read?: boolean
  created_at: string
}

export interface ChatMessage {
  role: 'user' | 'assistant'
  content: string
  sources?: Array<{ title: string; source_name: string; url?: string; published_date?: string }>
  created_at: string
}

export interface ChatResponse {
  session_id: string
  answer: string
  sources: Array<{ title: string; source_name: string; url?: string; published_date?: string }>
  aqi_context?: number
  generated_at: string
  model: string
}

export interface DashboardData {
  current_aqi?: AQICurrentData
  history?: AQIHistory
  forecast?: ForecastData
  recommendations?: DailyRecommendations
  community?: CommunityRecommendations
  meta?: {
    orchestrator_version: string
    agents_used: string[]
    granite_available: boolean
    generated_at: string
  }
  error?: string
}

export interface UserPreferences {
  city?: string
  latitude?: number
  longitude?: number
  age_group?: string
  language?: string
  outdoor_frequency?: string
  health_conditions?: string[]
  notify_email?: boolean
  notify_push?: boolean
  aqi_alert_threshold?: number
}

export type AQICategory =
  | 'Good'
  | 'Satisfactory'
  | 'Moderate'
  | 'Poor'
  | 'Very Poor'
  | 'Severe'

export interface NearbyStation {
  station: StationInfo
  aqi_value?: number
  aqi_category?: string
  distance_km: number
  timestamp?: string
}
