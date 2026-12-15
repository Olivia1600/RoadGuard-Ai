import React, { useEffect, useRef, useState } from 'react';
import { Video, VideoOff, AlertTriangle } from 'lucide-react';
import { Card } from '../components/ui/Card';
import { SeverityBadge } from '../components/ui/Badge';
import { wsUrl } from '../services/api';

export function LiveDetectPage() {
  const videoRef = useRef<HTMLVideoElement | null>(null);
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const wsRef = useRef<WebSocket | null>(null);
  const timerRef = useRef<number | null>(null);

  const [streaming, setStreaming] = useState(false);
  const [devices, setDevices] = useState<MediaDeviceInfo[]>([]);
  const [selectedDeviceId, setSelectedDeviceId] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [modelMessage, setModelMessage] = useState<string | null>(null);
  const [detections, setDetections] = useState<any[]>([]);
  const [latency, setLatency] = useState<number | null>(null);

  useEffect(() => {
    navigator.mediaDevices
      ?.enumerateDevices()
      .then((list) => setDevices(list.filter((d) => d.kind === 'videoinput')))
      .catch(() => {});
    return () => stopStream();
  }, []);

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
          setLatency(msg.latency_ms ?? null);
        }
      };

      // Throttle frame capture to ~2 FPS to avoid flooding backend
      timerRef.current = window.setInterval(() => {
        if (!videoRef.current || !canvasRef.current || ws.readyState !== WebSocket.OPEN) return;
        const vid = videoRef.current;
        if (vid.videoWidth === 0) return;
        const c = canvasRef.current;
        c.width = vid.videoWidth;
        c.height = vid.videoHeight;
        const ctx = c.getContext('2d');
        if (!ctx) return;
        ctx.drawImage(vid, 0, 0, c.width, c.height);
        const frame = c.toDataURL('image/jpeg', 0.7);
        ws.send(JSON.stringify({ frame, conf_threshold: 0.25 }));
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
    setStreaming(false);
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900 dark:text-white">Live Camera Road Inspection</h1>
        <p className="text-sm text-slate-500 dark:text-slate-400">
          Throttled WebSocket frame streaming (2 FPS) for real-time road damage inspection.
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
            <canvas ref={canvasRef} className="hidden" />
            {!streaming && <p className="absolute text-sm text-slate-500">Camera preview inactive</p>}
          </div>
        </Card>

        <Card className="space-y-3">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-semibold">Live Detections</h2>
            {latency !== null && <span className="text-xs text-slate-500">{latency} ms</span>}
          </div>
          {detections.length === 0 ? (
            <p className="text-xs text-slate-500">No active detections in current frame.</p>
          ) : (
            detections.map((d, idx) => (
              <div key={idx} className="flex items-center justify-between rounded-lg border border-slate-200 p-2.5 text-xs dark:border-slate-800">
                <span className="capitalize font-medium">{d.damage_category.replace(/_/g, ' ')}</span>
                <div className="flex items-center gap-2">
                  <span>{(d.confidence * 100).toFixed(0)}%</span>
                  <SeverityBadge severity={d.severity} />
                </div>
              </div>
            ))
          )}
        </Card>
      </div>
    </div>
  );
}
