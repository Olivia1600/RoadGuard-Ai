import React from 'react';
import { Link } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { motion } from 'framer-motion';
import {
  ShieldAlert,
  ScanSearch,
  MapPin,
  Wrench,
  FlaskConical,
  ArrowRight,
  CheckCircle2,
  Cpu,
  Database,
  Layers,
} from 'lucide-react';
import { api } from '../services/api';
import { useAuth } from '../context/AuthContext';

export function LandingPage() {
  const { user } = useAuth();
  const { data: stats } = useQuery({
    queryKey: ['public-stats'],
    queryFn: async () => (await api.get('/api/dashboard/public-stats')).data,
  });

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100">
      {/* Header */}
      <header className="border-b border-slate-800/80 bg-slate-950/80 backdrop-blur-md sticky top-0 z-40">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-6 py-4">
          <div className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-amber-500 text-slate-950">
              <ShieldAlert className="h-5 w-5" />
            </div>
            <span className="text-base font-bold tracking-tight text-white">RoadGuard AI</span>
          </div>
          <div className="flex items-center gap-4">
            <Link to="/dictionary" className="hidden text-sm text-slate-300 hover:text-white sm:inline">
              Damage Guide
            </Link>
            {user ? (
              <Link
                to="/dashboard"
                className="rounded-lg bg-amber-500 px-4 py-2 text-sm font-semibold text-slate-950 hover:bg-amber-400"
              >
                Open Dashboard
              </Link>
            ) : (
              <>
                <Link to="/login" className="text-sm font-medium text-slate-300 hover:text-white">
                  Sign In
                </Link>
                <Link
                  to="/register"
                  className="rounded-lg bg-amber-500 px-4 py-2 text-sm font-semibold text-slate-950 hover:bg-amber-400"
                >
                  Get Started
                </Link>
              </>
            )}
          </div>
        </div>
      </header>

      {/* Hero */}
      <section className="mx-auto max-w-7xl px-6 pt-20 pb-16">
        <motion.div
          initial={{ opacity: 0, y: 12 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.4 }}
          className="max-w-3xl"
        >
          <span className="inline-flex items-center gap-2 rounded-full border border-slate-800 bg-slate-900 px-3 py-1 text-xs font-medium text-amber-400">
            Computer Vision + Geospatial Infrastructure Management
          </span>
          <h1 className="mt-5 text-4xl font-bold tracking-tight text-white sm:text-5xl lg:text-6xl">
            Automated Road Damage Detection &amp; Maintenance Intelligence
          </h1>
          <p className="mt-5 text-lg text-slate-400 leading-relaxed">
            RoadGuard AI combines YOLO-based pavement defect detection, explainable visual severity estimation,
            duplicate report clustering, and end-to-end municipal repair verification on one unified GIS platform.
          </p>
          <div className="mt-8 flex flex-wrap gap-4">
            <Link
              to={user ? '/detect' : '/login'}
              className="inline-flex items-center gap-2 rounded-lg bg-amber-500 px-5 py-3 text-sm font-semibold text-slate-950 hover:bg-amber-400"
            >
              Launch AI Workspace <ArrowRight className="h-4 w-4" />
            </Link>
            <Link
              to={user ? '/map' : '/register'}
              className="inline-flex items-center gap-2 rounded-lg border border-slate-700 bg-slate-900 px-5 py-3 text-sm font-semibold text-white hover:bg-slate-800"
            >
              Explore GIS Map
            </Link>
          </div>
        </motion.div>

        {/* Live Backend Stats */}
        <div className="mt-16 grid grid-cols-2 gap-4 sm:grid-cols-4">
          {[
            { label: 'Road Reports Logged', value: stats?.total_reports ?? '—' },
            { label: 'Damage Detections', value: stats?.total_detections ?? '—' },
            { label: 'Completed Repairs', value: stats?.completed_repairs ?? '—' },
            { label: 'Active Platform Users', value: stats?.active_users ?? '—' },
          ].map((stat) => (
            <div key={stat.label} className="rounded-xl border border-slate-800 bg-slate-900/70 p-5">
              <p className="text-2xl font-bold text-white">{stat.value}</p>
              <p className="mt-1 text-xs text-slate-400">{stat.label}</p>
            </div>
          ))}
        </div>
      </section>

      {/* Core Modules */}
      <section className="border-t border-slate-800/80 bg-slate-900/40 py-16">
        <div className="mx-auto max-w-7xl px-6">
          <h2 className="text-2xl font-bold text-white">Three Integrated Platform Pillars</h2>
          <div className="mt-8 grid gap-6 md:grid-cols-3">
            {[
              {
                icon: ScanSearch,
                title: 'AI Vision Detection',
                desc: 'Upload road images, batch inspections, road-survey videos, or live camera feeds to detect potholes and longitudinal, transverse, and alligator cracks.',
              },
              {
                icon: MapPin,
                title: 'Geospatial GIS Monitoring',
                desc: 'Pinpoint defects with GPS coordinates, reverse geocoding, severity-coded markers, spatial clustering, and perceptual-hash duplicate detection.',
              },
              {
                icon: Wrench,
                title: 'Maintenance & Verification',
                desc: 'Track repairs across an 8-stage workflow from inspection to team assignment, before-and-after image comparison, and audit-logged sign-off.',
              },
            ].map((item) => {
              const Icon = item.icon;
              return (
                <div key={item.title} className="rounded-xl border border-slate-800 bg-slate-900 p-6">
                  <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-slate-800 text-amber-400">
                    <Icon className="h-5 w-5" />
                  </div>
                  <h3 className="mt-4 text-base font-semibold text-white">{item.title}</h3>
                  <p className="mt-2 text-sm text-slate-400 leading-relaxed">{item.desc}</p>
                </div>
              );
            })}
          </div>
        </div>
      </section>

      {/* Technology Stack */}
      <section className="border-t border-slate-800/80 py-16">
        <div className="mx-auto max-w-7xl px-6">
          <h2 className="text-2xl font-bold text-white">Research-Grade Architecture</h2>
          <div className="mt-8 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {[
              { icon: Cpu, title: 'Ultralytics YOLO + PyTorch', sub: 'RDD2022 training & evaluation' },
              { icon: Layers, title: 'FastAPI + WebSockets', sub: 'Async REST & live frame inference' },
              { icon: Database, title: 'PostgreSQL / PostGIS', sub: 'Spatial indexing + SQLite fallback' },
              { icon: FlaskConical, title: 'Reproducible Benchmarks', sub: 'Precision, Recall, mAP@50, Latency' },
            ].map((t) => {
              const Icon = t.icon;
              return (
                <div key={t.title} className="flex items-start gap-3 rounded-xl border border-slate-800 bg-slate-900/60 p-4">
                  <Icon className="h-5 w-5 text-amber-400 shrink-0 mt-0.5" />
                  <div>
                    <p className="text-sm font-semibold text-white">{t.title}</p>
                    <p className="text-xs text-slate-400 mt-0.5">{t.sub}</p>
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer className="border-t border-slate-800 py-8 text-center text-xs text-slate-500">
        RoadGuard AI — MCA Major Project • Computer Vision, Geospatial Analytics &amp; Road Maintenance Management
      </footer>
    </div>
  );
}
