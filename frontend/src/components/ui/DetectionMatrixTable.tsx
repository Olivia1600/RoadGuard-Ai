import React from 'react';
import { Card } from './Card';
import { SeverityBadge } from './Badge';
import { InfoTip } from './InfoTip';

const SEVERITY_RESOLUTION: Record<string, string> = {
  CRITICAL: 'Emergency barricade (<24h) + full-depth saw-cut, tack coat & hot-mix asphalt compaction',
  HIGH: 'Priority crew (24–72h) + perimeter squaring, moisture removal & hot-mix asphalt patch',
  MEDIUM: 'Scheduled patch (7 days) + clean cavity, emulsion tack & compacted asphalt fill',
  LOW: 'Preventive sealing (14–30 days) + cold-patch / rubberized crack seal & drainage check',
};

export function DetectionMatrixTable({
  detections = [],
  matrix,
}: {
  detections: any[];
  matrix?: any;
}) {
  if (!detections || detections.length === 0) return null;

  const counts = matrix?.severity_counts || {
    CRITICAL: detections.filter((d) => d.severity === 'CRITICAL').length,
    HIGH: detections.filter((d) => d.severity === 'HIGH').length,
    MEDIUM: detections.filter((d) => d.severity === 'MEDIUM').length,
    LOW: detections.filter((d) => d.severity === 'LOW').length,
  };

  return (
    <Card className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h3 className="text-sm font-bold text-slate-900 dark:text-white flex items-center">
            Multi-Metric Detection &amp; Severity Matrix
            <InfoTip
              term="Multi-Metric Severity Matrix"
              explanation="Every detected defect is scored (0–100) using Bounding-Box Area %, Interior Darkness Contrast, Edge Roughness, Category Weight, and Model Confidence."
            />
          </h3>
          <p className="text-xs text-slate-500">
            Total Detected: <strong>{detections.length}</strong>
            {matrix?.total_damaged_area_pct != null && (
              <> • Damaged Area: <strong>{matrix.total_damaged_area_pct}%</strong></>
            )}
            {matrix?.avg_confidence != null && (
              <> • Avg Confidence: <strong>{(matrix.avg_confidence * 100).toFixed(1)}%</strong></>
            )}
          </p>
        </div>

        <div className="flex flex-wrap gap-2 text-xs">
          {(['CRITICAL', 'HIGH', 'MEDIUM', 'LOW'] as const).map((sev) => (
            <span
              key={sev}
              className="inline-flex items-center gap-1.5 rounded-md border border-slate-200 px-2.5 py-1 dark:border-slate-800"
            >
              <SeverityBadge severity={sev} />
              <strong className="text-slate-900 dark:text-white">{counts[sev] ?? 0}</strong>
            </span>
          ))}
        </div>
      </div>

      <div className="overflow-x-auto">
        <table className="w-full text-left text-xs">
          <thead className="border-b border-slate-200 text-slate-500 dark:border-slate-800">
            <tr>
              <th className="py-2 pr-3">#</th>
              <th className="py-2 pr-3">Defect</th>
              <th className="py-2 pr-3">Area %</th>
              <th className="py-2 pr-3">Contrast</th>
              <th className="py-2 pr-3">Roughness</th>
              <th className="py-2 pr-3">Confidence</th>
              <th className="py-2 pr-3">Score</th>
              <th className="py-2 pr-3">Severity</th>
              <th className="py-2">Suggested Resolution</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
            {detections.map((d, idx) => {
              const m = d.severity_metrics || {};
              return (
                <tr key={idx}>
                  <td className="py-2.5 pr-3 font-mono font-semibold">#{idx + 1}</td>
                  <td className="py-2.5 pr-3 capitalize font-medium">
                    {(d.damage_category || 'pothole').replace(/_/g, ' ')}
                  </td>
                  <td className="py-2.5 pr-3 font-mono">
                    {m.area_ratio_pct != null ? `${m.area_ratio_pct}%` : '—'}
                  </td>
                  <td className="py-2.5 pr-3 font-mono">
                    {m.darkness_contrast != null ? m.darkness_contrast.toFixed(2) : '—'}
                  </td>
                  <td className="py-2.5 pr-3 font-mono">
                    {m.edge_roughness != null ? m.edge_roughness.toFixed(2) : '—'}
                  </td>
                  <td className="py-2.5 pr-3 font-mono">{(d.confidence * 100).toFixed(1)}%</td>
                  <td className="py-2.5 pr-3 font-mono font-semibold">
                    {m.composite_score != null ? `${m.composite_score}/100` : d.severity_score ? `${d.severity_score}/100` : '—'}
                  </td>
                  <td className="py-2.5 pr-3">
                    <SeverityBadge severity={d.severity} />
                  </td>
                  <td className="py-2.5 text-slate-600 dark:text-slate-300 max-w-xs">
                    {SEVERITY_RESOLUTION[d.severity] || SEVERITY_RESOLUTION.MEDIUM}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </Card>
  );
}
