import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { MapContainer, TileLayer, CircleMarker, Popup } from 'react-leaflet';
import { api } from '../services/api';
import { Card } from '../components/ui/Card';
import { SeverityBadge, StatusBadge } from '../components/ui/Badge';

const SEV_COLORS: Record<string, string> = {
  CRITICAL: '#dc2626',
  HIGH: '#f97316',
  MEDIUM: '#f59e0b',
  LOW: '#22c55e',
};

export function MapPage() {
  const [category, setCategory] = useState('');
  const [severity, setSeverity] = useState('');
  const [statusFilter, setStatusFilter] = useState('');
  const [showHeatmap, setShowHeatmap] = useState(false);

  const { data: markers = [] } = useQuery({
    queryKey: ['gis-map', category, severity, statusFilter],
    queryFn: async () => {
      const params: Record<string, string> = {};
      if (category) params.category = category;
      if (severity) params.severity = severity;
      if (statusFilter) params.status = statusFilter;
      return (await api.get('/api/map/reports', { params })).data;
    },
  });

  const center: [number, number] =
    markers.length > 0 ? [markers[0].latitude, markers[0].longitude] : [12.9716, 77.5946];

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900 dark:text-white">Interactive GIS Damage Map</h1>
          <p className="text-sm text-slate-500">Geospatial monitoring of road damage severity and repair status.</p>
        </div>
        <label className="flex items-center gap-2 text-xs font-medium text-slate-700 dark:text-slate-300">
          <input type="checkbox" checked={showHeatmap} onChange={(e) => setShowHeatmap(e.target.checked)} />
          Density Overlay
        </label>
      </div>

      <Card className="grid gap-3 sm:grid-cols-3 p-3">
        <select
          value={category}
          onChange={(e) => setCategory(e.target.value)}
          className="rounded-lg border border-slate-300 px-3 py-1.5 text-xs dark:border-slate-700 dark:bg-slate-950"
        >
          <option value="">All Damage Categories</option>
          <option value="pothole">Pothole</option>
          <option value="longitudinal_crack">Longitudinal Crack</option>
          <option value="transverse_crack">Transverse Crack</option>
          <option value="alligator_crack">Alligator Crack</option>
        </select>
        <select
          value={severity}
          onChange={(e) => setSeverity(e.target.value)}
          className="rounded-lg border border-slate-300 px-3 py-1.5 text-xs dark:border-slate-700 dark:bg-slate-950"
        >
          <option value="">All Severities</option>
          <option value="CRITICAL">CRITICAL</option>
          <option value="HIGH">HIGH</option>
          <option value="MEDIUM">MEDIUM</option>
          <option value="LOW">LOW</option>
        </select>
        <select
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          className="rounded-lg border border-slate-300 px-3 py-1.5 text-xs dark:border-slate-700 dark:bg-slate-950"
        >
          <option value="">All Repair Statuses</option>
          <option value="REPORTED">REPORTED</option>
          <option value="ASSIGNED">ASSIGNED</option>
          <option value="IN_PROGRESS">IN PROGRESS</option>
          <option value="VERIFIED">VERIFIED</option>
        </select>
      </Card>

      <div className="relative h-[68vh] overflow-hidden rounded-xl border border-slate-200 dark:border-slate-800">
        <MapContainer center={center} zoom={12} className="h-full w-full">
          <TileLayer
            attribution="&copy; OpenStreetMap contributors"
            url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
          />
          {markers.map((m: any) => (
            <React.Fragment key={m.id}>
              {showHeatmap && (
                <CircleMarker
                  center={[m.latitude, m.longitude]}
                  radius={26}
                  pathOptions={{
                    color: 'transparent',
                    fillColor: SEV_COLORS[m.severity_estimate] || '#f59e0b',
                    fillOpacity: 0.22,
                  }}
                />
              )}
              <CircleMarker
                center={[m.latitude, m.longitude]}
                radius={9}
                pathOptions={{
                  color: '#0f172a',
                  weight: 1.5,
                  fillColor: SEV_COLORS[m.severity_estimate] || '#f59e0b',
                  fillOpacity: 0.9,
                }}
              >
                <Popup>
                  <div className="space-y-1.5 text-xs min-w-[180px]">
                    <p className="font-bold text-slate-900">{m.title}</p>
                    <p className="text-slate-600">{m.road_name || 'Road unspecified'}</p>
                    <div className="flex items-center gap-1.5">
                      <SeverityBadge severity={m.severity_estimate} />
                      <StatusBadge status={m.damage_status} />
                    </div>
                    <Link to={`/reports/${m.id}`} className="block pt-1 font-semibold text-amber-600 underline">
                      Open Report Details →
                    </Link>
                  </div>
                </Popup>
              </CircleMarker>
            </React.Fragment>
          ))}
        </MapContainer>

        {/* Legend */}
        <div className="absolute bottom-4 left-4 z-[400] rounded-lg border border-slate-200 bg-white/95 p-3 text-xs shadow-md dark:border-slate-700 dark:bg-slate-900/95">
          <p className="font-semibold mb-1.5">Severity Legend</p>
          <div className="space-y-1">
            {Object.entries(SEV_COLORS).map(([label, hex]) => (
              <div key={label} className="flex items-center gap-2">
                <span className="h-2.5 w-2.5 rounded-full" style={{ backgroundColor: hex }} />
                <span>{label}</span>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
