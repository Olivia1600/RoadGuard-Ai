import axios from 'axios';

const API_BASE = import.meta.env.VITE_API_BASE_URL || '';

export const api = axios.create({
  baseURL: API_BASE,
});

api.interceptors.request.use((config) => {
  const token = localStorage.getItem('roadguard_token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

api.interceptors.response.use(
  (res) => res,
  (err) => {
    if (err.response?.status === 401 && !window.location.pathname.startsWith('/login')) {
      localStorage.removeItem('roadguard_token');
    }
    return Promise.reject(err);
  }
);

export function storageUrl(relPath?: string | null): string {
  if (!relPath) return '';
  const clean = relPath.replace(/^\/+/, '');
  return `${API_BASE}/api/storage/file/${clean}`;
}

export function wsUrl(path: string): string {
  const base = import.meta.env.VITE_WS_BASE_URL;
  if (base) return `${base}${path}`;
  const proto = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
  return `${proto}//${window.location.host}${path}`;
}
