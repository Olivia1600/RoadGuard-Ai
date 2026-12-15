import React, { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid, Legend } from 'recharts';
import { Info } from 'lucide-react';
import { api } from '../services/api';
import { Card, Skeleton } from '../components/ui/Card';
import { InfoTip } from '../components/ui/InfoTip';

const CLASSES = ['Longitudinal', 'Transverse', 'Alligator', 'Pothole'];

export function ResearchPage() {
  const [selectedExpId, setSelectedExpId] = useState<number | null>(null);

  const { data: metrics, isLoading } = useQuery({
    queryKey: ['research-metrics'],
    queryFn: async () => (await api.get('/api/research/metrics')).data,
  });

  if (isLoading) return <Skeleton className="h-96" />;

  const experiments = metrics?.comparison ?? [];
  const activeExp = experiments.find((e: any) => e.id === selectedExpId) || experiments[0];

  const chartData = experiments.map((e: any) => ({
    name: `${e.model_label} (${e.experiment_type})`,
    Precision: Number((e.precision * 100).toFixed(1)),
    Recall: Number((e.recall * 100).toFixed(1)),
    F1: Number((e.f1_score * 100).toFixed(1)),
    mAP50: Number((e.map50 * 100).toFixed(1)),
  }));

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900 dark:text-white">Research &amp; Model Evaluation</h1>
        <p className="text-sm text-slate-500">
          Compare YOLO architectures, small-pothole improvements, and environmental robustness experiments.
        </p>
      </div>

      {metrics?.has_sample_demo_data && (
        <div className="flex items-start gap-3 rounded-xl border border-amber-300 bg-amber-50 p-4 text-xs text-amber-900 dark:border-amber-800 dark:bg-amber-950/40 dark:text-amber-200">
          <Info className="h-4 w-4 shrink-0 mt-0.5 text-amber-600" />
          <span>
            Records tagged <strong>Sample Demo</strong> are seeded demonstration benchmarks. Run{' '}
            <code>ml/scripts/evaluate.py</code> on your trained weights and post results to{' '}
            <code>/api/research/experiments</code> to record live experimental measurements.
          </span>
        </div>
      )}

      {activeExp && (
        <div className="grid gap-4 sm:grid-cols-3 lg:grid-cols-6">
          {[
            {
              label: 'Precision',
              value: `${(activeExp.precision * 100).toFixed(1)}%`,
              tip: 'Out of all potholes the AI predicted, how many were truly potholes (low false alarms).',
            },
            {
              label: 'Recall',
              value: `${(activeExp.recall * 100).toFixed(1)}%`,
              tip: 'Out of all real potholes in the validation set, how many the AI successfully found.',
            },
            {
              label: 'F1-Score',
              value: `${(activeExp.f1_score * 100).toFixed(1)}%`,
              tip: 'Balanced harmonic mean of Precision and Recall.',
            },
            {
              label: 'mAP@50',
              value: `${(activeExp.map50 * 100).toFixed(1)}%`,
              tip: 'Mean Average Precision at 50% bounding-box overlap (IoU >= 0.50). Standard YOLO accuracy benchmark.',
            },
            {
              label: 'mAP@50-95',
              value: `${(activeExp.map50_95 * 100).toFixed(1)}%`,
              tip: 'Strict average precision across overlap thresholds from 50% to 95%.',
            },
            {
              label: 'Latency',
              value: `${activeExp.inference_latency} ms`,
              tip: 'Time taken by the model to process a single road image.',
            },
          ].map((m) => (
            <Card key={m.label} className="p-4">
              <p className="flex items-center text-xs text-slate-500">
                {m.label}
                <InfoTip term={m.label} explanation={m.tip} />
              </p>
              <p className="mt-1 text-xl font-bold">{m.value}</p>
            </Card>
          ))}
        </div>
      )}

      <div className="grid gap-6 lg:grid-cols-2">
        <Card>
          <h2 className="text-sm font-semibold mb-4">Model Comparison (%)</h2>
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={chartData}>
                <CartesianGrid strokeDasharray="3 3" opacity={0.2} />
                <XAxis dataKey="name" tick={{ fontSize: 10 }} />
                <YAxis domain={[0, 100]} />
                <Tooltip />
                <Legend />
                <Bar dataKey="Precision" fill="#0f172a" />
                <Bar dataKey="Recall" fill="#3b82f6" />
                <Bar dataKey="F1" fill="#f59e0b" />
                <Bar dataKey="mAP50" fill="#10b981" />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Card>

        <Card>
          <h2 className="text-sm font-semibold mb-4">
            Confusion Matrix {activeExp ? `— ${activeExp.model_label}` : ''}
          </h2>
          {activeExp?.confusion_matrix ? (
            <div className="overflow-x-auto">
              <table className="w-full text-center text-xs border-collapse">
                <thead>
                  <tr>
                    <th className="p-2 text-left text-slate-500">True \ Pred</th>
                    {CLASSES.map((c) => (
                      <th key={c} className="p-2 font-semibold">{c}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {activeExp.confusion_matrix.map((row: number[], rIdx: number) => (
                    <tr key={rIdx} className="border-t border-slate-200 dark:border-slate-800">
                      <td className="p-2 text-left font-semibold">{CLASSES[rIdx]}</td>
                      {row.map((val: number, cIdx: number) => (
                        <td
                          key={cIdx}
                          className={`p-2 font-mono ${
                            rIdx === cIdx
                              ? 'bg-emerald-50 font-bold text-emerald-700 dark:bg-emerald-950/50 dark:text-emerald-300'
                              : 'text-slate-600 dark:text-slate-400'
                          }`}
                        >
                          {val}
                        </td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : (
            <p className="text-xs text-slate-500">No confusion matrix recorded for this experiment.</p>
          )}
        </Card>
      </div>

      <Card className="overflow-x-auto">
        <h2 className="text-sm font-semibold mb-3">Experiment History (Select row to inspect)</h2>
        <table className="w-full text-left text-xs">
          <thead className="border-b border-slate-200 text-slate-500 dark:border-slate-800">
            <tr>
              <th className="py-2 pr-4">Model</th>
              <th className="py-2 pr-4">Experiment</th>
              <th className="py-2 pr-4">mAP@50</th>
              <th className="py-2 pr-4">F1</th>
              <th className="py-2 pr-4">Latency</th>
              <th className="py-2">Origin</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
            {experiments.map((e: any) => (
              <tr
                key={e.id}
                onClick={() => setSelectedExpId(e.id)}
                className={`cursor-pointer hover:bg-slate-50 dark:hover:bg-slate-800/50 ${
                  activeExp?.id === e.id ? 'bg-amber-50/60 dark:bg-amber-950/20' : ''
                }`}
              >
                <td className="py-2.5 pr-4 font-semibold">{e.model_label}</td>
                <td className="py-2.5 pr-4">{e.experiment_type}</td>
                <td className="py-2.5 pr-4">{(e.map50 * 100).toFixed(1)}%</td>
                <td className="py-2.5 pr-4">{(e.f1_score * 100).toFixed(1)}%</td>
                <td className="py-2.5 pr-4">{e.inference_latency} ms</td>
                <td className="py-2.5">
                  {e.is_sample_demo ? (
                    <span className="rounded bg-amber-100 px-2 py-0.5 text-[10px] font-semibold text-amber-800 dark:bg-amber-950 dark:text-amber-300">
                      Sample Demo
                    </span>
                  ) : (
                    <span className="rounded bg-emerald-100 px-2 py-0.5 text-[10px] font-semibold text-emerald-800">
                      Measured
                    </span>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </Card>
    </div>
  );
}
