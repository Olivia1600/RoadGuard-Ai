import React, { useState } from 'react';

interface BeforeAfterSliderProps {
  beforeUrl: string;
  afterUrl: string;
  beforeLabel?: string;
  afterLabel?: string;
}

export function BeforeAfterSlider({
  beforeUrl,
  afterUrl,
  beforeLabel = 'Before Repair',
  afterLabel = 'After Repair',
}: BeforeAfterSliderProps) {
  const [position, setPosition] = useState(50);

  return (
    <div className="space-y-3">
      <div className="relative h-72 w-full overflow-hidden rounded-xl border border-slate-200 bg-slate-900 dark:border-slate-800 select-none">
        <img src={afterUrl} alt={afterLabel} className="absolute inset-0 h-full w-full object-cover" />
        <div
          className="absolute inset-0 overflow-hidden"
          style={{ clipPath: `inset(0 ${100 - position}% 0 0)` }}
        >
          <img src={beforeUrl} alt={beforeLabel} className="h-full w-full object-cover" />
        </div>
        <div
          className="absolute inset-y-0 w-0.5 bg-white shadow-md"
          style={{ left: `${position}%` }}
        >
          <div className="absolute top-1/2 -left-3.5 flex h-7 w-7 -translate-y-1/2 items-center justify-center rounded-full border border-slate-300 bg-white text-xs font-bold text-slate-900 shadow">
            ↔
          </div>
        </div>
        <span className="absolute top-3 left-3 rounded bg-slate-950/75 px-2 py-0.5 text-xs font-medium text-white">
          {beforeLabel}
        </span>
        <span className="absolute top-3 right-3 rounded bg-emerald-700/85 px-2 py-0.5 text-xs font-medium text-white">
          {afterLabel}
        </span>
      </div>
      <input
        type="range"
        min={0}
        max={100}
        value={position}
        onChange={(e) => setPosition(Number(e.target.value))}
        aria-label="Before and after comparison slider"
        className="w-full accent-amber-500"
      />
    </div>
  );
}
