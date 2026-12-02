// Settings Page
import { useState } from 'react'
import { Settings, Bell, User, Shield, Info, Save } from 'lucide-react'
import { useAppStore } from '../context/store'
import { INDIAN_CITIES } from '../services/utils'
import toast from 'react-hot-toast'

const HEALTH_CONDITIONS = [
  { value: 'asthma',         label: 'Asthma' },
  { value: 'copd',           label: 'COPD' },
  { value: 'heart_disease',  label: 'Heart Disease' },
  { value: 'respiratory',    label: 'Other Respiratory Condition' },
  { value: 'diabetes',       label: 'Diabetes' },
  { value: 'pregnancy',      label: 'Pregnancy' },
]

export default function SettingsPage() {
  const { preferences, setPreferences, selectedCity, setSelectedCity } = useAppStore()
  const [city, setCity] = useState(preferences.city ?? selectedCity)
  const [ageGroup, setAgeGroup] = useState(preferences.age_group ?? 'adult')
  const [outdoorFreq, setOutdoorFreq] = useState(preferences.outdoor_frequency ?? 'sometimes')
  const [conditions, setConditions] = useState<string[]>(preferences.health_conditions ?? [])
  const [threshold, setThreshold] = useState(preferences.aqi_alert_threshold ?? 150)
  const [notifyEmail, setNotifyEmail] = useState(preferences.notify_email ?? false)

  const toggleCondition = (val: string) =>
    setConditions(prev => prev.includes(val) ? prev.filter(c => c !== val) : [...prev, val])

  const save = () => {
    setPreferences({
      city, age_group: ageGroup, outdoor_frequency: outdoorFreq,
      health_conditions: conditions, aqi_alert_threshold: threshold,
      notify_email: notifyEmail,
    })
    setSelectedCity(city)
    toast.success('Settings saved!')
  }

  return (
    <div className="max-w-2xl space-y-6">
      <h1 className="text-2xl font-bold text-gray-900">Settings</h1>

      {/* Location */}
      <div className="card">
        <div className="flex items-center gap-2 mb-4">
          <User size={18} className="text-blue-600" />
          <h3 className="font-semibold text-gray-800">Location & Profile</h3>
        </div>
        <div className="space-y-4">
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">City</label>
            <select value={city} onChange={e => setCity(e.target.value)} className="input">
              {INDIAN_CITIES.map(c => <option key={c} value={c}>{c}</option>)}
            </select>
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">Age Group</label>
            <select value={ageGroup} onChange={e => setAgeGroup(e.target.value)} className="input">
              <option value="child">Child (under 12)</option>
              <option value="teen">Teen (12–17)</option>
              <option value="adult">Adult (18–59)</option>
              <option value="senior">Senior (60+)</option>
            </select>
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">Outdoor Activity Frequency</label>
            <select value={outdoorFreq} onChange={e => setOutdoorFreq(e.target.value)} className="input">
              <option value="never">Rarely / Never</option>
              <option value="sometimes">Sometimes</option>
              <option value="daily">Daily (outdoor worker / athlete)</option>
            </select>
          </div>
        </div>
      </div>

      {/* Health conditions */}
      <div className="card">
        <div className="flex items-center gap-2 mb-2">
          <Shield size={18} className="text-teal-600" />
          <h3 className="font-semibold text-gray-800">Health Sensitivities (Optional)</h3>
        </div>
        <p className="text-xs text-gray-500 mb-4">
          Stored locally only. Helps provide more relevant recommendations.
        </p>
        <div className="grid grid-cols-2 gap-2">
          {HEALTH_CONDITIONS.map(c => (
            <button
              key={c.value}
              onClick={() => toggleCondition(c.value)}
              className={`text-left px-3 py-2.5 rounded-xl border text-sm transition-all ${
                conditions.includes(c.value)
                  ? 'border-blue-500 bg-blue-50 text-blue-700'
                  : 'border-gray-200 hover:border-gray-300 text-gray-600'
              }`}
            >
              {c.label}
            </button>
          ))}
        </div>
      </div>

      {/* Alerts */}
      <div className="card">
        <div className="flex items-center gap-2 mb-4">
          <Bell size={18} className="text-amber-500" />
          <h3 className="font-semibold text-gray-800">Alert Preferences</h3>
        </div>
        <div className="space-y-4">
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              AQI Alert Threshold: <span className="font-bold text-blue-600">{threshold}</span>
            </label>
            <input
              type="range" min={50} max={400} step={10}
              value={threshold} onChange={e => setThreshold(Number(e.target.value))}
              className="w-full accent-blue-600"
            />
            <div className="flex justify-between text-xs text-gray-400 mt-1">
              <span>50 (Satisfactory)</span>
              <span>200 (Moderate)</span>
              <span>400 (Severe)</span>
            </div>
          </div>
          <div className="flex items-center justify-between">
            <div>
              <div className="text-sm font-medium text-gray-700">Email notifications</div>
              <div className="text-xs text-gray-400">Requires email configured in backend</div>
            </div>
            <button
              onClick={() => setNotifyEmail(!notifyEmail)}
              className={`w-11 h-6 rounded-full transition-colors ${notifyEmail ? 'bg-blue-600' : 'bg-gray-200'}`}
            >
              <div className={`w-5 h-5 bg-white rounded-full shadow transition-transform mx-0.5 ${notifyEmail ? 'translate-x-5' : ''}`} />
            </button>
          </div>
        </div>
      </div>

      {/* About */}
      <div className="card border border-blue-50 bg-blue-50">
        <div className="flex items-start gap-3">
          <Info size={16} className="text-blue-500 flex-shrink-0 mt-0.5" />
          <div>
            <div className="text-sm font-medium text-blue-800 mb-1">About Air-UP</div>
            <p className="text-xs text-blue-700 leading-relaxed">
              Air-UP is powered by IBM Granite via IBM watsonx.ai. Air quality data is sourced from
              government monitoring stations (CPCB), OpenAQ, WAQI, and IQAir.
              Health recommendations are based on WHO and CPCB guidelines and are for general guidance only.
              Always consult a healthcare professional for personal medical advice.
            </p>
            <div className="text-xs text-blue-500 mt-2">Version 1.0.0 · Built with IBM Bob</div>
          </div>
        </div>
      </div>

      <button onClick={save} className="btn-primary flex items-center gap-2">
        <Save size={16} />
        Save Settings
      </button>
    </div>
  )
}
