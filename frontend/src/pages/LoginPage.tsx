// Login / Register Page
import { useState } from 'react'
import { useNavigate, Link } from 'react-router-dom'
import { Wind, Eye, EyeOff } from 'lucide-react'
import { authApi } from '../services/api'
import { useAppStore } from '../context/store'
import toast from 'react-hot-toast'

export default function LoginPage() {
  const [mode, setMode] = useState<'login' | 'register'>('login')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [name, setName] = useState('')
  const [showPass, setShowPass] = useState(false)
  const [loading, setLoading] = useState(false)
  const { setToken, setUser } = useAppStore()
  const navigate = useNavigate()

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setLoading(true)
    try {
      if (mode === 'register') {
        const data = await authApi.register(email, password, name)
        setToken(data.access_token)
        toast.success('Account created! Welcome to Air-UP.')
        navigate('/onboarding')
      } else {
        const data = await authApi.login(email, password)
        setToken(data.access_token)
        toast.success('Welcome back!')
        navigate('/app/dashboard')
      }
    } catch (err: any) {
      toast.error(err.response?.data?.detail ?? 'Authentication failed. Please try again.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 to-teal-50 flex items-center justify-center p-6">
      <div className="bg-white rounded-2xl shadow-card-hover w-full max-w-md p-8">
        {/* Logo */}
        <div className="flex items-center gap-3 mb-8 justify-center">
          <div className="w-10 h-10 bg-gradient-to-br from-blue-600 to-teal-500 rounded-xl flex items-center justify-center">
            <Wind size={20} className="text-white" />
          </div>
          <div>
            <div className="font-bold text-xl text-gray-900">Air-UP</div>
            <div className="text-xs text-gray-400">The Daily Air Quality Action Agent</div>
          </div>
        </div>

        {/* Tab toggle */}
        <div className="flex bg-gray-100 rounded-xl p-1 mb-6">
          {(['login', 'register'] as const).map(m => (
            <button
              key={m}
              onClick={() => setMode(m)}
              className={`flex-1 py-2 text-sm font-medium rounded-lg transition-all ${
                mode === m ? 'bg-white shadow-sm text-gray-900' : 'text-gray-500 hover:text-gray-700'
              }`}
            >
              {m === 'login' ? 'Sign In' : 'Create Account'}
            </button>
          ))}
        </div>

        <form onSubmit={handleSubmit} className="space-y-4">
          {mode === 'register' && (
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">Display Name</label>
              <input
                type="text" value={name} onChange={e => setName(e.target.value)}
                className="input" placeholder="Your name" autoFocus
              />
            </div>
          )}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">Email</label>
            <input
              type="email" value={email} onChange={e => setEmail(e.target.value)}
              className="input" placeholder="you@example.com" required
              autoFocus={mode === 'login'}
            />
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">Password</label>
            <div className="relative">
              <input
                type={showPass ? 'text' : 'password'}
                value={password} onChange={e => setPassword(e.target.value)}
                className="input pr-10" placeholder="••••••••" required minLength={8}
              />
              <button
                type="button"
                onClick={() => setShowPass(!showPass)}
                className="absolute right-3 top-1/2 -translate-y-1/2 text-gray-400 hover:text-gray-600"
              >
                {showPass ? <EyeOff size={16} /> : <Eye size={16} />}
              </button>
            </div>
          </div>

          <button type="submit" disabled={loading} className="btn-primary w-full py-3 mt-2">
            {loading ? 'Please wait...' : mode === 'login' ? 'Sign In' : 'Create Account'}
          </button>
        </form>

        <div className="mt-6 text-center">
          <Link to="/demo/dashboard" className="text-sm text-blue-600 hover:text-blue-700 font-medium">
            Try demo without signing in →
          </Link>
        </div>

        <p className="text-xs text-gray-400 mt-4 text-center">
          By signing in you agree to our terms. Health data is handled with care.
        </p>
      </div>
    </div>
  )
}
