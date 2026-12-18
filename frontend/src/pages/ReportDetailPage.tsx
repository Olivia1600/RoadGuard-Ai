import React, { useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { MapContainer, TileLayer, Marker, Popup } from 'react-leaflet';
import { ArrowLeft, Wrench, Trash2, Check, X } from 'lucide-react';
import { api, storageUrl } from '../services/api';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';
import { Card, Skeleton } from '../components/ui/Card';
import { SeverityBadge, StatusBadge } from '../components/ui/Badge';
import { ConfirmDialog } from '../components/ui/ConfirmDialog';
import { AdvisoryPanel } from '../components/ui/AdvisoryPanel';

export function ReportDetailPage() {
  const { id } = useParams();
  const { user } = useAuth();
  const { addToast } = useToast();
  const navigate = useNavigate();
  const queryClient = useQueryClient();

  const [viewMode, setViewMode] = useState<'annotated' | 'original'>('annotated');
  const [confirmDelete, setConfirmDelete] = useState(false);
  const [teamName, setTeamName] = useState('Rapid Patch Unit A');
  const [priority, setPriority] = useState('HIGH');
  const [rating, setRating] = useState(5);
  const [feedback, setFeedback] = useState('');

  const { data: report, isLoading } = useQuery({
    queryKey: ['report', id],
    queryFn: async () => (await api.get(`/api/reports/${id}`)).data,
  });

  if (isLoading) return <Skeleton className="h-96" />;
  if (!report) return <Card>Report not found.</Card>;

  const isStaff = user?.role === 'officer' || user?.role === 'admin';

  const overrideSeverity = async (sev: string) => {
    await api.put(`/api/reports/${id}`, { severity_estimate: sev, damage_status: 'INSPECTED' });
    await queryClient.invalidateQueries({ queryKey: ['report', id] });
    addToast(`Severity updated to ${sev}`, 'success');
  };

  const createTask = async () => {
    const res = await api.post('/api/maintenance', {
      report_id: report.id,
      assigned_team_name: teamName,
      assigned_team_id: teamName.toUpperCase().replace(/\s+/g, '-'),
      priority,
      work_description: `Repair for ${report.primary_category || 'road damage'} at ${report.road_name || 'reported site'}.`,
    });
    addToast('Maintenance task created', 'success');
    navigate(`/maintenance/${res.data.id}`);
  };

  const handleDuplicate = async (dupId: number, action: 'confirm' | 'reject') => {
    await api.post(`/api/duplicates/${dupId}/${action}`);
    await queryClient.invalidateQueries({ queryKey: ['report', id] });
    addToast(`Duplicate ${action}ed`, 'info');
  };

  const submitFeedback = async (e: React.FormEvent) => {
    e.preventDefault();
    await api.put(`/api/reports/${id}`, { feedback_rating: rating, feedback_comment: feedback });
    await queryClient.invalidateQueries({ queryKey: ['report', id] });
    addToast('Repair feedback submitted', 'success');
  };

  const handleDelete = async () => {
    await api.delete(`/api/reports/${id}`);
    addToast('Report deleted', 'info');
    navigate('/reports');
  };

  const activeImg =
    viewMode === 'annotated'
      ? report.annotated_image_path || report.image_path
      : report.image_path || report.annotated_image_path;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <Link to="/reports" className="rounded-lg border border-slate-200 p-2 dark:border-slate-800">
            <ArrowLeft className="h-4 w-4" />
          </Link>
          <div>
            <h1 className="text-xl font-bold text-slate-900 dark:text-white">{report.title}</h1>
            <p className="text-xs text-slate-500">
              Report #{report.id} • Reported by {report.reporter_name || 'Citizen'} on{' '}
              {new Date(report.created_at).toLocaleString()}
            </p>
          </div>
        </div>
        <div className="flex items-center gap-2">
          <SeverityBadge severity={report.severity_estimate} />
          <StatusBadge status={report.damage_status} isResolved={report.is_resolved} />
          {isStaff && !report.is_resolved && (
            <button
              onClick={async () => {
                await api.put(`/api/reports/${id}`, { damage_status: 'RESOLVED' });
                await queryClient.invalidateQueries({ queryKey: ['report', id] });
                addToast('Issue marked as RESOLVED', 'success');
              }}
              className="rounded-lg bg-emerald-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-emerald-700"
            >
              Mark Resolved
            </button>
          )}
          {(user?.role === 'admin' || (report.reporter_id === user?.id && report.damage_status === 'REPORTED')) && (
            <button
              onClick={() => setConfirmDelete(true)}
              className="rounded-lg border border-red-200 p-2 text-red-600 hover:bg-red-50 dark:border-red-900"
              aria-label="Delete report"
            >
              <Trash2 className="h-4 w-4" />
            </button>
          )}
        </div>
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        {/* Image / Video */}
        <Card className="space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-semibold">Visual Evidence</h2>
            {report.image_path && report.annotated_image_path && (
              <div className="flex rounded-lg border border-slate-200 p-0.5 text-xs dark:border-slate-800">
                <button
                  onClick={() => setViewMode('annotated')}
                  className={`rounded-md px-2.5 py-1 ${viewMode === 'annotated' ? 'bg-slate-900 text-white dark:bg-amber-500 dark:text-slate-950' : ''}`}
                >
                  Annotated
                </button>
                <button
                  onClick={() => setViewMode('original')}
                  className={`rounded-md px-2.5 py-1 ${viewMode === 'original' ? 'bg-slate-900 text-white dark:bg-amber-500 dark:text-slate-950' : ''}`}
                >
                  Original
                </button>
              </div>
            )}
          </div>

          {activeImg ? (
            <img src={storageUrl(activeImg)} alt={report.title} className="max-h-80 w-full rounded-lg object-contain bg-slate-950" />
          ) : (
            <div className="flex h-64 items-center justify-center rounded-lg bg-slate-100 text-sm text-slate-500 dark:bg-slate-800">
              No image attached
            </div>
          )}

          <p className="text-sm text-slate-600 dark:text-slate-300">{report.description || 'No description provided.'}</p>

          {report.detections?.length > 0 && (
            <div className="space-y-2 pt-2 border-t border-slate-200 dark:border-slate-800">
              <p className="text-xs font-semibold text-slate-500">AI Detections ({report.detections.length})</p>
              {report.detections.map((d: any) => (
                <div key={d.id} className="flex items-center justify-between rounded-lg border border-slate-200 px-3 py-2 text-xs dark:border-slate-800">
                  <span className="capitalize font-medium">{d.damage_category.replace(/_/g, ' ')}</span>
                  <div className="flex items-center gap-2">
                    <span>Conf: {(d.confidence * 100).toFixed(1)}%</span>
                    <SeverityBadge severity={d.severity} />
                  </div>
                </div>
              ))}
            </div>
          )}
        </Card>

        {/* Map & Workflow Controls */}
        <div className="space-y-6">
          <Card className="space-y-3">
            <h2 className="text-sm font-semibold">Geospatial Location</h2>
            <p className="text-xs text-slate-500">
              {report.road_name || 'Road unspecified'} •{' '}
              {report.latitude && report.longitude
                ? `${report.latitude.toFixed(5)}, ${report.longitude.toFixed(5)}`
                : 'Coordinates not provided'}
            </p>
            {report.latitude && report.longitude && (
              <div className="h-56 overflow-hidden rounded-lg border border-slate-200 dark:border-slate-800">
                <MapContainer center={[report.latitude, report.longitude]} zoom={15} className="h-full w-full">
                  <TileLayer url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png" />
                  <Marker position={[report.latitude, report.longitude]}>
                    <Popup>{report.title}</Popup>
                  </Marker>
                </MapContainer>
              </div>
            )}
          </Card>

          {isStaff && (
            <Card className="space-y-4">
              <h2 className="text-sm font-semibold">Inspection &amp; Maintenance Dispatch</h2>
              <div>
                <label className="block text-xs text-slate-500 mb-1.5">Override Visual Severity Estimate</label>
                <div className="flex flex-wrap gap-2">
                  {['LOW', 'MEDIUM', 'HIGH', 'CRITICAL'].map((sev) => (
                    <button
                      key={sev}
                      onClick={() => overrideSeverity(sev)}
                      className={`rounded-md border px-3 py-1 text-xs font-medium ${
                        report.severity_estimate === sev
                          ? 'border-amber-500 bg-amber-50 text-amber-800 dark:bg-amber-950/60 dark:text-amber-300'
                          : 'border-slate-200 dark:border-slate-700'
                      }`}
                    >
                      {sev}
                    </button>
                  ))}
                </div>
              </div>

              {report.maintenance_tasks?.length === 0 ? (
                <div className="space-y-3 border-t border-slate-200 pt-4 dark:border-slate-800">
                  <div className="grid grid-cols-2 gap-3">
                    <input
                      value={teamName}
                      onChange={(e) => setTeamName(e.target.value)}
                      placeholder="Maintenance Team"
                      className="rounded-lg border border-slate-300 px-3 py-2 text-xs dark:border-slate-700 dark:bg-slate-950"
                    />
                    <select
                      value={priority}
                      onChange={(e) => setPriority(e.target.value)}
                      className="rounded-lg border border-slate-300 px-3 py-2 text-xs dark:border-slate-700 dark:bg-slate-950"
                    >
                      <option value="LOW">LOW</option>
                      <option value="MEDIUM">MEDIUM</option>
                      <option value="HIGH">HIGH</option>
                      <option value="CRITICAL">CRITICAL</option>
                    </select>
                  </div>
                  <button
                    onClick={createTask}
                    className="inline-flex w-full items-center justify-center gap-2 rounded-lg bg-slate-900 py-2 text-xs font-semibold text-white dark:bg-amber-500 dark:text-slate-950"
                  >
                    <Wrench className="h-3.5 w-3.5" /> Create &amp; Assign Maintenance Task
                  </button>
                </div>
              ) : (
                <div className="border-t border-slate-200 pt-3 dark:border-slate-800">
                  {report.maintenance_tasks.map((t: any) => (
                    <Link
                      key={t.id}
                      to={`/maintenance/${t.id}`}
                      className="flex items-center justify-between rounded-lg border border-slate-200 p-3 text-xs hover:bg-slate-50 dark:border-slate-800 dark:hover:bg-slate-800/50"
                    >
                      <span>Task #{t.id} • {t.assigned_team_name || 'Unassigned'}</span>
                      <StatusBadge status={t.status} />
                    </Link>
                  ))}
                </div>
              )}
            </Card>
          )}

          {report.duplicates?.length > 0 && (
            <Card className="space-y-3">
              <h2 className="text-sm font-semibold">Potential Duplicate Reports</h2>
              {report.duplicates.map((d: any) => (
                <div key={d.id} className="flex items-center justify-between rounded-lg border border-slate-200 p-3 text-xs dark:border-slate-800">
                  <div>
                    <p className="font-medium">
                      Matches Report #{d.primary_report_id === report.id ? d.duplicate_report_id : d.primary_report_id}
                    </p>
                    <p className="text-slate-500">
                      Similarity: {(d.similarity_score * 100).toFixed(0)}% • Distance: {d.distance_meters}m • {d.review_status}
                    </p>
                  </div>
                  {isStaff && d.review_status === 'PENDING' && (
                    <div className="flex gap-1.5">
                      <button
                        onClick={() => handleDuplicate(d.id, 'confirm')}
                        className="rounded bg-emerald-600 p-1.5 text-white"
                        title="Confirm & Merge"
                      >
                        <Check className="h-3.5 w-3.5" />
                      </button>
                      <button
                        onClick={() => handleDuplicate(d.id, 'reject')}
                        className="rounded bg-red-600 p-1.5 text-white"
                        title="Reject"
                      >
                        <X className="h-3.5 w-3.5" />
                      </button>
                    </div>
                  )}
                </div>
              ))}
            </Card>
          )}

          {report.damage_status === 'VERIFIED' && (
            <Card>
              <h2 className="text-sm font-semibold mb-3">Citizen Repair Feedback</h2>
              <form onSubmit={submitFeedback} className="space-y-3">
                <select
                  value={rating}
                  onChange={(e) => setRating(Number(e.target.value))}
                  className="w-full rounded-lg border border-slate-300 px-3 py-2 text-xs dark:border-slate-700 dark:bg-slate-950"
                >
                  {[5, 4, 3, 2, 1].map((n) => (
                    <option key={n} value={n}>
                      {n} / 5 Stars
                    </option>
                  ))}
                </select>
                <textarea
                  value={feedback}
                  onChange={(e) => setFeedback(e.target.value)}
                  placeholder="Comment on repair quality..."
                  rows={2}
                  className="w-full rounded-lg border border-slate-300 px-3 py-2 text-xs dark:border-slate-700 dark:bg-slate-950"
                />
                <button className="rounded-lg bg-emerald-600 px-4 py-2 text-xs font-semibold text-white">
                  Submit Feedback
                </button>
              </form>
            </Card>
          )}
        </div>
      </div>

      <ConfirmDialog
        open={confirmDelete}
        title="Delete Road Report"
        message="Are you sure you want to delete this report? This action cannot be undone."
        confirmLabel="Delete"
        onConfirm={handleDelete}
        onCancel={() => setConfirmDelete(false)}
      />

      {report.advisory && <AdvisoryPanel advisory={report.advisory} />}
    </div>
  );
}
