import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { Search, ChevronLeft, ChevronRight, AlertTriangle } from 'lucide-react';
import { api, storageUrl } from '../services/api';
import { Card, Skeleton } from '../components/ui/Card';
import { SeverityBadge, StatusBadge } from '../components/ui/Badge';

export function ReportsPage() {
  const [search, setSearch] = useState('');
  const [statusFilter, setStatusFilter] = useState('');
  const [category, setCategory] = useState('');
  const [severity, setSeverity] = useState('');
  const [page, setPage] = useState(1);

  const { data, isLoading } = useQuery({
    queryKey: ['reports', search, statusFilter, category, severity, page],
    queryFn: async () => {
      const params: Record<string, string | number> = { page, page_size: 9 };
      if (search) params.search = search;
      if (statusFilter) params.status = statusFilter;
      if (category) params.category = category;
      if (severity) params.severity = severity;
      return (await api.get('/api/reports', { params })).data;
    },
  });

  const totalPages = Math.max(1, Math.ceil((data?.total ?? 0) / 9));

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900 dark:text-white">Road Damage Reports</h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            Search, filter, and inspect citizen and officer road damage submissions.
          </p>
        </div>
        <Link
          to="/detect"
          className="rounded-lg bg-slate-900 px-4 py-2 text-sm font-semibold text-white dark:bg-amber-500 dark:text-slate-950"
        >
          + Submit Report
        </Link>
      </div>

      {/* Filters */}
      <Card className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <div className="relative">
          <Search className="absolute top-2.5 left-3 h-4 w-4 text-slate-400" />
          <input
            value={search}
            onChange={(e) => {
              setSearch(e.target.value);
              setPage(1);
            }}
            placeholder="Search title or road..."
            className="w-full rounded-lg border border-slate-300 py-2 pr-3 pl-9 text-sm dark:border-slate-700 dark:bg-slate-950"
          />
        </div>
        <select
          value={category}
          onChange={(e) => {
            setCategory(e.target.value);
            setPage(1);
          }}
          className="rounded-lg border border-slate-300 px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-950"
        >
          <option value="">All Categories</option>
          <option value="pothole">Pothole</option>
          <option value="longitudinal_crack">Longitudinal Crack</option>
          <option value="transverse_crack">Transverse Crack</option>
          <option value="alligator_crack">Alligator Crack</option>
          <option value="other_deterioration">Other Deterioration</option>
        </select>
        <select
          value={severity}
          onChange={(e) => {
            setSeverity(e.target.value);
            setPage(1);
          }}
          className="rounded-lg border border-slate-300 px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-950"
        >
          <option value="">All Severities</option>
          <option value="CRITICAL">CRITICAL</option>
          <option value="HIGH">HIGH</option>
          <option value="MEDIUM">MEDIUM</option>
          <option value="LOW">LOW</option>
        </select>
        <select
          value={statusFilter}
          onChange={(e) => {
            setStatusFilter(e.target.value);
            setPage(1);
          }}
          className="rounded-lg border border-slate-300 px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-950"
        >
          <option value="">All Statuses</option>
          <option value="REPORTED">REPORTED</option>
          <option value="INSPECTED">INSPECTED</option>
          <option value="ASSIGNED">ASSIGNED</option>
          <option value="IN_PROGRESS">IN PROGRESS</option>
          <option value="REPAIRED">REPAIRED (Resolved)</option>
          <option value="VERIFIED">VERIFIED (Resolved)</option>
          <option value="RESOLVED">RESOLVED</option>
          <option value="CLOSED">CLOSED (Resolved)</option>
        </select>
      </Card>

      {isLoading ? (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {[1, 2, 3].map((i) => (
            <Skeleton key={i} className="h-64" />
          ))}
        </div>
      ) : (data?.items ?? []).length === 0 ? (
        <Card className="py-12 text-center text-sm text-slate-500">
          No road damage reports match your current filters.
        </Card>
      ) : (
        <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
          {data.items.map((r: any) => (
            <Link key={r.id} to={`/reports/${r.id}`} className="group">
              <Card className="h-full overflow-hidden p-0 transition-shadow hover:shadow-md">
                <div className="h-44 w-full bg-slate-900 overflow-hidden relative">
                  {r.annotated_image_path || r.image_path ? (
                    <img
                      src={storageUrl(r.annotated_image_path || r.image_path)}
                      alt={r.title}
                      className="h-full w-full object-cover group-hover:scale-105 transition-transform duration-300"
                    />
                  ) : (
                    <div className="flex h-full items-center justify-center text-xs text-slate-500">No image</div>
                  )}
                  {r.uncertainty_flagged && (
                    <span className="absolute top-2 right-2 inline-flex items-center gap-1 rounded bg-amber-500 px-2 py-0.5 text-[10px] font-bold text-slate-950">
                      <AlertTriangle className="h-3 w-3" /> Uncertain
                    </span>
                  )}
                </div>
                <div className="p-4 space-y-2">
                  <div className="flex items-start justify-between gap-2">
                    <h3 className="font-semibold text-sm text-slate-900 dark:text-white line-clamp-1">{r.title}</h3>
                    <SeverityBadge severity={r.severity_estimate} />
                  </div>
                  <p className="text-xs text-slate-500 line-clamp-1">{r.road_name || 'Location unspecified'}</p>
                  <div className="flex items-center justify-between pt-2">
                    <StatusBadge status={r.damage_status} isResolved={r.is_resolved} />
                    <span className="text-[11px] text-slate-400">
                      {new Date(r.created_at).toLocaleDateString()}
                    </span>
                  </div>
                </div>
              </Card>
            </Link>
          ))}
        </div>
      )}

      {/* Pagination */}
      <div className="flex items-center justify-between text-xs text-slate-500">
        <span>Total reports: {data?.total ?? 0}</span>
        <div className="flex items-center gap-2">
          <button
            disabled={page <= 1}
            onClick={() => setPage((p) => p - 1)}
            className="rounded border border-slate-200 p-1.5 disabled:opacity-40 dark:border-slate-800"
          >
            <ChevronLeft className="h-4 w-4" />
          </button>
          <span>
            Page {page} of {totalPages}
          </span>
          <button
            disabled={page >= totalPages}
            onClick={() => setPage((p) => p + 1)}
            className="rounded border border-slate-200 p-1.5 disabled:opacity-40 dark:border-slate-800"
          >
            <ChevronRight className="h-4 w-4" />
          </button>
        </div>
      </div>
    </div>
  );
}
