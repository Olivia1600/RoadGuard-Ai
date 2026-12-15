import React from 'react';
import { useQuery } from '@tanstack/react-query';
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  CartesianGrid,
  LineChart,
  Line,
} from 'recharts';
import { Download } from 'lucide-react';
import { api } from '../services/api';
import { useAuth } from '../context/AuthContext';
import { Card } from '../components/ui/Card';

export function AnalyticsPage() {
  const { user } = useAuth();
  const { data: summary } = useQuery({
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

  const downloadExport = async (type: 'csv' | 'pdf') => {
    const res = await api.get(`/api/reports/export/${type}`, { responseType: 'blob' });
    const url = URL.createObjectURL(res.data);
    const a = document.createElement('a');
    a.href = url;
    a.download = `roadguard_reports.${type}`;
    a.click();
    URL.revokeObjectURL(url);
  };

  const total = summary?.total_reports || 0;
  const completed = summary?.completed_repairs || 0;
  const completionRate = total > 0 ? ((completed / total) * 100).toFixed(1) : '0.0';

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900 dark:text-white">Infrastructure Analytics</h1>
          <p className="text-sm text-slate-500">Quantitative road condition trends, repair throughput, and data exports.</p>
        </div>
        {(user?.role === 'admin' || user?.role === 'officer') && (
          <div className="flex gap-2">
            <button
              onClick={() => void downloadExport('csv')}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 px-3.5 py-2 text-xs font-semibold hover:bg-slate-50 dark:border-slate-700 dark:hover:bg-slate-800"
            >
              <Download className="h-3.5 w-3.5" /> Export CSV
            </button>
            <button
              onClick={() => void downloadExport('pdf')}
              className="inline-flex items-center gap-1.5 rounded-lg bg-slate-900 px-3.5 py-2 text-xs font-semibold text-white dark:bg-amber-500 dark:text-slate-950"
            >
              <Download className="h-3.5 w-3.5" /> Export PDF
            </button>
          </div>
        )}
      </div>

      <div className="grid gap-4 sm:grid-cols-4">
        <Card>
          <p className="text-xs text-slate-500">Total Reports</p>
          <p className="mt-1 text-2xl font-bold">{total}</p>
        </Card>
        <Card>
          <p className="text-xs text-slate-500">Repair Completion Rate</p>
          <p className="mt-1 text-2xl font-bold text-emerald-600">{completionRate}%</p>
        </Card>
        <Card>
          <p className="text-xs text-slate-500">Avg Resolution Time</p>
          <p className="mt-1 text-2xl font-bold">
            {summary?.avg_resolution_hours != null ? `${summary.avg_resolution_hours} hrs` : 'N/A'}
          </p>
        </Card>
        <Card>
          <p className="text-xs text-slate-500">Critical Backlog</p>
          <p className="mt-1 text-2xl font-bold text-red-600">{summary?.critical_damage ?? 0}</p>
        </Card>
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <Card>
          <h2 className="text-sm font-semibold mb-4">Damage Type Breakdown</h2>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={dmgDist}>
                <CartesianGrid strokeDasharray="3 3" opacity={0.2} />
                <XAxis dataKey="category" tick={{ fontSize: 11 }} />
                <YAxis allowDecimals={false} />
                <Tooltip />
                <Bar dataKey="count" fill="#f59e0b" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Card>

        <Card>
          <h2 className="text-sm font-semibold mb-4">Monthly Reporting &amp; Repair Velocity</h2>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={trends}>
                <CartesianGrid strokeDasharray="3 3" opacity={0.2} />
                <XAxis dataKey="month" tick={{ fontSize: 11 }} />
                <YAxis allowDecimals={false} />
                <Tooltip />
                <Line type="monotone" dataKey="reports" stroke="#0f172a" strokeWidth={2} />
                <Line type="monotone" dataKey="repaired" stroke="#10b981" strokeWidth={2} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </Card>
      </div>
    </div>
  );
}
