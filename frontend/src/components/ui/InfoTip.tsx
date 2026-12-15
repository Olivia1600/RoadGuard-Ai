import React, { useState } from 'react';
import { HelpCircle } from 'lucide-react';

export function InfoTip({ term, explanation }: { term: string; explanation: string }) {
  const [open, setOpen] = useState(false);

  return (
    <span className="relative inline-flex items-center">
      <button
        type="button"
        onClick={() => setOpen((v) => !v)}
        onMouseEnter={() => setOpen(true)}
        onMouseLeave={() => setOpen(false)}
        aria-label={`Explain ${term}`}
        className="ml-1 inline-flex items-center text-slate-400 hover:text-amber-500 focus:outline-none"
      >
        <HelpCircle className="h-3.5 w-3.5" />
      </button>
      {open && (
        <span
          role="tooltip"
          className="absolute bottom-full left-1/2 z-50 mb-2 w-64 -translate-x-1/2 rounded-lg border border-slate-200 bg-slate-900 p-2.5 text-left text-[11px] font-normal leading-relaxed text-slate-100 shadow-xl dark:border-slate-700"
        >
          <strong className="block text-amber-400 mb-0.5">{term}</strong>
          {explanation}
        </span>
      )}
    </span>
  );
}
