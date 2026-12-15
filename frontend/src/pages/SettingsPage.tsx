import React, { useState } from 'react';
import { useTheme } from '../context/ThemeContext';
import { useToast } from '../context/ToastContext';
import { Card } from '../components/ui/Card';

export function SettingsPage() {
  const { theme, setTheme } = useTheme();
  const { addToast } = useToast();
  const [notifyCritical, setNotifyCritical] = useState(true);
  const [shareExactGps, setShareExactGps] = useState(true);

  return (
    <div className="space-y-6 max-w-2xl">
      <div>
        <h1 className="text-2xl font-bold text-slate-900 dark:text-white">Application Settings</h1>
        <p className="text-sm text-slate-500">Manage appearance, notifications, and privacy preferences.</p>
      </div>

      <Card className="space-y-4">
        <h2 className="text-sm font-semibold">Theme Appearance</h2>
        <div className="flex gap-3">
          {(['light', 'dark'] as const).map((t) => (
            <button
              key={t}
              onClick={() => setTheme(t)}
              className={`rounded-lg border px-4 py-2 text-xs font-semibold capitalize ${
                theme === t
                  ? 'border-amber-500 bg-amber-50 text-amber-900 dark:bg-amber-950/60 dark:text-amber-200'
                  : 'border-slate-200 dark:border-slate-700'
              }`}
            >
              {t} Mode
            </button>
          ))}
        </div>
      </Card>

      <Card className="space-y-3">
        <h2 className="text-sm font-semibold">Notifications &amp; Privacy</h2>
        <label className="flex items-center justify-between text-sm">
          <span>Alert me on critical road damage updates</span>
          <input type="checkbox" checked={notifyCritical} onChange={(e) => setNotifyCritical(e.target.checked)} />
        </label>
        <label className="flex items-center justify-between text-sm">
          <span>Allow EXIF GPS extraction on uploaded inspection photos</span>
          <input type="checkbox" checked={shareExactGps} onChange={(e) => setShareExactGps(e.target.checked)} />
        </label>
        <button
          onClick={() => addToast('Preferences saved', 'success')}
          className="rounded-lg bg-slate-900 px-4 py-2 text-xs font-semibold text-white dark:bg-amber-500 dark:text-slate-950"
        >
          Save Preferences
        </button>
      </Card>
    </div>
  );
}
