import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { api } from '../services/api';
import { useToast } from '../context/ToastContext';

export function ForgotPasswordPage() {
  const { addToast } = useToast();
  const [email, setEmail] = useState('');
  const [token, setToken] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [step, setStep] = useState<'request' | 'reset' | 'done'>('request');

  const requestReset = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      const { data } = await api.post('/api/auth/forgot-password', { email });
      if (data.dev_reset_token) {
        setToken(data.dev_reset_token);
      }
      addToast(data.message, 'info');
      setStep('reset');
    } catch {
      addToast('Failed to request password reset.', 'error');
    }
  };

  const confirmReset = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await api.post('/api/auth/reset-password', { token, new_password: newPassword });
      addToast('Password reset successful.', 'success');
      setStep('done');
    } catch (err: any) {
      addToast(err.response?.data?.detail || 'Reset failed.', 'error');
    }
  };

  return (
    <div className="flex min-h-screen items-center justify-center bg-slate-50 px-4 dark:bg-slate-950">
      <div className="w-full max-w-md rounded-2xl border border-slate-200 bg-white p-8 shadow-sm dark:border-slate-800 dark:bg-slate-900">
        <h1 className="text-xl font-bold text-slate-900 dark:text-white">Reset Password</h1>

        {step === 'request' && (
          <form onSubmit={requestReset} className="mt-5 space-y-4">
            <p className="text-sm text-slate-500">Enter your registered email to generate a reset token.</p>
            <input
              type="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="you@example.com"
              className="w-full rounded-lg border border-slate-300 px-3.5 py-2 text-sm dark:border-slate-700 dark:bg-slate-950"
            />
            <button className="w-full rounded-lg bg-slate-900 py-2.5 text-sm font-semibold text-white dark:bg-amber-500 dark:text-slate-950">
              Send Reset Token
            </button>
          </form>
        )}

        {step === 'reset' && (
          <form onSubmit={confirmReset} className="mt-5 space-y-4">
            <div>
              <label className="block text-xs font-medium text-slate-600 dark:text-slate-300">Reset Token</label>
              <input
                required
                value={token}
                onChange={(e) => setToken(e.target.value)}
                className="mt-1 w-full rounded-lg border border-slate-300 px-3.5 py-2 text-xs font-mono dark:border-slate-700 dark:bg-slate-950"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-600 dark:text-slate-300">New Password</label>
              <input
                type="password"
                required
                minLength={8}
                value={newPassword}
                onChange={(e) => setNewPassword(e.target.value)}
                className="mt-1 w-full rounded-lg border border-slate-300 px-3.5 py-2 text-sm dark:border-slate-700 dark:bg-slate-950"
              />
            </div>
            <button className="w-full rounded-lg bg-slate-900 py-2.5 text-sm font-semibold text-white dark:bg-amber-500 dark:text-slate-950">
              Update Password
            </button>
          </form>
        )}

        {step === 'done' && (
          <div className="mt-5 space-y-4">
            <p className="text-sm text-emerald-600">Your password has been updated.</p>
            <Link
              to="/login"
              className="block w-full rounded-lg bg-amber-500 py-2.5 text-center text-sm font-semibold text-slate-950"
            >
              Return to Sign In
            </Link>
          </div>
        )}

        <p className="mt-6 text-center text-xs text-slate-500">
          <Link to="/login" className="text-amber-600 hover:underline">
            Back to Sign In
          </Link>
        </p>
      </div>
    </div>
  );
}
