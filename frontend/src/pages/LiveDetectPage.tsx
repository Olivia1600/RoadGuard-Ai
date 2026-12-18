import React, { useEffect, useRef, useState } from 'react';
import { Video, VideoOff, AlertTriangle } from 'lucide-react';
import { Card } from '../components/ui/Card';
import { SeverityBadge } from '../components/ui/Badge';
import { DetectionMatrixTable } from '../components/ui/DetectionMatrixTable';
import { AdvisoryPanel } from '../components/ui/AdvisoryPanel';
import { wsUrl } from '../services/api';

const SEV_HEX: Record<string, string> = {
  CRITICAL: '#dc2626',
  HIGH: '#f97316',
  MEDIUM: '#f59e0b',
  LOW: '#22c55e',
};

export function LiveDetectPage() {
  const videoRef = useRef<HTMLVideoElement | null>(null);
  const captureCanvasRef = useRef<HTMLCanvasElement | null>(null);
  const overlayCanvasRef = useRef<HTMLCanvasElement | null>(null);
  const wsRef = useRef<WebSocket | null>(null);
  const timerRef = useRef<number | null>(null);

  const [streaming, setStreaming] = useState(false);
  const [devices, setDevices] = useState<MediaDeviceInfo[]>([]);
  const [selectedDeviceId, setSelectedDeviceId] = useState('');
  const [confThreshold, setConfThreshold] = useState(0.18);
  const [error, setError] = useState<string | null>(null);
  const [modelMessage, setModelMessage] = useState<string | null>(null);
  const [detections, setDetections] = useState<any[]>([]);
  const [matrix, setMatrix] = useState<any>(null);
  const [advisory, setAdvisory] = useState<any>(null);
  const [latency, setLatency] = useState<number | null>(null);

  useEffect(() => {
    navigator.mediaDevices
      ?.enumerateDevices()
      .then((list) => setDevices(list.filter((d) => d.kind === 'videoinput')))
      .catch(() => {});
    return () => stopStream();
  }, []);

  const drawOverlay = (dets: any[], fw: number, fh: number) => {
    const canvas = overlayCanvasRef.current;
    if (!canvas) return;
    canvas.width = fw || 640;
    canvas.height = fh || 480;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;
    ctx.clearRect(0, 0, canvas.width, canvas.height);

    dets.forEach((d, idx) => {
      const box = d.bounding_box;
      if (!box) return;
      const color = SEV_HEX[d.severity] || '#f59e0b';
      ctx.strokeStyle = color;
      ctx.lineWidth = 3;
      ctx.strokeRect(box.x1, box.y1, box.width, box.height);

      const label = `#${idx + 1} ${d.damage_category.replace(/_/g, ' ')} ${(d.confidence * 100).toFixed(0)}% [${d.severity}]`;
      ctx.font = 'bold 13px sans-serif';
      const tw = ctx.measureText(label).width;
      const ly = Math.max(0, box.y1 - 22);
      ctx.fillStyle = color;
      ctx.fillRect(box.x1, ly, tw + 10, 20);
      ctx.fillStyle = '#ffffff';
      ctx.fillText(label, box.x1 + 5, ly + 14);
    });
  };

  const startStream = async () => {
    setError(null);
    setModelMessage(null);
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        video: selectedDeviceId ? { deviceId: { exact: selectedDeviceId } } : { facingMode: 'environment' },
      });
      if (videoRef.current) {
        videoRef.current.srcObject = stream;
        await videoRef.current.play();
      }
      const token = localStorage.getItem('roadguard_token') || '';
      const ws = new WebSocket(wsUrl(`/ws/detection/live?token=${encodeURIComponent(token)}`));
      wsRef.current = ws;

      ws.onmessage = (ev) => {
        const msg = JSON.parse(ev.data);
        if (msg.status === 'MODEL_UNCONFIGURED') {
          setModelMessage(msg.setup_instructions || msg.message);
          return;
        }
        if (msg.detections) {
          setDetections(msg.detections);
          setMatrix(msg.detection_matrix || null);
          setAdvisory(msg.advisory || null);
          setLatency(msg.latency_ms ?? null);
          drawOverlay(msg.detections, msg.frame_width, msg.frame_height);
        }
      };

      timerRef.current = window.setInterval(() => {
        if (!videoRef.current || !captureCanvasRef.current || ws.readyState !== WebSocket.OPEN) return;
        const vid = videoRef.current;
        if (vid.videoWidth === 0) return;
        const c = captureCanvasRef.current;
        c.width = vid.videoWidth;
        c.height = vid.videoHeight;
        const ctx = c.getContext('2d');
        if (!ctx) return;
        ctx.drawImage(vid, 0, 0, c.width, c.height);
        const frame = c.toDataURL('image/jpeg', 0.75);
        ws.send(JSON.stringify({ frame, conf_threshold: confThreshold }));
      }, 500);

      setStreaming(true);
    } catch {
      setError('Camera access denied or no webcam device found.');
    }
  };

  const stopStream = () => {
    if (timerRef.current) {
      clearInterval(timerRef.current);
      timerRef.current = null;
    }
    if (wsRef.current) {
      wsRef.current.close();
      wsRef.current = null;
    }
    if (videoRef.current?.srcObject) {
      (videoRef.current.srcObject as MediaStream).getTracks().forEach((t) => t.stop());
      videoRef.current.srcObject = null;
    }
    if (overlayCanvasRef.current) {
      const ctx = overlayCanvasRef.current.getContext('2d');
      ctx?.clearRect(0, 0, overlayCanvasRef.current.width, overlayCanvasRef.current.height);
    }
    setStreaming(false);
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900 dark:text-white">Live Camera Road Inspection</h1>
        <p className="text-sm text-slate-500 dark:text-slate-400">
          Real-time multi-pothole detection with live bounding-box overlays, severity matrix, and repair recommendations.
        </p>
      </div>

      {error && (
        <div className="flex items-center gap-2 rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700 dark:border-red-800 dark:bg-red-950/50 dark:text-red-300">
          <AlertTriangle className="h-4 w-4 shrink-0" />
          {error}
        </div>
      )}

      {modelMessage && (
        <div className="flex items-center gap-2 rounded-xl border border-amber-200 bg-amber-50 p-4 text-sm text-amber-800 dark:border-amber-800 dark:bg-amber-950/50 dark:text-amber-200">
          <AlertTriangle className="h-4 w-4 shrink-0" />
          {modelMessage}
        </div>
      )}

      <div className="grid gap-6 lg:grid-cols-3">
        <Card className="lg:col-span-2 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <select
              value={selectedDeviceId}
              onChange={(e) => setSelectedDeviceId(e.target.value)}
              disabled={streaming}
              className="rounded-lg border border-slate-300 px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-950"
            >
              <option value="">Default Camera</option>
              {devices.map((d, i) => (
                <option key={d.deviceId} value={d.deviceId}>
                  {d.label || `Camera ${i + 1}`}
                </option>
              ))}
            </select>

            <div className="flex items-center gap-3 text-xs">
              <label className="text-slate-600 dark:text-slate-300">
                Sensitivity ({confThreshold.toFixed(2)})
              </label>
              <input
                type="range"
                min={0.1}
                max={0.6}
                step={0.05}
                value={confThreshold}
                onChange={(e) => setConfThreshold(Number(e.target.value))}
                className="w-24 accent-amber-500"
              />
            </div>

            {!streaming ? (
              <button
                onClick={startStream}
                className="inline-flex items-center gap-2 rounded-lg bg-slate-900 px-4 py-2 text-sm font-semibold text-white dark:bg-amber-500 dark:text-slate-950"
              >
                <Video className="h-4 w-4" /> Start Live Detection
              </button>
            ) : (
              <button
                onClick={stopStream}
                className="inline-flex items-center gap-2 rounded-lg bg-red-600 px-4 py-2 text-sm font-semibold text-white"
              >
                <VideoOff className="h-4 w-4" /> Stop Camera
              </button>
            )}
          </div>

          <div className="relative overflow-hidden rounded-xl bg-slate-950 aspect-video flex items-center justify-center">
            <video ref={videoRef} muted playsInline className="h-full w-full object-contain" />
            <canvas
              ref={overlayCanvasRef}
              className="pointer-events-none absolute inset-0 h-full w-full object-contain"
            />
            <canvas ref={captureCanvasRef} className="hidden" />
            {!streaming && <p className="absolute text-sm text-slate-500">Camera preview inactive</p>}
          </div>
        </Card>

        <Card className="space-y-3">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-semibold">Live Detections ({detections.length})</h2>
            {latency !== null && <span className="text-xs text-slate-500">{latency} ms</span>}
          </div>
          {detections.length === 0 ? (
            <p className="text-xs text-slate-500">No active detections in current frame.</p>
          ) : (
            <div className="space-y-2 max-h-80 overflow-y-auto">
              {detections.map((d, idx) => (
                <div key={idx} className="flex items-center justify-between rounded-lg border border-slate-200 p-2.5 text-xs dark:border-slate-800">
                  <span className="capitalize font-medium">
                    #{idx + 1} {d.damage_category.replace(/_/g, ' ')}
                  </span>
                  <div className="flex items-center gap-2">
                    <span>{(d.confidence * 100).toFixed(0)}%</span>
                    <SeverityBadge severity={d.severity} />
                  </div>
                </div>
              ))}
            </div>
          )}
        </Card>
      </div>

      {detections.length > 0 && <DetectionMatrixTable detections={detections} matrix={matrix} />}
      {advisory && <AdvisoryPanel advisory={advisory} />}
    </div>
  );
}
