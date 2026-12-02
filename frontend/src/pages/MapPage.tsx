// Air Quality Map Page
import { useEffect, useState } from 'react'
import { useQuery } from 'react-query'
import { MapPin, Info, AlertTriangle } from 'lucide-react'
import { aqiApi } from '../services/api'
import { useAppStore } from '../context/store'
import { getAQIConfig } from '../services/utils'
import CitySelector from '../components/CitySelector'
import type { NearbyStation } from '../types'

// Lazy-load Leaflet to avoid SSR issues
let MapComponent: React.ComponentType<any> | null = null

function SimpleMap({ stations, center }: { stations: NearbyStation[]; center: [number, number] }) {
  return (
    <div className="bg-gray-100 rounded-2xl h-96 flex items-center justify-center relative overflow-hidden">
      {/* Pseudo map with station markers */}
      <div className="absolute inset-0 bg-gradient-to-br from-blue-50 to-teal-50" />
      <div className="relative z-10 text-center">
        <div className="text-gray-500 text-sm mb-4">Interactive map requires Leaflet + MapBox token</div>
        <div className="grid grid-cols-2 gap-3 max-w-sm">
          {stations.slice(0, 4).map((s, i) => {
            const cfg = getAQIConfig(s.aqi_category ?? 'Moderate')
            return (
              <div key={i} className={`bg-white rounded-xl p-3 border ${cfg.border} shadow-sm`}>
                <div className={`text-lg font-bold ${cfg.textColor}`}>{s.aqi_value ?? '—'}</div>
                <div className="text-xs text-gray-500 truncate">{s.station.name ?? 'Station ' + (i + 1)}</div>
                <div className="text-xs text-gray-400">{s.distance_km.toFixed(1)} km</div>
              </div>
            )
          })}
        </div>
      </div>
    </div>
  )
}

export default function MapPage() {
  const { selectedCity, setSelectedCity, preferences } = useAppStore()
  const [mapCity, setMapCity] = useState(selectedCity)

  const CITY_COORDS: Record<string, [number, number]> = {
    Delhi: [28.6139, 77.2090], Mumbai: [19.0760, 72.8777],
    Bengaluru: [12.9716, 77.5946], Chennai: [13.0827, 80.2707],
    Kolkata: [22.5726, 88.3639],
  }

  const coords = CITY_COORDS[mapCity] ?? [20.5937, 78.9629]

  const { data: nearby, isLoading } = useQuery(
    ['nearby', coords[0], coords[1]],
    () => aqiApi.getDashboard({ city: mapCity }).then(d => null),
    { enabled: false }
  )

  const { data: nearbyStations } = useQuery(
    ['nearbyStations', coords[0], coords[1]],
    () => fetch(`/api/aqi/nearby?lat=${coords[0]}&lon=${coords[1]}&radius_km=25`)
      .then(r => r.json()),
    { staleTime: 300_000 }
  )

  const stations: NearbyStation[] = nearbyStations?.stations ?? []

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold text-gray-900">Air Quality Map</h1>
        <CitySelector value={mapCity} onChange={setMapCity} className="w-40" />
      </div>

      <div className="card">
        <div className="flex items-center gap-2 mb-4">
          <Info size={15} className="text-blue-500" />
          <span className="text-sm text-gray-600">
            Showing monitoring stations within 25km of {mapCity}.
            Monitoring locations are shown; data between stations is not interpolated.
          </span>
        </div>
        <SimpleMap stations={stations} center={coords} />
      </div>

      {/* Station list */}
      <div className="card">
        <h3 className="font-semibold text-gray-800 mb-4">Nearby Monitoring Stations</h3>
        {stations.length === 0 ? (
          <div className="text-center text-gray-400 py-8">No station data available. Ensure backend is running.</div>
        ) : (
          <div className="space-y-3">
            {stations.map((s, i) => {
              const cfg = getAQIConfig(s.aqi_category ?? 'Moderate')
              return (
                <div key={i} className={`flex items-center justify-between p-3 rounded-xl border ${cfg.border} ${cfg.bg}`}>
                  <div className="flex items-center gap-3">
                    <MapPin size={16} className={cfg.textColor} />
                    <div>
                      <div className="text-sm font-medium text-gray-800">
                        {s.station.name ?? `Station ${i + 1}`}
                      </div>
                      <div className="text-xs text-gray-500">
                        {s.distance_km.toFixed(1)} km away · Source: {s.station.source}
                      </div>
                    </div>
                  </div>
                  <div className="text-right">
                    <div className={`text-lg font-bold ${cfg.textColor}`}>
                      {s.aqi_value ? Math.round(s.aqi_value) : '—'}
                    </div>
                    <div className={`text-xs ${cfg.textColor}`}>{s.aqi_category ?? 'Unknown'}</div>
                  </div>
                </div>
              )
            })}
          </div>
        )}
      </div>

      {/* AQI legend */}
      <div className="card">
        <h3 className="font-semibold text-gray-800 mb-3">AQI Scale Reference (NAQI – India)</h3>
        <div className="grid grid-cols-2 md:grid-cols-3 gap-2">
          {Object.entries({
            'Good (0–50)': '#10b981',
            'Satisfactory (51–100)': '#84cc16',
            'Moderate (101–200)': '#f59e0b',
            'Poor (201–300)': '#f97316',
            'Very Poor (301–400)': '#ef4444',
            'Severe (401+)': '#7c3aed',
          }).map(([label, color]) => (
            <div key={label} className="flex items-center gap-2">
              <div className="w-3 h-3 rounded-full flex-shrink-0" style={{ backgroundColor: color }} />
              <span className="text-xs text-gray-600">{label}</span>
            </div>
          ))}
        </div>
        <p className="text-xs text-gray-400 mt-3">
          Source: Central Pollution Control Board (CPCB), India.
          Map shows monitoring station locations only. AQI between stations may differ significantly.
        </p>
      </div>
    </div>
  )
}
