import React from 'react';
import { Link } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  PieChart,
  Pie,
  Cell,
  LineChart,
  Line,
  CartesianGrid,
} from 'recharts';
import { MapContainer, TileLayer, CircleMarker, Popup } from 'react-leaflet';
import { AlertTriangle, CheckCircle2, Clock, FileWarning, Wrench, ScanSearch } from 'lucide-react';
import { api } from '../services/api';
import { Card, Skeleton } from '../components/ui/Card';
import { SeverityBadge, StatusBadge } from '../components/ui/Badge';

const SEV_COLORS: Record<string, string> = {
  CRITICAL: '#dc2626',
  HIGH: '#f97316',
  MEDIUM: '#f59e0b',
  LOW: '#22c55e',
};

export function DashboardPage() {
  const { data: summary, isLoading } = useQuery({
    queryKey: ['dashboard-summary'],
    queryFn: async () => (await api.get('/api/dashboard/summary')).data,
  });

  const { data: trends = [] } = useQuery({
    queryKey: ['dashboard-trends'],
    queryFn: async () => (await api.get('/api/dashboard/trends')).data,
  });

  const { data: dmgDist = [] } = useQuery({
    queryKey: ['damage-dist'],
    queryFn: async () => (await api.get('/api/dashboard/damage-distribution')).data,
  });

  const { data: sevDist = [] } = useQuery({
    queryKey: ['severity-dist'],
    queryFn: async () => (await api.get('/api/dashboard/severity-distribution')).data,
  });

  const { data: mapMarkers = [] } = useQuery({
    queryKey: ['map-reports-mini'],
    queryFn: async () => (await api.get('/api/map/reports')).data,
  });

  if (isLoading) {
    return (
      <div className="space-y-6">
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {[1, 2, 3, 4].map((i) => (
            <Skeleton key={i} className="h-28" />
          ))}
        </div>
        <Skeleton className="h-72" />
      </div>
    );
  }

  const kpis = [
    { label: 'Total Road Reports', value: summary?.total_reports ?? 0, icon: FileWarning, color: 'text-slate-600' },
    { label: 'Detected Potholes', value: summary?.total_potholes ?? 0, icon: AlertTriangle, color: 'text-orange-600' },
    { label: 'Detected Cracks', value: summary?.total_cracks ?? 0, icon: ScanSearch, color: 'text-amber-600' },
    { label: 'Critical Damage', value: summary?.critical_damage ?? 0, icon: AlertTriangle, color: 'text-red-600' },
    { label: 'Pending Inspections', value: summary?.pending_inspections ?? 0, icon: Clock, color: 'text-blue-600' },
    { label: 'Repairs In Progress', value: summary?.repairs_in_progress ?? 0, icon: Wrench, color: 'text-amber-600' },
    { label: 'Completed Repairs', value: summary?.completed_repairs ?? 0, icon: CheckCircle2, color: 'text-emerald-600' },
  ];

  const center: [number, number] =
    mapMarkers.length > 0 ? [mapMarkers[0].latitude, mapMarkers[0].longitude] : [12.9716, 77.5946];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900 dark:text-white">Operations Dashboard</h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            Live overview of road damage detections, inspections, and maintenance progress.
          </p>
        </div>
        <Link
          to="/detect"
          className="rounded-lg bg-slate-900 px-4 py-2 text-sm font-semibold text-white hover:bg-slate-800 dark:bg-amber-500 dark:text-slate-950"
        >
          + New Detection / Report
        </Link>
      </div>

      {/* KPI Grid */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4 xl:grid-cols-7">
        {kpis.map((k) => {
          const Icon = k.icon;
          return (
            <Card key={k.label} className="p-4">
              <div className="flex items-center justify-between">
                <span className="text-xs font-medium text-slate-500 dark:text-slate-400">{k.label}</span>
                <Icon className={`h-4 w-4 ${k.color}`} />
              </div>
              <p className="mt-2 text-2xl font-bold text-slate-900 dark:text-white">{k.value}</p>
            </Card>
          );
        })}
      </div>

      {/* Charts */}
      <div className="grid gap-6 lg:grid-cols-3">
        <Card className="lg:col-span-2">
          <h2 className="text-sm font-semibold text-slate-900 dark:text-white">Monthly Detection &amp; Repair Trends</h2>
          <div className="mt-4 h-64">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={trends}>
                <CartesianGrid strokeDasharray="3 3" stroke="#334155" opacity={0.2} />
                <XAxis dataKey="month" tick={{ fontSize: 12 }} />
                <YAxis allowDecimals={false} tick={{ fontSize: 12 }} />
                <Tooltip />
                <Line type="monotone" dataKey="reports" stroke="#f59e0b" strokeWidth={2} name="Reports" />
                <Line type="monotone" dataKey="repaired" stroke="#22c55e" strokeWidth={2} name="Repaired" />
                <Line type="monotone" dataKey="critical" stroke="#dc2626" strokeWidth={2} name="Critical" />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </Card>

        <Card>
          <h2 className="text-sm font-semibold text-slate-900 dark:text-white">Severity Distribution</h2>
          <div className="mt-4 h-64">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie data={sevDist} dataKey="count" nameKey="severity" cx="50%" cy="50%" innerRadius={48} outerRadius={80}>
                  {sevDist.map((entry: any) => (
                    <Cell key={entry.severity} fill={SEV_COLORS[entry.severity] || '#64748b'} />
                  ))}
                </Pie>
                <Tooltip />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </Card>
      </div>

      {/* Category Distribution & Mini Map */}
      <div className="grid gap-6 lg:grid-cols-2">
        <Card>
          <h2 className="text-sm font-semibold text-slate-900 dark:text-white">Damage Category Distribution</h2>
          <div className="mt-4 h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={dmgDist}>
                <CartesianGrid strokeDasharray="3 3" stroke="#334155" opacity={0.2} />
                <XAxis dataKey="category" tick={{ fontSize: 11 }} />
                <YAxis allowDecimals={false} tick={{ fontSize: 12 }} />
                <Tooltip />
                <Bar dataKey="count" fill="#0f172a" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Card>

        <Card>
          <div className="flex items-center justify-between mb-3">
            <h2 className="text-sm font-semibold text-slate-900 dark:text-white">Road Damage GIS Overview</h2>
            <Link to="/map" className="text-xs font-medium text-amber-600 hover:underline">
              Full Map →
            </Link>
          </div>
          <div className="h-64 overflow-hidden rounded-lg border border-slate-200 dark:border-slate-800">
            <MapContainer center={center} zoom={11} className="h-full w-full">
              <TileLayer
                attribution="&copy; OpenStreetMap contributors"
                url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
              />
              {mapMarkers.map((m: any) => (
                <CircleMarker
                  key={m.id}
                  center={[m.latitude, m.longitude]}
                  radius={8}
                  pathOptions={{
                    color: SEV_COLORS[m.severity_estimate] || '#f59e0b',
                    fillOpacity: 0.75,
                  }}
                >
                  <Popup>
                    <div className="text-xs space-y-1">
                      <p className="font-semibold">{m.title}</p>
                      <p>{m.road_name}</p>
                      <Link to={`/reports/${m.id}`} className="text-amber-600 underline">
                        View Report #{m.id}
                      </Link>
                    </div>
                  </Popup>
                </CircleMarker>
              ))}
            </MapContainer>
          </div>
        </Card>
      </div>

      {/* Recent Activity */}
      <Card>
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-sm font-semibold text-slate-900 dark:text-white">Recent Road Reports</h2>
          <Link to="/reports" className="text-xs font-medium text-amber-600 hover:underline">
            View All →
          </Link>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="border-b border-slate-200 text-xs text-slate-500 dark:border-slate-800">
              <tr>
                <th className="py-2 pr-4">Report</th>
                <th className="py-2 pr-4">Location</th>
                <th className="py-2 pr-4">Category</th>
                <th className="py-2 pr-4">Severity</th>
                <th className="py-2">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
              {(summary?.recent_activity ?? []).map((item: any) => (
                <tr key={item.id}>
                  <td className="py-2.5 pr-4 font-medium">
                    <Link to={`/reports/${item.id}`} className="hover:text-amber-600">
                      {item.title}
                    </Link>
                  </td>
                  <td className="py-2.5 pr-4 text-slate-500">{item.road_name || '—'}</td>
                  <td className="py-2.5 pr-4 capitalize">{(item.category || 'unclassified').replace(/_/g, ' ')}</td>
                  <td className="py-2.5 pr-4">
                    <SeverityBadge severity={item.severity} />
                  </td>
                  <td className="py-2.5">
                    <StatusBadge status={item.status} />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>
    </div>
  );
}
