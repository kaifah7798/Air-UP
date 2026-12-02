import { Outlet, NavLink, useLocation } from 'react-router-dom'
import { useState } from 'react'
import {
  LayoutDashboard, Map, Heart, TrendingUp, Users,
  MessageCircle, FileText, Settings, Wind, Bell,
  Menu, X, ChevronRight, LogOut
} from 'lucide-react'
import { useAppStore } from '../context/store'
import CitySelector from '../components/CitySelector'
import ChatWidget from '../components/ChatWidget'

const NAV_ITEMS = [
  { to: 'dashboard',       label: 'Dashboard',         icon: LayoutDashboard },
  { to: 'map',             label: 'Air Quality Map',   icon: Map },
  { to: 'recommendations', label: 'Daily Actions',     icon: Heart },
  { to: 'forecast',        label: 'Forecast & Alerts', icon: TrendingUp },
  { to: 'community',       label: 'Community',         icon: Users },
  { to: 'chat',            label: 'AI Assistant',      icon: MessageCircle },
  { to: 'reports',         label: 'Reports',           icon: FileText },
  { to: 'settings',        label: 'Settings',          icon: Settings },
]

interface MainLayoutProps {
  demo?: boolean
}

export default function MainLayout({ demo }: MainLayoutProps) {
  const { sidebarOpen, setSidebarOpen, selectedCity, setSelectedCity, logout, user } = useAppStore()
  const [chatOpen, setChatOpen] = useState(false)
  const base = demo ? '/demo' : '/app'

  return (
    <div className="flex h-screen bg-gray-50 overflow-hidden">
      {/* Sidebar */}
      <aside className={`
        flex flex-col bg-white border-r border-gray-100 shadow-sm
        transition-all duration-300 z-30
        ${sidebarOpen ? 'w-64' : 'w-16'}
        fixed md:relative h-full
      `}>
        {/* Logo */}
        <div className="flex items-center gap-3 px-4 py-5 border-b border-gray-100">
          <div className="w-8 h-8 bg-gradient-to-br from-blue-600 to-teal-500 rounded-lg flex items-center justify-center flex-shrink-0">
            <Wind size={16} className="text-white" />
          </div>
          {sidebarOpen && (
            <div>
              <div className="font-bold text-gray-900 text-sm leading-none">Air-UP</div>
              <div className="text-xs text-gray-400 mt-0.5">Air Quality Agent</div>
            </div>
          )}
          <button
            onClick={() => setSidebarOpen(!sidebarOpen)}
            className="ml-auto text-gray-400 hover:text-gray-600 transition-colors"
          >
            {sidebarOpen ? <X size={16} /> : <Menu size={16} />}
          </button>
        </div>

        {/* City selector */}
        {sidebarOpen && (
          <div className="px-4 py-3 border-b border-gray-100">
            <CitySelector value={selectedCity} onChange={setSelectedCity} />
          </div>
        )}

        {/* Navigation */}
        <nav className="flex-1 px-2 py-4 space-y-1 overflow-y-auto">
          {NAV_ITEMS.map(({ to, label, icon: Icon }) => (
            <NavLink
              key={to}
              to={`${base}/${to}`}
              className={({ isActive }) => `
                flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium
                transition-all duration-150 group
                ${isActive
                  ? 'bg-blue-50 text-blue-700 shadow-sm'
                  : 'text-gray-600 hover:bg-gray-50 hover:text-gray-900'}
              `}
            >
              <Icon size={18} className="flex-shrink-0" />
              {sidebarOpen && <span>{label}</span>}
            </NavLink>
          ))}
        </nav>

        {/* Footer */}
        {sidebarOpen && (
          <div className="px-4 py-4 border-t border-gray-100">
            <div className="text-xs text-gray-500 mb-2">
              {user?.display_name || (demo ? 'Demo User' : 'Guest')}
            </div>
            {!demo && (
              <button
                onClick={logout}
                className="flex items-center gap-2 text-xs text-gray-400 hover:text-red-500 transition-colors"
              >
                <LogOut size={14} />
                Sign out
              </button>
            )}
            {demo && (
              <div className="text-xs text-amber-600 bg-amber-50 px-2 py-1 rounded-lg">
                Demo mode — simulated data
              </div>
            )}
          </div>
        )}
      </aside>

      {/* Main content */}
      <div className="flex-1 flex flex-col min-w-0 overflow-hidden ml-16 md:ml-0">
        {/* Top bar */}
        <header className="bg-white border-b border-gray-100 px-6 py-3 flex items-center gap-4 flex-shrink-0">
          <div className="flex-1 min-w-0">
            <div className="text-xs text-gray-400">
              Powered by IBM Granite · {selectedCity}
            </div>
          </div>
          <button
            onClick={() => setChatOpen(true)}
            className="flex items-center gap-2 bg-blue-600 hover:bg-blue-700 text-white text-sm font-medium px-4 py-2 rounded-xl transition-colors"
          >
            <MessageCircle size={15} />
            Ask AI
          </button>
        </header>

        {/* Page content */}
        <main className="flex-1 overflow-y-auto p-6">
          <Outlet />
        </main>
      </div>

      {/* Chat widget */}
      {chatOpen && (
        <ChatWidget city={selectedCity} onClose={() => setChatOpen(false)} />
      )}
    </div>
  )
}
