import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import {
  Upload,
  Image as ImageIcon,
  Video as VideoIcon,
  Layers,
  MapPin,
  Download,
  AlertTriangle,
  CheckCircle2,
  Info,
  Sparkles,
  Cpu,
} from 'lucide-react';
import { api, storageUrl } from '../services/api';
import { Card } from '../components/ui/Card';
import { SeverityBadge } from '../components/ui/Badge';
import { InfoTip } from '../components/ui/InfoTip';
import { AdvisoryPanel } from '../components/ui/AdvisoryPanel';
import { DetectionMatrixTable } from '../components/ui/DetectionMatrixTable';
import { useToast } from '../context/ToastContext';

type Mode = 'image' | 'batch' | 'video';

export function DetectPage() {
  const { addToast } = useToast();
  const [mode, setMode] = useState<Mode>('image');
  const [files, setFiles] = useState<File[]>([]);
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [confThreshold, setConfThreshold] = useState(0.25);
  const [sampleFps, setSampleFps] = useState(2.0);
  const [title, setTitle] = useState('');
  const [roadName, setRoadName] = useState('');
  const [latitude, setLatitude] = useState('');
  const [longitude, setLongitude] = useState('');
  const [extractExif, setExtractExif] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [result, setResult] = useState<any>(null);

  const { data: modelStatus } = useQuery({
    queryKey: ['model-status'],
    queryFn: async () => (await api.get('/api/detection/model-status')).data,
  });

  const { data: sampleImages = [] } = useQuery({
    queryKey: ['sample-images'],
    queryFn: async () => (await api.get('/api/detection/sample-images')).data,
  });

  const handleFileChange = (selected: FileList | null) => {
    if (!selected || selected.length === 0) return;
    const arr = Array.from(selected);
    setFiles(arr);
    setResult(null);
    if (mode !== 'batch') {
      setPreviewUrl(URL.createObjectURL(arr[0]));
    } else {
      setPreviewUrl(null);
    }
  };

  const loadSamplePhoto = async (sample: { filename: string; label: string; url: string }) => {
    try {
      const resp = await fetch(sample.url);
      const blob = await resp.blob();
      const file = new File([blob], sample.filename, { type: blob.type || 'image/jpeg' });
      setMode('image');
      setFiles([file]);
      setPreviewUrl(URL.createObjectURL(file));
      setResult(null);
      addToast(`Loaded ${sample.label}. Click "Run AI Detection" to analyze.`, 'info');
    } catch {
      addToast('Could not load sample photo.', 'error');
    }
  };

  const captureGps = () => {
    if (!navigator.geolocation) {
      addToast('Browser geolocation is not supported.', 'error');
      return;
    }
    navigator.geolocation.getCurrentPosition(
      async (pos) => {
        const lat = pos.coords.latitude.toFixed(6);
        const lon = pos.coords.longitude.toFixed(6);
        setLatitude(lat);
        setLongitude(lon);
        addToast('GPS coordinates captured', 'success');
        try {
          const { data } = await api.post('/api/map/reverse-geocode', {
            latitude: Number(lat),
            longitude: Number(lon),
          });
          if (data.road && !roadName) setRoadName(data.road);
        } catch {
          // ignore geocode failure
        }
      },
      () => addToast('Location permission denied.', 'error')
    );
  };

  const runDetection = async () => {
    if (files.length === 0) {
      addToast('Please select an image, sample photo, or video first.', 'error');
      return;
    }
    setSubmitting(true);
    setResult(null);
    try {
      if (mode === 'image') {
        const form = new FormData();
        form.append('file', files[0]);
        form.append('conf_threshold', String(confThreshold));
        if (title) form.append('title', title);
        const { data } = await api.post('/api/detection/image', form);
        setResult({ type: 'image', data });
        addToast(data.message || 'Image processed', data.model_available ? 'success' : 'info');
      } else if (mode === 'batch') {
        const form = new FormData();
        files.forEach((f) => form.append('files', f));
        form.append('conf_threshold', String(confThreshold));
        const { data } = await api.post('/api/detection/batch', form);
        setResult({ type: 'batch', data });
        addToast(`Processed ${data.processed} image(s)`, 'success');
      } else {
        const form = new FormData();
        form.append('file', files[0]);
        form.append('sample_rate_fps', String(sampleFps));
        form.append('conf_threshold', String(confThreshold));
        const { data } = await api.post('/api/detection/video', form);
        setResult({ type: 'video', data });
        addToast(data.message || 'Video processed', data.model_available ? 'success' : 'info');
      }
    } catch (err: any) {
      addToast(err.response?.data?.detail || 'Detection failed.', 'error');
    } finally {
      setSubmitting(false);
    }
  };

  const submitFullReport = async () => {
    if (files.length === 0 || mode !== 'image') return;
    setSubmitting(true);
    try {
      const form = new FormData();
      form.append('title', title || `Road Damage Report (${files[0].name})`);
      if (roadName) form.append('road_name', roadName);
      if (latitude) form.append('latitude', latitude);
      if (longitude) form.append('longitude', longitude);
      form.append('extract_exif', String(extractExif));
      form.append('run_ai', 'true');
      form.append('image', files[0]);
      const { data } = await api.post('/api/reports', form);
      addToast(`Report #${data.id} submitted (${data.potential_duplicates_count} potential duplicate(s))`, 'success');
      setResult({ type: 'report', data });
    } catch (err: any) {
      addToast(err.response?.data?.detail || 'Failed to submit report.', 'error');
    } finally {
      setSubmitting(false);
    }
  };

  const activeStep = result ? 3 : files.length > 0 ? 2 : 1;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900 dark:text-white">AI Road Damage Detection</h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            Upload a road photo or try a sample image to detect potholes, estimate visual severity, and get repair guidelines.
          </p>
        </div>
        <div className="flex items-center gap-3">
          {modelStatus?.model_available && (
            <span className="inline-flex items-center gap-1.5 rounded-lg border border-emerald-200 bg-emerald-50 px-3 py-1.5 text-xs font-semibold text-emerald-800 dark:border-emerald-800 dark:bg-emerald-950/60 dark:text-emerald-300">
              <Cpu className="h-3.5 w-3.5" />
              Active Model: {modelStatus.active_model_name || 'YOLO'}
            </span>
          )}
          <Link
            to="/detect/live"
            className="rounded-lg border border-slate-300 px-4 py-2 text-sm font-medium hover:bg-slate-100 dark:border-slate-700 dark:hover:bg-slate-800"
          >
            Open Live Camera →
          </Link>
        </div>
      </div>

      {/* 3-Step Interactive Guide */}
      <div className="grid gap-3 sm:grid-cols-3">
        {[
          { num: 1, title: '1. Upload or Pick Sample', desc: 'Drop a road photo, video, or click a sample below.' },
          { num: 2, title: '2. Run AI Analysis', desc: 'YOLO locates potholes and estimates visual severity.' },
          { num: 3, title: '3. Safety & Repair Guide', desc: 'Follow tailored safety, repair & prevention steps.' },
        ].map((step) => (
          <div
            key={step.num}
            className={`rounded-xl border px-4 py-3 text-xs transition-colors ${
              activeStep >= step.num
                ? 'border-amber-400 bg-amber-50/70 dark:border-amber-700 dark:bg-amber-950/30'
                : 'border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-900'
            }`}
          >
            <p className="font-bold text-slate-900 dark:text-white">{step.title}</p>
            <p className="mt-0.5 text-slate-500 dark:text-slate-400">{step.desc}</p>
          </div>
        ))}
      </div>

      {/* Model Status Banner */}
      {modelStatus && !modelStatus.model_available && (
        <div className="flex items-start gap-3 rounded-xl border border-amber-300 bg-amber-50 p-4 text-sm text-amber-900 dark:border-amber-800 dark:bg-amber-950/40 dark:text-amber-200">
          <Info className="h-5 w-5 shrink-0 mt-0.5 text-amber-600" />
          <div>
            <p className="font-semibold">Trained Road-Damage Model Weights Not Configured</p>
            <p className="mt-1 text-xs leading-relaxed">{modelStatus.setup_instructions}</p>
          </div>
        </div>
      )}

      {/* Mode Tabs */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex gap-2">
          {[
            { id: 'image', label: 'Single Image', icon: ImageIcon },
            { id: 'batch', label: 'Batch Images', icon: Layers },
            { id: 'video', label: 'Video Survey', icon: VideoIcon },
          ].map((tab) => {
            const Icon = tab.icon;
            return (
              <button
                key={tab.id}
                onClick={() => {
                  setMode(tab.id as Mode);
                  setFiles([]);
                  setPreviewUrl(null);
                  setResult(null);
                }}
                className={`inline-flex items-center gap-2 rounded-lg px-4 py-2 text-sm font-medium transition-colors ${
                  mode === tab.id
                    ? 'bg-slate-900 text-white dark:bg-amber-500 dark:text-slate-950'
                    : 'border border-slate-200 bg-white text-slate-700 hover:bg-slate-50 dark:border-slate-800 dark:bg-slate-900 dark:text-slate-300'
                }`}
              >
                <Icon className="h-4 w-4" />
                {tab.label}
              </button>
            );
          })}
        </div>

        {/* 1-Click Sample Photos */}
        {sampleImages.length > 0 && (
          <div className="flex flex-wrap items-center gap-2">
            <span className="inline-flex items-center gap-1 text-xs font-medium text-slate-500">
              <Sparkles className="h-3.5 w-3.5 text-amber-500" /> Quick Test:
            </span>
            {sampleImages.map((s: any) => (
              <button
                key={s.filename}
                type="button"
                onClick={() => void loadSamplePhoto(s)}
                className="rounded-md border border-slate-200 bg-white px-2.5 py-1 text-xs font-medium hover:border-amber-500 dark:border-slate-700 dark:bg-slate-900"
              >
                {s.label}
              </button>
            ))}
          </div>
        )}
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        {/* Upload & Controls */}
        <Card className="space-y-4">
          <label className="flex flex-col items-center justify-center rounded-xl border-2 border-dashed border-slate-300 p-8 text-center cursor-pointer hover:border-amber-500 dark:border-slate-700">
            <Upload className="h-8 w-8 text-slate-400" />
            <p className="mt-2 text-sm font-medium text-slate-700 dark:text-slate-200">
              {files.length > 0
                ? `${files.length} file(s) selected: ${files.map((f) => f.name).join(', ')}`
                : `Drop or click to upload ${mode === 'video' ? 'MP4/AVI/MOV video' : 'JPG/PNG/WEBP image(s)'}`}
            </p>
            <input
              type="file"
              className="hidden"
              multiple={mode === 'batch'}
              accept={mode === 'video' ? 'video/*' : 'image/*'}
              onChange={(e) => handleFileChange(e.target.files)}
            />
          </label>

          {previewUrl && mode === 'image' && (
            <img src={previewUrl} alt="Upload preview" className="max-h-64 w-full rounded-lg object-contain bg-slate-950" />
          )}
          {previewUrl && mode === 'video' && (
            <video src={previewUrl} controls className="max-h-64 w-full rounded-lg bg-slate-950" />
          )}

          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <label className="flex items-center text-xs font-medium text-slate-600 dark:text-slate-300">
                Confidence Threshold ({confThreshold.toFixed(2)})
                <InfoTip
                  term="Confidence Threshold"
                  explanation="Minimum AI certainty (0.10–0.90) required to display a bounding box. Lower values catch faint potholes; higher values reduce false alarms."
                />
              </label>
              <input
                type="range"
                min={0.1}
                max={0.9}
                step={0.05}
                value={confThreshold}
                onChange={(e) => setConfThreshold(Number(e.target.value))}
                className="mt-2 w-full accent-amber-500"
              />
            </div>

            {mode === 'video' && (
              <div>
                <label className="flex items-center text-xs font-medium text-slate-600 dark:text-slate-300">
                  Frame Sampling Rate ({sampleFps} FPS)
                  <InfoTip
                    term="Frame Sampling Rate"
                    explanation="How many video frames per second are analyzed. Temporal tracking prevents counting the same pothole twice."
                  />
                </label>
                <input
                  type="range"
                  min={0.5}
                  max={5}
                  step={0.5}
                  value={sampleFps}
                  onChange={(e) => setSampleFps(Number(e.target.value))}
                  className="mt-2 w-full accent-amber-500"
                />
              </div>
            )}
          </div>

          {mode === 'image' && (
            <div className="space-y-3 border-t border-slate-200 pt-4 dark:border-slate-800">
              <div className="flex items-center justify-between">
                <span className="text-xs font-semibold text-slate-700 dark:text-slate-300">
                  Optional Report &amp; Geolocation Metadata
                </span>
                <button
                  type="button"
                  onClick={captureGps}
                  className="inline-flex items-center gap-1 text-xs font-medium text-amber-600 hover:underline"
                >
                  <MapPin className="h-3.5 w-3.5" /> Use My GPS
                </button>
              </div>
              <input
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                placeholder="Report title (e.g., Pothole near Main Junction)"
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-950"
              />
              <input
                value={roadName}
                onChange={(e) => setRoadName(e.target.value)}
                placeholder="Road / Street name"
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-950"
              />
              <div className="grid grid-cols-2 gap-3">
                <input
                  value={latitude}
                  onChange={(e) => setLatitude(e.target.value)}
                  placeholder="Latitude"
                  className="rounded-lg border border-slate-300 px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-950"
                />
                <input
                  value={longitude}
                  onChange={(e) => setLongitude(e.target.value)}
                  placeholder="Longitude"
                  className="rounded-lg border border-slate-300 px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-950"
                />
              </div>
              <label className="flex items-center gap-2 text-xs text-slate-600 dark:text-slate-400">
                <input
                  type="checkbox"
                  checked={extractExif}
                  onChange={(e) => setExtractExif(e.target.checked)}
                />
                Extract EXIF GPS coordinates from image if available
                <InfoTip
                  term="EXIF GPS Metadata"
                  explanation="Smartphone photos often embed latitude/longitude inside the image header. Enabling this extracts coordinates automatically."
                />
              </label>
            </div>
          )}

          <div className="flex flex-wrap gap-3">
            <button
              type="button"
              onClick={runDetection}
              disabled={submitting || files.length === 0}
              className="flex-1 rounded-lg bg-slate-900 py-2.5 text-sm font-semibold text-white hover:bg-slate-800 disabled:opacity-50 dark:bg-amber-500 dark:text-slate-950"
            >
              {submitting ? 'Analyzing Road Surface...' : 'Run AI Detection'}
            </button>
            {mode === 'image' && (
              <button
                type="button"
                onClick={submitFullReport}
                disabled={submitting || files.length === 0}
                className="rounded-lg border border-slate-300 px-4 py-2.5 text-sm font-semibold hover:bg-slate-50 disabled:opacity-50 dark:border-slate-700 dark:hover:bg-slate-800"
              >
                Submit Report + GPS
              </button>
            )}
          </div>
        </Card>

        {/* Results Panel */}
        <Card className="space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-semibold text-slate-900 dark:text-white flex items-center">
              Detection Output
              <InfoTip
                term="Visual Severity Estimate"
                explanation="Estimated from bounding-box area, damage category weight, and confidence. A 2D RGB photo cannot measure physical depth."
              />
            </h2>
          </div>

          {!result && (
            <div className="flex h-64 items-center justify-center rounded-lg border border-dashed border-slate-200 p-6 text-center text-sm text-slate-400 dark:border-slate-800">
              Upload a photo or click one of the Quick Test sample buttons above to inspect bounding boxes, severity, and repair guidelines.
            </div>
          )}

          {result && (result.type === 'image' || result.type === 'report') && (
            <div className="space-y-4">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2">
                  {result.data.model_available !== false ? (
                    <CheckCircle2 className="h-4 w-4 text-emerald-600" />
                  ) : (
                    <AlertTriangle className="h-4 w-4 text-amber-500" />
                  )}
                  <span className="text-sm font-medium">{result.data.message || `Report #${result.data.id} saved`}</span>
                </div>
                <SeverityBadge severity={result.data.severity_estimate} />
              </div>

              {(result.data.annotated_image_path || result.data.image_path) && (
                <img
                  src={storageUrl(result.data.annotated_image_path || result.data.image_path)}
                  alt="Detection output"
                  className="max-h-72 w-full rounded-lg object-contain bg-slate-950"
                />
              )}

              {result.data.annotated_image_path && (
                <a
                  href={storageUrl(result.data.annotated_image_path)}
                  download
                  className="inline-flex items-center gap-2 rounded-lg border border-slate-300 px-3 py-1.5 text-xs font-medium hover:bg-slate-50 dark:border-slate-700 dark:hover:bg-slate-800"
                >
                  <Download className="h-3.5 w-3.5" /> Download Annotated Output
                </a>
              )}

              {result.data.detections?.length > 0 ? (
                <div className="space-y-2">
                  <p className="text-xs font-semibold text-slate-500 flex items-center">
                    Detections ({result.data.detections.length})
                    <InfoTip
                      term="Confidence & Uncertainty"
                      explanation="Percentage shows AI certainty. Detections below 45% or in blurry photos are flagged for human officer review."
                    />
                  </p>
                  {result.data.detections.map((d: any, i: number) => (
                    <div
                      key={i}
                      className="flex items-center justify-between rounded-lg border border-slate-200 px-3 py-2 text-xs dark:border-slate-800"
                    >
                      <span className="font-medium capitalize">{d.damage_category.replace(/_/g, ' ')}</span>
                      <div className="flex items-center gap-2">
                        <span>{(d.confidence * 100).toFixed(1)}%</span>
                        <SeverityBadge severity={d.severity} />
                        {d.is_uncertain && <span className="text-amber-600 font-semibold">Review Flagged</span>}
                      </div>
                    </div>
                  ))}
                </div>
              ) : (
                <p className="text-xs text-slate-500">
                  No damage detections recorded. {result.data.setup_instructions || ''}
                </p>
              )}

              <Link
                to={`/reports/${result.data.report_id || result.data.id}`}
                className="inline-block text-xs font-semibold text-amber-600 hover:underline"
              >
                Open Full Report Details →
              </Link>
            </div>
          )}

          {result && result.type === 'batch' && (
            <div className="space-y-2">
              {result.data.results.map((r: any) => (
                <div key={r.report_id} className="flex items-center justify-between rounded-lg border border-slate-200 p-3 text-xs dark:border-slate-800">
                  <div>
                    <p className="font-semibold">{r.filename}</p>
                    <p className="text-slate-500">{r.detection_count} detections • Status: {r.status}</p>
                  </div>
                  <Link to={`/reports/${r.report_id}`} className="text-amber-600 font-medium hover:underline">
                    View #{r.report_id}
                  </Link>
                </div>
              ))}
            </div>
          )}

          {result && result.type === 'video' && (
            <div className="space-y-3">
              <p className="text-sm font-medium">{result.data.message}</p>
              {result.data.annotated_video_path && (
                <a
                  href={storageUrl(result.data.annotated_video_path)}
                  download
                  className="inline-flex items-center gap-2 rounded-lg border border-slate-300 px-3 py-1.5 text-xs font-medium"
                >
                  <Download className="h-3.5 w-3.5" /> Download Annotated Video
                </a>
              )}
              <Link to={`/reports/${result.data.report_id}`} className="block text-xs font-semibold text-amber-600 hover:underline">
                View Video Report #{result.data.report_id} →
              </Link>
            </div>
          )}
        </Card>
      </div>

      {/* Multi-Metric Detection Matrix & Post-Detection Guidelines */}
      {result && (result.type === 'image' || result.type === 'report') && result.data.detections?.length > 0 && (
        <DetectionMatrixTable detections={result.data.detections} matrix={result.data.detection_matrix} />
      )}
      {result && (result.type === 'image' || result.type === 'report') && result.data.advisory && (
        <AdvisoryPanel advisory={result.data.advisory} />
      )}
    </div>
  );
}
