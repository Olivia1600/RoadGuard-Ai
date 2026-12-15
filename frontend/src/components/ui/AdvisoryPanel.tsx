import React, { useState } from 'react';
import { ShieldCheck, Wrench, AlertTriangle, CheckSquare, Square, Clock, Lightbulb } from 'lucide-react';
import { Card } from './Card';

export interface AdvisoryData {
  has_damage: boolean;
  headline: string;
  plain_summary: string;
  response_window: string;
  priority_label: string;
  traffic_action: string;
  citizen_safety: string[];
  repair_steps: string[];
  preventive_measures: string[];
  equipment_checklist: string[];
  uncertainty_note?: string | null;
}

export function AdvisoryPanel({ advisory }: { advisory?: AdvisoryData | null }) {
  const [tab, setTab] = useState<'safety' | 'repair' | 'preventive'>('repair');
  const [checked, setChecked] = useState<Record<string, boolean>>({});

  if (!advisory) return null;

  const toggleItem = (key: string) => {
    setChecked((prev) => ({ ...prev, [key]: !prev[key] }));
  };

  return (
    <Card className="space-y-4 border-amber-200/80 dark:border-amber-900/60">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <span className="inline-flex items-center gap-1.5 rounded-full bg-amber-100 px-2.5 py-0.5 text-[11px] font-semibold text-amber-900 dark:bg-amber-950 dark:text-amber-300">
            <Lightbulb className="h-3.5 w-3.5" /> Recommended Action &amp; Engineering Guidelines
          </span>
          <h3 className="mt-2 text-base font-bold text-slate-900 dark:text-white">{advisory.headline}</h3>
          <p className="mt-1 text-xs text-slate-600 dark:text-slate-300 leading-relaxed">{advisory.plain_summary}</p>
        </div>

        <div className="rounded-lg border border-slate-200 bg-slate-50 px-3 py-2 text-xs dark:border-slate-800 dark:bg-slate-950">
          <div className="flex items-center gap-1.5 font-semibold text-slate-800 dark:text-slate-200">
            <Clock className="h-3.5 w-3.5 text-amber-500" /> Target Response SLA
          </div>
          <p className="mt-0.5 font-medium text-amber-600">{advisory.response_window}</p>
        </div>
      </div>

      {advisory.uncertainty_note && (
        <div className="flex items-start gap-2 rounded-lg border border-amber-300 bg-amber-50 p-3 text-xs text-amber-900 dark:border-amber-800 dark:bg-amber-950/40 dark:text-amber-200">
          <AlertTriangle className="h-4 w-4 shrink-0 mt-0.5 text-amber-600" />
          <span>{advisory.uncertainty_note}</span>
        </div>
      )}

      <div className="rounded-lg border border-slate-200 bg-slate-50 p-3 text-xs dark:border-slate-800 dark:bg-slate-950">
        <strong className="text-slate-900 dark:text-white">Immediate Traffic &amp; Site Measure: </strong>
        <span className="text-slate-600 dark:text-slate-300">{advisory.traffic_action}</span>
      </div>

      {advisory.has_damage && (
        <>
          <div className="flex flex-wrap gap-2 border-b border-slate-200 pb-2 dark:border-slate-800">
            <button
              type="button"
              onClick={() => setTab('repair')}
              className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-semibold transition-colors ${
                tab === 'repair'
                  ? 'bg-slate-900 text-white dark:bg-amber-500 dark:text-slate-950'
                  : 'text-slate-600 hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-slate-800'
              }`}
            >
              <Wrench className="h-3.5 w-3.5" /> Step-by-Step Repair
            </button>
            <button
              type="button"
              onClick={() => setTab('safety')}
              className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-semibold transition-colors ${
                tab === 'safety'
                  ? 'bg-slate-900 text-white dark:bg-amber-500 dark:text-slate-950'
                  : 'text-slate-600 hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-slate-800'
              }`}
            >
              <ShieldCheck className="h-3.5 w-3.5" /> Citizen &amp; Road Safety
            </button>
            <button
              type="button"
              onClick={() => setTab('preventive')}
              className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-semibold transition-colors ${
                tab === 'preventive'
                  ? 'bg-slate-900 text-white dark:bg-amber-500 dark:text-slate-950'
                  : 'text-slate-600 hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-slate-800'
              }`}
            >
              <Lightbulb className="h-3.5 w-3.5" /> Preventive &amp; Root-Cause
            </button>
          </div>

          <div className="space-y-2">
            {tab === 'repair' &&
              advisory.repair_steps.map((step, i) => {
                const key = `r-${i}`;
                return (
                  <button
                    key={key}
                    type="button"
                    onClick={() => toggleItem(key)}
                    className="flex w-full items-start gap-2.5 rounded-lg border border-slate-200 p-2.5 text-left text-xs hover:bg-slate-50 dark:border-slate-800 dark:hover:bg-slate-800/40"
                  >
                    {checked[key] ? (
                      <CheckSquare className="h-4 w-4 shrink-0 text-emerald-600 mt-0.5" />
                    ) : (
                      <Square className="h-4 w-4 shrink-0 text-slate-400 mt-0.5" />
                    )}
                    <span className={checked[key] ? 'line-through text-slate-400' : 'text-slate-700 dark:text-slate-200'}>
                      {step}
                    </span>
                  </button>
                );
              })}

            {tab === 'safety' &&
              advisory.citizen_safety.map((item, i) => (
                <div key={i} className="rounded-lg border border-slate-200 p-2.5 text-xs text-slate-700 dark:border-slate-800 dark:text-slate-200">
                  • {item}
                </div>
              ))}

            {tab === 'preventive' && (
              <div className="space-y-3">
                {advisory.preventive_measures.map((item, i) => (
                  <div key={i} className="rounded-lg border border-slate-200 p-2.5 text-xs text-slate-700 dark:border-slate-800 dark:text-slate-200">
                    • {item}
                  </div>
                ))}
                {advisory.equipment_checklist.length > 0 && (
                  <div className="pt-1">
                    <p className="text-[11px] font-semibold text-slate-500 mb-1.5">Recommended Crew Equipment:</p>
                    <div className="flex flex-wrap gap-1.5">
                      {advisory.equipment_checklist.map((eq) => (
                        <span
                          key={eq}
                          className="rounded-md border border-slate-200 bg-slate-100 px-2 py-0.5 text-[11px] text-slate-700 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-300"
                        >
                          {eq}
                        </span>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            )}
          </div>
        </>
      )}
    </Card>
  );
}
