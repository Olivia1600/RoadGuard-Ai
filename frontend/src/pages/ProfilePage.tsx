import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { api } from '../services/api';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';
import { Card } from '../components/ui/Card';
import { SeverityBadge, StatusBadge } from '../components/ui/Badge';

export function ProfilePage() {
  const { user, refreshUser } = useAuth();
  const { addToast } = useToast();
  const [fullName, setFullName] = useState(user?.full_name || '');
  const [phone, setPhone] = useState(user?.phone || '');
  const [currentPassword, setCurrentPassword] = useState('');
  const [newPassword, setNewPassword] = useState('');

  const { data: myReports } = useQuery({
    queryKey: ['my-reports'],
    queryFn: async () => (await api.get('/api/reports', { params: { mine_only: true, page_size: 10 } })).data,
  });

  const saveProfile = async (e: React.FormEvent) => {
    e.preventDefault();
    await api.put('/api/auth/me', { full_name: fullName, phone });
    await refreshUser();
    addToast('Profile updated', 'success');
  };

  const changePassword = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await api.post('/api/auth/change-password', { current_password: currentPassword, new_password: newPassword });
      addToast('Password changed', 'success');
      setCurrentPassword('');
      setNewPassword('');
    } catch (err: any) {
      addToast(err.response?.data?.detail || 'Password update failed', 'error');
    }
  };

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold text-slate-900 dark:text-white">User Profile</h1>

      <div className="grid gap-6 lg:grid-cols-2">
        <Card>
          <h2 className="text-sm font-semibold mb-4">Account Details</h2>
          <form onSubmit={saveProfile} className="space-y-4">
            <div>
              <label className="block text-xs text-slate-500">Email</label>
              <input disabled value={user?.email || ''} className="mt-1 w-full rounded-lg border border-slate-200 bg-slate-100 px-3 py-2 text-sm dark:border-slate-800 dark:bg-slate-800" />
            </div>
            <div>
              <label className="block text-xs text-slate-500">Full Name</label>
              <input value={fullName} onChange={(e) => setFullName(e.target.value)} className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-950" />
            </div>
            <div>
              <label className="block text-xs text-slate-500">Phone</label>
              <input value={phone} onChange={(e) => setPhone(e.target.value)} className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-950" />
            </div>
            <button className="rounded-lg bg-slate-900 px-4 py-2 text-xs font-semibold text-white dark:bg-amber-500 dark:text-slate-950">
              Save Changes
            </button>
          </form>
        </Card>

        <Card>
          <h2 className="text-sm font-semibold mb-4">Change Password</h2>
          <form onSubmit={changePassword} className="space-y-4">
            <input
              type="password"
              required
              value={currentPassword}
              onChange={(e) => setCurrentPassword(e.target.value)}
              placeholder="Current password"
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-950"
            />
            <input
              type="password"
              required
              minLength={8}
              value={newPassword}
              onChange={(e) => setNewPassword(e.target.value)}
              placeholder="New password (min 8 chars)"
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-950"
            />
            <button className="rounded-lg border border-slate-300 px-4 py-2 text-xs font-semibold dark:border-slate-700">
              Update Password
            </button>
          </form>
        </Card>
      </div>

      <Card>
        <h2 className="text-sm font-semibold mb-3">My Submitted Reports</h2>
        <div className="space-y-2">
          {(myReports?.items ?? []).map((r: any) => (
            <Link
              key={r.id}
              to={`/reports/${r.id}`}
              className="flex items-center justify-between rounded-lg border border-slate-200 px-3 py-2.5 text-xs hover:bg-slate-50 dark:border-slate-800 dark:hover:bg-slate-800/50"
            >
              <span className="font-medium">{r.title}</span>
              <div className="flex items-center gap-2">
                <SeverityBadge severity={r.severity_estimate} />
                <StatusBadge status={r.damage_status} />
              </div>
            </Link>
          ))}
        </div>
      </Card>
    </div>
  );
}
