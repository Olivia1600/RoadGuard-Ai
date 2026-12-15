import React from 'react';
import { useQuery } from '@tanstack/react-query';
import { api } from '../services/api';
import { Card, Skeleton } from '../components/ui/Card';

export function DictionaryPage() {
  const { data: categories = [], isLoading } = useQuery({
    queryKey: ['damage-categories'],
    queryFn: async () => (await api.get('/api/research/categories')).data,
  });

  if (isLoading) return <Skeleton className="h-72" />;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900 dark:text-white">Road Damage Taxonomy &amp; Guide</h1>
        <p className="text-sm text-slate-500">
          Standardized pavement defect classes aligned with the RDD2022 benchmark.
        </p>
      </div>

      <div className="grid gap-5 md:grid-cols-2 lg:grid-cols-3">
        {categories.map((cat: any) => (
          <Card key={cat.id} className="space-y-3">
            <div className="flex items-center justify-between">
              <h2 className="text-base font-bold text-slate-900 dark:text-white">{cat.name}</h2>
              <span className="rounded bg-slate-100 px-2 py-0.5 text-xs font-mono dark:bg-slate-800">
                Weight {cat.severity_weight}x
              </span>
            </div>
            <p className="text-sm text-slate-600 dark:text-slate-300 leading-relaxed">{cat.description}</p>
            {cat.repair_guidance && (
              <div className="rounded-lg bg-slate-50 p-3 text-xs text-slate-600 dark:bg-slate-800/60 dark:text-slate-300">
                <strong className="block text-slate-900 dark:text-white mb-1">Standard Repair Guidance</strong>
                {cat.repair_guidance}
              </div>
            )}
          </Card>
        ))}
      </div>
    </div>
  );
}
