// API service layer – all backend calls go through here
import axios from 'axios'
import type {
  AQICurrentData, AQIHistory, ForecastData,
  DailyRecommendations, CommunityRecommendations,
  DashboardData, Alert, ChatResponse, UserPreferences,
} from '../types'

const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL ?? '/api',
  timeout: 15_000,
  headers: { 'Content-Type': 'application/json' },
})

// Request interceptor – attach JWT if present
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('airup_token')
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})

// Response interceptor – handle auth errors
api.interceptors.response.use(
  (res) => res,
  (err) => {
    if (err.response?.status === 401) {
      localStorage.removeItem('airup_token')
    }
    return Promise.reject(err)
  },
)

// ─── AQI ─────────────────────────────────────────────────────────────────────

export const aqiApi = {
  getCurrent: (city: string, lat?: number, lon?: number) =>
    api.get<AQICurrentData>('/aqi/current', { params: { city, lat, lon } }).then(r => r.data),

  getHistory: (city: string, hours = 48) =>
    api.get<AQIHistory>('/aqi/history', { params: { city, hours } }).then(r => r.data),

  getForecast: (city: string, hours = 72) =>
    api.get<ForecastData>('/aqi/forecast', { params: { city, hours } }).then(r => r.data),

  getDashboard: (params: {
    city: string; lat?: number; lon?: number
    age_group?: string; health_conditions?: string; outdoor_frequency?: string
  }) => api.get<DashboardData>('/aqi/dashboard', { params }).then(r => r.data),
}

// ─── Recommendations ──────────────────────────────────────────────────────────

export const recommendationsApi = {
  getDaily: (params: {
    city: string; age_group?: string; health_conditions?: string; outdoor_frequency?: string
  }) => api.get<DailyRecommendations>('/recommendations/daily', { params }).then(r => r.data),

  getCommunity: (city: string) =>
    api.get<CommunityRecommendations>('/recommendations/community', { params: { city } }).then(r => r.data),
}

// ─── Alerts ───────────────────────────────────────────────────────────────────

export const alertsApi = {
  getAlerts: (city: string) =>
    api.get<Alert[]>('/alerts', { params: { city } }).then(r => r.data),

  updatePreferences: (prefs: { aqi_alert_threshold: number; notify_email: boolean; notify_push: boolean }) =>
    api.post('/alerts/preferences', prefs).then(r => r.data),
}

// ─── Chat ─────────────────────────────────────────────────────────────────────

export const chatApi = {
  sendMessage: (payload: { message: string; session_id?: string; city?: string }) =>
    api.post<ChatResponse>('/chat', payload).then(r => r.data),
}

// ─── Reports ─────────────────────────────────────────────────────────────────

export const reportsApi = {
  generate: (city: string, period_days = 7, report_type = 'summary') =>
    api.get('/reports', { params: { city, period_days, report_type } }).then(r => r.data),
}

// ─── Auth ─────────────────────────────────────────────────────────────────────

export const authApi = {
  register: (email: string, password: string, display_name?: string) =>
    api.post('/auth/register', { email, password, display_name }).then(r => r.data),

  login: (email: string, password: string) => {
    const form = new FormData()
    form.append('username', email)
    form.append('password', password)
    return api.post('/auth/login', form, {
      headers: { 'Content-Type': 'application/x-www-form-urlencoded' }
    }).then(r => r.data)
  },

  getMe: () => api.get('/auth/me').then(r => r.data),

  updatePreferences: (prefs: UserPreferences) =>
    api.put('/auth/preferences', prefs).then(r => r.data),

  getPreferences: () => api.get('/auth/preferences').then(r => r.data),
}

export default api
