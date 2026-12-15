import React, { useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { ArrowLeft, Upload, CheckCircle2, XCircle } from 'lucide-react';
import { api, storageUrl } from '../services/api';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';
import { Card, Skeleton } from '../components/ui/Card';
import { SeverityBadge, StatusBadge } from '../components/ui/Badge';
import { BeforeAfterSlider } from '../components/ui/BeforeAfterSlider';

const WORKFLOW = [
  'REPORTED',
  'INSPECTED',
  'APPROVED',
  'ASSIGNED',
  'IN_PROGRESS',
  'REPAIRED',
  'VERIFIED',
  'CLOSED',
];

export function MaintenanceDetailPage() {
  const { id } = useParams();
  const { user } = useAuth();
  const { addToast } = useToast();
  const queryClient = useQueryClient();

  const [afterFile, setAfterFile] = useState<File | null>(null);
  const [remarks, setRemarks] = useState('');
  const [teamName, setTeamName] = useState('');
  const [uploading, setUploading] = useState(false);

  const { data: task, isLoading } = useQuery({
    queryKey: ['maintenance-task', id],
    queryFn: async () => (await api.get(`/api/maintenance/${id}`)).data,
  });

  if (isLoading) return <Skeleton className="h-96" />;
  if (!task) return <Card>Maintenance task not found.</Card>;

  const isStaff = user?.role === 'officer' || user?.role === 'admin';
  const latestRepair = task.repair_records?.[task.repair_records.length - 1];

  const updateStatus = async (status: string) => {
    await api.put(`/api/maintenance/${id}/status`, { status });
    await queryClient.invalidateQueries({ queryKey: ['maintenance-task', id] });
    addToast(`Status updated to ${status}`, 'success');
  };

  const assignTeam = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!teamName) return;
    await api.post(`/api/maintenance/${id}/assign`, {
      assigned_team_id: teamName.toUpperCase().replace(/\s+/g, '-'),
      assigned_team_name: teamName,
    });
    await queryClient.invalidateQueries({ queryKey: ['maintenance-task', id] });
    addToast('Team assigned', 'success');
    setTeamName('');
  };

  const uploadEvidence = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!afterFile) return;
    setUploading(true);
    try {
      const form = new FormData();
      form.append('after_image', afterFile);
      if (remarks) form.append('remarks', remarks);
      await api.post(`/api/maintenance/${id}/repair-evidence`, form);
      await queryClient.invalidateQueries({ queryKey: ['maintenance-task', id] });
      addToast('Repair evidence uploaded', 'success');
      setAfterFile(null);
      setRemarks('');
    } finally {
      setUploading(false);
    }
  };

  const verifyRepair = async (verification_status: 'VERIFIED' | 'REJECTED') => {
    await api.post(`/api/maintenance/${id}/verify`, { verification_status, remarks });
    await queryClient.invalidateQueries({ queryKey: ['maintenance-task', id] });
    addToast(`Repair marked ${verification_status}`, 'info');
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <Link to="/maintenance" className="rounded-lg border border-slate-200 p-2 dark:border-slate-800">
            <ArrowLeft className="h-4 w-4" />
          </Link>
          <div>
            <h1 className="text-xl font-bold text-slate-900 dark:text-white">
              Maintenance Task #{task.id}
            </h1>
            <p className="text-xs text-slate-500">
              Linked Report:{' '}
              <Link to={`/reports/${task.report_id}`} className="text-amber-600 hover:underline">
                #{task.report_id} — {task.report?.title}
              </Link>
            </p>
          </div>
        </div>
        <div className="flex items-center gap-2">
          <SeverityBadge severity={task.priority} />
          <StatusBadge status={task.status} />
        </div>
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        {/* Before & After Comparison */}
        <Card className="space-y-4">
          <h2 className="text-sm font-semibold">Before &amp; After Repair Verification</h2>
          {latestRepair?.before_image_path && latestRepair?.after_image_path ? (
            <BeforeAfterSlider
              beforeUrl={storageUrl(latestRepair.before_image_path)}
              afterUrl={storageUrl(latestRepair.after_image_path)}
            />
          ) : task.report?.image_path ? (
            <div className="space-y-2">
              <p className="text-xs text-slate-500">Original Damage Image (awaiting repair evidence)</p>
              <img
                src={storageUrl(task.report.image_path)}
                alt="Before repair"
                className="max-h-72 w-full rounded-lg object-contain bg-slate-950"
              />
            </div>
          ) : (
            <p className="text-xs text-slate-500">No imagery available.</p>
          )}

          {isStaff && (
            <form onSubmit={uploadEvidence} className="space-y-3 border-t border-slate-200 pt-4 dark:border-slate-800">
              <p className="text-xs font-semibold">Upload Repaired-Road Evidence</p>
              <input
                type="file"
                accept="image/*"
                onChange={(e) => setAfterFile(e.target.files?.[0] || null)}
                className="text-xs"
              />
              <input
                value={remarks}
                onChange={(e) => setRemarks(e.target.value)}
                placeholder="Inspector / crew remarks..."
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-xs dark:border-slate-700 dark:bg-slate-950"
              />
              <div className="flex flex-wrap gap-2">
                <button
                  type="submit"
                  disabled={!afterFile || uploading}
                  className="inline-flex items-center gap-1.5 rounded-lg bg-slate-900 px-3.5 py-2 text-xs font-semibold text-white disabled:opacity-50 dark:bg-amber-500 dark:text-slate-950"
                >
                  <Upload className="h-3.5 w-3.5" /> {uploading ? 'Uploading...' : 'Upload After Image'}
                </button>
                {latestRepair && (
                  <>
                    <button
                      type="button"
                      onClick={() => verifyRepair('VERIFIED')}
                      className="inline-flex items-center gap-1 rounded-lg bg-emerald-600 px-3 py-2 text-xs font-semibold text-white"
                    >
                      <CheckCircle2 className="h-3.5 w-3.5" /> Verify Repair
                    </button>
                    <button
                      type="button"
                      onClick={() => verifyRepair('REJECTED')}
                      className="inline-flex items-center gap-1 rounded-lg bg-red-600 px-3 py-2 text-xs font-semibold text-white"
                    >
                      <XCircle className="h-3.5 w-3.5" /> Reject
                    </button>
                  </>
                )}
              </div>
            </form>
          )}
        </Card>

        {/* Workflow & Audit History */}
        <div className="space-y-6">
          <Card className="space-y-4">
            <h2 className="text-sm font-semibold">Assignment &amp; Workflow Controls</h2>
            <div className="text-xs space-y-1 text-slate-600 dark:text-slate-300">
              <p>
                <strong>Assigned Team:</strong> {task.assigned_team_name || 'Unassigned'}
              </p>
              <p>
                <strong>Work Description:</strong> {task.work_description || '—'}
              </p>
            </div>

            {isStaff && (
              <>
                <form onSubmit={assignTeam} className="flex gap-2">
                  <input
                    value={teamName}
                    onChange={(e) => setTeamName(e.target.value)}
                    placeholder="Reassign team name..."
                    className="flex-1 rounded-lg border border-slate-300 px-3 py-1.5 text-xs dark:border-slate-700 dark:bg-slate-950"
                  />
                  <button className="rounded-lg border border-slate-300 px-3 py-1.5 text-xs font-medium dark:border-slate-700">
                    Assign
                  </button>
                </form>

                <div>
                  <p className="text-xs font-medium text-slate-500 mb-2">Update Stage</p>
                  <div className="flex flex-wrap gap-1.5">
                    {WORKFLOW.map((st) => (
                      <button
                        key={st}
                        onClick={() => updateStatus(st)}
                        className={`rounded-md border px-2.5 py-1 text-[11px] font-medium ${
                          task.status === st
                            ? 'border-amber-500 bg-amber-50 text-amber-800 dark:bg-amber-950/60 dark:text-amber-300'
                            : 'border-slate-200 dark:border-slate-700'
                        }`}
                      >
                        {st.replace(/_/g, ' ')}
                      </button>
                    ))}
                  </div>
                </div>
              </>
            )}
          </Card>

          <Card className="space-y-3">
            <h2 className="text-sm font-semibold">Audit Status History</h2>
            <div className="space-y-2">
              {(task.status_history ?? []).map((h: any) => (
                <div key={h.id} className="rounded-lg border border-slate-200 px-3 py-2 text-xs dark:border-slate-800">
                  <div className="flex items-center justify-between font-medium">
                    <span>
                      {h.from_status || 'INIT'} → {h.to_status}
                    </span>
                    <span className="text-[11px] text-slate-400">
                      {new Date(h.created_at).toLocaleString()}
                    </span>
                  </div>
                  {h.notes && <p className="mt-1 text-slate-500">{h.notes}</p>}
                </div>
              ))}
            </div>
          </Card>
        </div>
      </div>
    </div>
  );
}
