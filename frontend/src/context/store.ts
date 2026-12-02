// Zustand global store for Air-UP
import { create } from 'zustand'
import { persist } from 'zustand/middleware'
import type { UserPreferences, AQICurrentData } from '../types'

interface AppState {
  // User
  token: string | null
  user: { id: string; email: string; display_name?: string } | null
  preferences: UserPreferences
  isAuthenticated: boolean

  // Location / city
  selectedCity: string
  currentAQI: AQICurrentData | null

  // UI
  sidebarOpen: boolean
  chatOpen: boolean

  // Actions
  setToken: (token: string | null) => void
  setUser: (user: AppState['user']) => void
  setPreferences: (prefs: Partial<UserPreferences>) => void
  setSelectedCity: (city: string) => void
  setCurrentAQI: (data: AQICurrentData | null) => void
  setSidebarOpen: (open: boolean) => void
  setChatOpen: (open: boolean) => void
  logout: () => void
}

export const useAppStore = create<AppState>()(
  persist(
    (set) => ({
      token: null,
      user: null,
      preferences: {
        city: 'Delhi',
        age_group: 'adult',
        language: 'en',
        outdoor_frequency: 'sometimes',
        health_conditions: [],
        aqi_alert_threshold: 150,
      },
      isAuthenticated: false,
      selectedCity: 'Delhi',
      currentAQI: null,
      sidebarOpen: true,
      chatOpen: false,

      setToken: (token) =>
        set({ token, isAuthenticated: !!token }),

      setUser: (user) => set({ user }),

      setPreferences: (prefs) =>
        set((state) => ({ preferences: { ...state.preferences, ...prefs } })),

      setSelectedCity: (city) => set({ selectedCity: city }),
      setCurrentAQI: (data) => set({ currentAQI: data }),
      setSidebarOpen: (open) => set({ sidebarOpen: open }),
      setChatOpen: (open) => set({ chatOpen: open }),

      logout: () =>
        set({ token: null, user: null, isAuthenticated: false }),
    }),
    {
      name: 'airup-store',
      partialize: (state) => ({
        token: state.token,
        user: state.user,
        preferences: state.preferences,
        selectedCity: state.selectedCity,
        isAuthenticated: state.isAuthenticated,
      }),
    },
  ),
)
