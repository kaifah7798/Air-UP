// User Onboarding Page
import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { Wind, ChevronRight, ChevronLeft, CheckCircle } from 'lucide-react'
import { useAppStore } from '../context/store'
import { INDIAN_CITIES } from '../services/utils'
import toast from 'react-hot-toast'

const STEPS = ['Location', 'Profile', 'Health', 'Done']

const AGE_GROUPS = [
  { value: 'child',  label: 'Child (under 12)' },
  { value: 'teen',   label: 'Teen (12–17)' },
  { value: 'adult',  label: 'Adult (18–59)' },
  { value: 'senior', label: 'Senior (60+)' },
]

const FREQUENCIES = [
  { value: 'never',    label: 'Rarely / Never' },
  { value: 'sometimes',label: 'Sometimes (a few times a week)' },
  { value: 'daily',    label: 'Daily (outdoor worker / athlete)' },
]

const HEALTH_CONDITIONS = [
  { value: 'asthma',         label: 'Asthma' },
  { value: 'copd',           label: 'COPD' },
  { value: 'heart_disease',  label: 'Heart Disease' },
  { value: 'respiratory',    label: 'Other Respiratory Condition' },
  { value: 'diabetes',       label: 'Diabetes' },
  { value: 'pregnancy',      label: 'Pregnancy' },
]

export default function OnboardingPage() {
  const [step, setStep] = useState(0)
  const { setPreferences, setSelectedCity } = useAppStore()
  const navigate = useNavigate()

  const [city, setCity] = useState('Delhi')
  const [ageGroup, setAgeGroup] = useState('adult')
  const [language, setLanguage] = useState('en')
  const [outdoorFreq, setOutdoorFreq] = useState('sometimes')
  const [conditions, setConditions] = useState<string[]>([])

  const toggleCondition = (val: string) =>
    setConditions(prev => prev.includes(val) ? prev.filter(c => c !== val) : [...prev, val])

  const finish = () => {
    setPreferences({
      city, age_group: ageGroup, language,
      outdoor_frequency: outdoorFreq, health_conditions: conditions,
    })
    setSelectedCity(city)
    toast.success('Profile saved! Personalized recommendations are ready.')
    navigate('/app/dashboard')
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 to-teal-50 flex items-center justify-center p-6">
      <div className="bg-white rounded-2xl shadow-card-hover w-full max-w-lg p-8">
        {/* Header */}
        <div className="flex items-center gap-3 mb-8">
          <div className="w-9 h-9 bg-gradient-to-br from-blue-600 to-teal-500 rounded-xl flex items-center justify-center">
            <Wind size={18} className="text-white" />
          </div>
          <div>
            <div className="font-bold text-gray-900">Set up your Air-UP profile</div>
            <div className="text-xs text-gray-400">Step {step + 1} of {STEPS.length}</div>
          </div>
        </div>

        {/* Progress bar */}
        <div className="flex gap-1 mb-8">
          {STEPS.map((s, i) => (
            <div key={s} className={`h-1.5 flex-1 rounded-full transition-all ${i <= step ? 'bg-blue-600' : 'bg-gray-100'}`} />
          ))}
        </div>

        {/* Step 0: Location */}
        {step === 0 && (
          <div>
            <h2 className="text-xl font-bold text-gray-900 mb-2">Where are you located?</h2>
            <p className="text-sm text-gray-500 mb-6">We'll use this to fetch local air quality data.</p>
            <label className="block text-sm font-medium text-gray-700 mb-2">Select your city</label>
            <select value={city} onChange={e => setCity(e.target.value)} className="input mb-3">
              {INDIAN_CITIES.map(c => <option key={c} value={c}>{c}</option>)}
            </select>
            <label className="block text-sm font-medium text-gray-700 mb-2 mt-4">Preferred language</label>
            <select value={language} onChange={e => setLanguage(e.target.value)} className="input">
              <option value="en">English</option>
              <option value="hi">हिंदी (Hindi)</option>
              <option value="ta">தமிழ் (Tamil)</option>
              <option value="te">తెలుగు (Telugu)</option>
            </select>
          </div>
        )}

        {/* Step 1: Profile */}
        {step === 1 && (
          <div>
            <h2 className="text-xl font-bold text-gray-900 mb-2">About you</h2>
            <p className="text-sm text-gray-500 mb-6">Help us personalize health recommendations.</p>
            <label className="block text-sm font-medium text-gray-700 mb-3">Age group</label>
            <div className="space-y-2">
              {AGE_GROUPS.map(ag => (
                <button
                  key={ag.value}
                  onClick={() => setAgeGroup(ag.value)}
                  className={`w-full text-left px-4 py-3 rounded-xl border transition-all ${
                    ageGroup === ag.value
                      ? 'border-blue-500 bg-blue-50 text-blue-700'
                      : 'border-gray-200 hover:border-gray-300 text-gray-700'
                  }`}
                >
                  {ag.label}
                </button>
              ))}
            </div>
            <label className="block text-sm font-medium text-gray-700 mb-3 mt-5">Outdoor activity frequency</label>
            <div className="space-y-2">
              {FREQUENCIES.map(f => (
                <button
                  key={f.value}
                  onClick={() => setOutdoorFreq(f.value)}
                  className={`w-full text-left px-4 py-3 rounded-xl border transition-all ${
                    outdoorFreq === f.value
                      ? 'border-blue-500 bg-blue-50 text-blue-700'
                      : 'border-gray-200 hover:border-gray-300 text-gray-700'
                  }`}
                >
                  {f.label}
                </button>
              ))}
            </div>
          </div>
        )}

        {/* Step 2: Health conditions (optional) */}
        {step === 2 && (
          <div>
            <h2 className="text-xl font-bold text-gray-900 mb-2">Health sensitivities (optional)</h2>
            <p className="text-sm text-gray-500 mb-6">
              Select any that apply. This information stays on your device and helps us give you relevant advice.
              You can skip this step.
            </p>
            <div className="space-y-2">
              {HEALTH_CONDITIONS.map(c => (
                <button
                  key={c.value}
                  onClick={() => toggleCondition(c.value)}
                  className={`w-full flex items-center justify-between px-4 py-3 rounded-xl border transition-all ${
                    conditions.includes(c.value)
                      ? 'border-blue-500 bg-blue-50 text-blue-700'
                      : 'border-gray-200 hover:border-gray-300 text-gray-700'
                  }`}
                >
                  {c.label}
                  {conditions.includes(c.value) && <CheckCircle size={16} className="text-blue-600" />}
                </button>
              ))}
            </div>
            <p className="text-xs text-gray-400 mt-4">
              ⚠ Air-UP provides general guidance only. Always consult a doctor for medical decisions.
            </p>
          </div>
        )}

        {/* Step 3: Done */}
        {step === 3 && (
          <div className="text-center">
            <div className="w-16 h-16 bg-emerald-100 rounded-full flex items-center justify-center mx-auto mb-4">
              <CheckCircle size={32} className="text-emerald-600" />
            </div>
            <h2 className="text-xl font-bold text-gray-900 mb-2">You're all set!</h2>
            <p className="text-sm text-gray-500 mb-6">
              Your Air-UP profile is ready. We'll give you personalized air quality recommendations
              for <strong>{city}</strong> as a <strong>{ageGroup}</strong>.
            </p>
            <div className="bg-blue-50 rounded-xl p-4 text-left space-y-2 text-sm text-gray-700">
              <div>📍 City: <strong>{city}</strong></div>
              <div>👤 Age group: <strong>{ageGroup}</strong></div>
              <div>🏃 Outdoor frequency: <strong>{outdoorFreq}</strong></div>
              {conditions.length > 0 && (
                <div>🏥 Health conditions: <strong>{conditions.join(', ')}</strong></div>
              )}
            </div>
          </div>
        )}

        {/* Navigation */}
        <div className="flex gap-3 mt-8">
          {step > 0 && step < 3 && (
            <button onClick={() => setStep(s => s - 1)} className="btn-secondary flex items-center gap-2">
              <ChevronLeft size={16} /> Back
            </button>
          )}
          {step < 2 && (
            <button onClick={() => setStep(s => s + 1)} className="btn-primary flex-1 flex items-center justify-center gap-2">
              Continue <ChevronRight size={16} />
            </button>
          )}
          {step === 2 && (
            <button onClick={() => setStep(3)} className="btn-primary flex-1 flex items-center justify-center gap-2">
              Continue <ChevronRight size={16} />
            </button>
          )}
          {step === 3 && (
            <button onClick={finish} className="btn-primary flex-1 flex items-center justify-center gap-2">
              Go to Dashboard <ChevronRight size={16} />
            </button>
          )}
        </div>
      </div>
    </div>
  )
}
