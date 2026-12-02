// Landing Page – marketing page for Air-UP
import { Link } from 'react-router-dom'
import { Wind, Shield, TrendingUp, Users, MessageCircle, ChevronRight, MapPin } from 'lucide-react'

const FEATURES = [
  { icon: Wind,          title: 'Real-Time AQI',          desc: 'Live air quality data from government monitoring stations and trusted providers.' },
  { icon: Shield,        title: 'Health Advisory',        desc: 'Personalized recommendations powered by IBM Granite based on your age and health profile.' },
  { icon: TrendingUp,    title: '72-Hour Forecast',       desc: 'AI-powered air quality predictions with confidence ranges and weather correlations.' },
  { icon: Users,         title: 'Community Insights',     desc: 'Neighborhood comparisons, awareness campaigns, and community action plans.' },
  { icon: MessageCircle, title: 'AI Chat Assistant',      desc: 'Ask anything about air quality. Get grounded answers with citations.' },
  { icon: MapPin,        title: 'Interactive Map',        desc: 'Visualize monitoring stations, hotspots, and AQI across your city.' },
]

const CITIES = ['Delhi', 'Mumbai', 'Bengaluru', 'Chennai', 'Kolkata']

export default function LandingPage() {
  return (
    <div className="min-h-screen bg-white">
      {/* Nav */}
      <nav className="border-b border-gray-100 px-6 py-4 flex items-center justify-between max-w-7xl mx-auto">
        <div className="flex items-center gap-2.5">
          <div className="w-9 h-9 bg-gradient-to-br from-blue-600 to-teal-500 rounded-xl flex items-center justify-center">
            <Wind size={18} className="text-white" />
          </div>
          <div>
            <span className="font-bold text-xl text-gray-900">Air-UP</span>
            <span className="text-xs text-gray-400 block leading-none">by IBM Granite</span>
          </div>
        </div>
        <div className="flex items-center gap-3">
          <Link to="/login" className="btn-secondary text-sm py-2">Sign In</Link>
          <Link to="/demo/dashboard" className="btn-primary text-sm py-2">Try Demo</Link>
        </div>
      </nav>

      {/* Hero */}
      <section className="max-w-5xl mx-auto px-6 py-24 text-center">
        <div className="inline-flex items-center gap-2 bg-blue-50 text-blue-700 text-xs font-medium px-3 py-1.5 rounded-full mb-6">
          <span className="w-1.5 h-1.5 bg-blue-500 rounded-full animate-pulse" />
          Powered by IBM Granite · IBM Cloud
        </div>

        <h1 className="text-5xl md:text-6xl font-bold text-gray-900 leading-tight mb-6">
          Don't Just Know Your Air.<br />
          <span className="bg-gradient-to-r from-blue-600 to-teal-500 bg-clip-text text-transparent">
            Act on It.
          </span>
        </h1>

        <p className="text-xl text-gray-500 max-w-2xl mx-auto mb-10 leading-relaxed">
          Air-UP transforms complex air quality measurements into simple,
          personalized, and actionable daily recommendations — powered by
          IBM Granite AI and real-time data.
        </p>

        <div className="flex flex-col sm:flex-row gap-4 justify-center mb-16">
          <Link to="/demo/dashboard" className="btn-primary py-3.5 px-8 text-base flex items-center gap-2 justify-center">
            Launch Demo
            <ChevronRight size={18} />
          </Link>
          <Link to="/onboarding" className="btn-outline py-3.5 px-8 text-base">
            Get Started Free
          </Link>
        </div>

        {/* City pills */}
        <div className="flex flex-wrap gap-2 justify-center">
          {CITIES.map(city => (
            <Link
              key={city}
              to={`/demo/dashboard?city=${city}`}
              className="bg-gray-50 hover:bg-blue-50 hover:text-blue-700 text-gray-600 text-sm px-4 py-2 rounded-full border border-gray-200 hover:border-blue-200 transition-all flex items-center gap-1.5"
            >
              <MapPin size={12} />
              {city}
            </Link>
          ))}
        </div>
      </section>

      {/* AQI Scale */}
      <section className="bg-gray-50 py-10">
        <div className="max-w-5xl mx-auto px-6">
          <h2 className="text-center text-sm font-semibold text-gray-500 uppercase tracking-wide mb-6">
            India National AQI Scale (NAQI)
          </h2>
          <div className="flex flex-wrap justify-center gap-3">
            {[
              ['Good', '0–50', '#10b981'],
              ['Satisfactory', '51–100', '#84cc16'],
              ['Moderate', '101–200', '#f59e0b'],
              ['Poor', '201–300', '#f97316'],
              ['Very Poor', '301–400', '#ef4444'],
              ['Severe', '401+', '#7c3aed'],
            ].map(([label, range, color]) => (
              <div
                key={label}
                className="flex items-center gap-2 bg-white px-4 py-2.5 rounded-xl border border-gray-100 shadow-sm"
              >
                <div className="w-3 h-3 rounded-full flex-shrink-0" style={{ backgroundColor: color }} />
                <div>
                  <div className="text-sm font-semibold text-gray-800">{label}</div>
                  <div className="text-xs text-gray-400">AQI {range}</div>
                </div>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Features */}
      <section className="max-w-5xl mx-auto px-6 py-20">
        <h2 className="text-3xl font-bold text-gray-900 text-center mb-3">
          Everything you need to breathe better
        </h2>
        <p className="text-gray-500 text-center mb-12">
          A complete air quality intelligence platform for citizens, schools, and communities.
        </p>
        <div className="grid md:grid-cols-3 gap-6">
          {FEATURES.map(({ icon: Icon, title, desc }) => (
            <div key={title} className="card-hover">
              <div className="w-10 h-10 bg-blue-50 rounded-xl flex items-center justify-center mb-4">
                <Icon size={20} className="text-blue-600" />
              </div>
              <h3 className="font-semibold text-gray-900 mb-2">{title}</h3>
              <p className="text-sm text-gray-500 leading-relaxed">{desc}</p>
            </div>
          ))}
        </div>
      </section>

      {/* CTA */}
      <section className="bg-gradient-to-r from-blue-600 to-teal-600 py-16 px-6">
        <div className="max-w-2xl mx-auto text-center">
          <h2 className="text-3xl font-bold text-white mb-4">
            Start protecting your health today
          </h2>
          <p className="text-blue-100 mb-8">
            Join thousands of citizens using Air-UP to make informed daily decisions about outdoor activities,
            commutes, and community health.
          </p>
          <Link to="/demo/dashboard" className="bg-white text-blue-700 hover:bg-blue-50 font-semibold px-8 py-3.5 rounded-xl transition-colors inline-flex items-center gap-2">
            Try the Demo
            <ChevronRight size={18} />
          </Link>
        </div>
      </section>

      {/* Footer */}
      <footer className="border-t border-gray-100 py-8 text-center text-sm text-gray-400">
        <p>Air-UP © 2026 · Built with IBM Bob · Powered by IBM Granite & IBM Cloud</p>
        <p className="mt-2 text-xs text-gray-300">
          Air quality data sourced from government monitoring stations and third-party providers.
          Not for medical diagnosis. Always consult a healthcare professional for health decisions.
        </p>
      </footer>
    </div>
  )
}
