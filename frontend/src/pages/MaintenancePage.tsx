import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { Search } from 'lucide-react';
import { api } from '../services/api';
import { Card, Skeleton } from '../components/ui/Card';
import { SeverityBadge, StatusBadge } from '../components/ui/Badge';

const STAGES = [
  'REPORTED',
  'INSPECTED',
  'APPROVED',
  'ASSIGNED',
  'IN_PROGRESS',
  'REPAIRED',
  'VERIFIED',
  'CLOSED',
];

export function MaintenancePage() {
  const [view, setView] = useState<'kanban' | 'list'>('kanban');
  const [search, setSearch] = useState('');
  const [priority, setPriority] = useState('');

  const { data, isLoading } = useQuery({
    queryKey: ['maintenance-tasks', search, priority],
    queryFn: async () => {
      const params: Record<string, string | number> = { page_size: 100 };
      if (search) params.search = search;
      if (priority) params.priority = priority;
      return (await api.get('/api/maintenance', { params })).data;
    },
  });

  const tasks = data?.items ?? [];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900 dark:text-white">Maintenance Management</h1>
          <p className="text-sm text-slate-500">Track repair dispatch, field execution, and verification workflows.</p>
        </div>
        <div className="flex rounded-lg border border-slate-200 p-0.5 text-xs dark:border-slate-800">
          <button
            onClick={() => setView('kanban')}
            className={`rounded-md px-3 py-1.5 font-medium ${view === 'kanban' ? 'bg-slate-900 text-white dark:bg-amber-500 dark:text-slate-950' : ''}`}
          >
            Kanban Board
          </button>
          <button
            onClick={() => setView('list')}
            className={`rounded-md px-3 py-1.5 font-medium ${view === 'list' ? 'bg-slate-900 text-white dark:bg-amber-500 dark:text-slate-950' : ''}`}
          >
            Table View
          </button>
        </div>
      </div>

      <Card className="flex flex-wrap gap-3 p-3">
        <div className="relative flex-1 min-w-[200px]">
          <Search className="absolute top-2.5 left-3 h-4 w-4 text-slate-400" />
          <input
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search team or work description..."
            className="w-full rounded-lg border border-slate-300 py-1.5 pr-3 pl-9 text-sm dark:border-slate-700 dark:bg-slate-950"
          />
        </div>
        <select
          value={priority}
          onChange={(e) => setPriority(e.target.value)}
          className="rounded-lg border border-slate-300 px-3 py-1.5 text-sm dark:border-slate-700 dark:bg-slate-950"
        >
          <option value="">All Priorities</option>
          <option value="CRITICAL">CRITICAL</option>
          <option value="HIGH">HIGH</option>
          <option value="MEDIUM">MEDIUM</option>
          <option value="LOW">LOW</option>
        </select>
      </Card>

      {isLoading ? (
        <Skeleton className="h-72" />
      ) : view === 'kanban' ? (
        <div className="flex gap-4 overflow-x-auto pb-4">
          {STAGES.map((stage) => {
            const colTasks = tasks.filter((t: any) => t.status === stage);
            return (
              <div
                key={stage}
                className="w-64 shrink-0 rounded-xl border border-slate-200 bg-slate-100/70 p-3 dark:border-slate-800 dark:bg-slate-900/50"
              >
                <div className="mb-3 flex items-center justify-between">
                  <span className="text-xs font-bold text-slate-700 dark:text-slate-200">
                    {stage.replace(/_/g, ' ')}
                  </span>
                  <span className="rounded-full bg-slate-200 px-2 py-0.5 text-[10px] font-semibold dark:bg-slate-800">
                    {colTasks.length}
                  </span>
                </div>
                <div className="space-y-2.5">
                  {colTasks.map((t: any) => (
                    <Link key={t.id} to={`/maintenance/${t.id}`} className="block">
                      <div className="rounded-lg border border-slate-200 bg-white p-3 shadow-xs hover:border-amber-500 dark:border-slate-800 dark:bg-slate-900">
                        <div className="flex items-center justify-between gap-2">
                          <span className="text-[11px] font-semibold text-slate-500">Task #{t.id}</span>
                          <SeverityBadge severity={t.priority} />
                        </div>
                        <p className="mt-1.5 text-xs font-semibold text-slate-900 dark:text-white line-clamp-2">
                          {t.report?.title || 'Road Repair Task'}
                        </p>
                        <p className="mt-1 text-[11px] text-slate-500 line-clamp-1">
                          {t.assigned_team_name || 'Unassigned'}
                        </p>
                      </div>
                    </Link>
                  ))}
                </div>
              </div>
            );
          })}
        </div>
      ) : (
        <Card className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="border-b border-slate-200 text-xs text-slate-500 dark:border-slate-800">
              <tr>
                <th className="py-2 pr-4">Task</th>
                <th className="py-2 pr-4">Road Report</th>
                <th className="py-2 pr-4">Assigned Team</th>
                <th className="py-2 pr-4">Priority</th>
                <th className="py-2">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
              {tasks.map((t: any) => (
                <tr key={t.id}>
                  <td className="py-2.5 pr-4 font-semibold">
                    <Link to={`/maintenance/${t.id}`} className="hover:text-amber-600">
                      #{t.id}
                    </Link>
                  </td>
                  <td className="py-2.5 pr-4">{t.report?.title}</td>
                  <td className="py-2.5 pr-4 text-slate-500">{t.assigned_team_name || 'Unassigned'}</td>
                  <td className="py-2.5 pr-4">
                    <SeverityBadge severity={t.priority} />
                  </td>
                  <td className="py-2.5">
                    <StatusBadge status={t.status} />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </Card>
      )}
    </div>
  );
}
