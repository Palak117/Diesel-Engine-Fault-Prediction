const DEFAULT_PROD_API = 'https://autoguard-ai-backend-h74t.onrender.com';
let rawBase = (
  import.meta.env?.VITE_API_BASE ||
  (import.meta.env?.PROD ? DEFAULT_PROD_API : '') ||
  '/api/v1'
).trim().replace(/\/$/, '');
if (rawBase && !rawBase.endsWith('/api/v1')) {
  rawBase = `${rawBase}/api/v1`;
}
export const API_BASE = rawBase;

async function request(path, options = {}, retries = 2) {
  const url = `${API_BASE}${path}`;
  try {
    const isBodyMethod = options.method && options.method !== 'GET';
    const defaultHeaders = isBodyMethod ? { 'Content-Type': 'application/json' } : {};
    const res = await fetch(url, {
      headers: {
        ...defaultHeaders,
        ...(options.headers || {}),
      },
      ...options,
    });

    const text = await res.text();
    let data = null;
    try {
      data = text ? JSON.parse(text) : null;
    } catch {
      data = { detail: text };
    }

    if (!res.ok) {
      let msg = `HTTP ${res.status}`;
      if (res.status === 429) {
        msg = 'Cloudflare rate limit active on backend (HTTP 429). Please wait a moment.';
      } else if (data?.detail) {
        if (Array.isArray(data.detail)) {
          msg = data.detail.map((d) => `${(d.loc || []).join('.')}: ${d.msg}`).join(' | ');
        } else {
          msg = String(data.detail);
        }
      }
      const err = new Error(msg);
      err.status = res.status;
      err.payload = data;
      throw err;
    }
    return data;
  } catch (err) {
    // If it's a transient network/connection failure (e.g. Render waking up or rate limit) and we have retries left
    if (retries > 0 && (err.name === 'TypeError' || err.message === 'Failed to fetch' || err.message?.includes('NetworkError') || err.status === 429)) {
      await new Promise((resolve) => setTimeout(resolve, 1500));
      return request(path, options, retries - 1);
    }
    throw err;
  }
}

export const api = {
  getHealth: () => request('/health'),
  getMetrics: () => request('/models/metrics'),
  getSensorSchema: () => request('/sensors/schema'),
  getPhysicalUnits: () => request('/sensors/units'),
  getSensorCapabilities: () => request('/sensors/capabilities'),
  getPresets: () => request('/sensors/presets'),

  listEngines: () => request('/engines'),
  getEngine: (engineId) => request(`/engines/${encodeURIComponent(engineId)}`),
  createOrUpdateEngine: (payload) =>
    request('/engines', { method: 'POST', body: JSON.stringify(payload) }),
  updateEngine: (engineId, payload) =>
    request(`/engines/${encodeURIComponent(engineId)}`, {
      method: 'PATCH',
      body: JSON.stringify(payload),
    }),
  getEngineDeletionSummary: (engineId) =>
    request(`/engines/${encodeURIComponent(engineId)}/deletion-summary`),
  archiveEngine: (engineId) =>
    request(`/engines/${encodeURIComponent(engineId)}/archive`, { method: 'POST' }),
  reactivateEngine: (engineId) =>
    request(`/engines/${encodeURIComponent(engineId)}/reactivate`, { method: 'POST' }),
  deleteEnginePermanently: (engineId, payload) =>
    request(`/engines/${encodeURIComponent(engineId)}`, {
      method: 'DELETE',
      body: JSON.stringify(payload),
    }),

  predict: (payload) =>
    request('/predict', { method: 'POST', body: JSON.stringify(payload) }),
  diagnoseSensors: (payload) =>
    request('/sensors/diagnose', { method: 'POST', body: JSON.stringify(payload) }),
  listSensorDiagnosticHistory: (params = {}) => {
    const qs = new URLSearchParams();
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== null && v !== '') qs.set(k, String(v));
    });
    const suffix = qs.toString() ? `?${qs.toString()}` : '';
    return request(`/sensors/diagnostics/history${suffix}`);
  },

  listPredictionHistory: (params = {}) => {
    const qs = new URLSearchParams();
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== null && v !== '') qs.set(k, String(v));
    });
    const suffix = qs.toString() ? `?${qs.toString()}` : '';
    return request(`/predictions/history${suffix}`);
  },
  getPredictionDetail: (predictionId) =>
    request(`/predictions/${encodeURIComponent(predictionId)}`),

  ingestMonitoringStream: (payload) =>
    request('/monitoring/ingest', { method: 'POST', body: JSON.stringify(payload) }),
  getMonitoringStream: (engineId, limit = 50, inputMode = null) => {
    const modeParam = inputMode ? `&input_mode=${encodeURIComponent(inputMode)}` : '';
    return request(`/monitoring/${encodeURIComponent(engineId)}/stream?limit=${limit}${modeParam}`);
  },
  clearEngineReadings: (engineId) =>
    request(`/monitoring/${encodeURIComponent(engineId)}/readings`, { method: 'DELETE' }),

  getDigitalTwin: (engineId) =>
    request(`/digital-twin/${encodeURIComponent(engineId)}`),

  listMaintenance: (params = {}) => {
    const qs = new URLSearchParams();
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== null && v !== '') qs.set(k, String(v));
    });
    const suffix = qs.toString() ? `?${qs.toString()}` : '';
    return request(`/maintenance${suffix}`);
  },
  updateMaintenance: (recordId, payload) =>
    request(`/maintenance/${encodeURIComponent(recordId)}`, {
      method: 'PATCH',
      body: JSON.stringify(payload),
    }),
  verifyMaintenance: (recordId, payload) =>
    request(`/maintenance/${encodeURIComponent(recordId)}/verify`, {
      method: 'POST',
      body: JSON.stringify(payload),
    }),

  getForecastRequirements: () => request('/forecast/requirements'),
  runForecast: (payload) =>
    request('/forecast', { method: 'POST', body: JSON.stringify(payload) }),
  listForecastHistory: (params = {}) => {
    const qs = new URLSearchParams();
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== null && v !== '') qs.set(k, String(v));
    });
    const suffix = qs.toString() ? `?${qs.toString()}` : '';
    return request(`/forecast/history${suffix}`);
  },
  getForecastVerifications: (engineId) =>
    request(`/forecast/${encodeURIComponent(engineId)}/verifications`),
  deleteForecast: (forecastId) =>
    request(`/forecast/${encodeURIComponent(forecastId)}`, { method: 'DELETE' }),
  deleteForecastVerification: (verificationId) =>
    request(`/forecast/verifications/${encodeURIComponent(verificationId)}`, { method: 'DELETE' }),

  getAnalyticsSummary: (engineId = '', classification = '') => {
    const qs = new URLSearchParams();
    if (engineId) qs.set('engine_id', engineId);
    if (classification) qs.set('classification', classification);
    const suffix = qs.toString() ? `?${qs.toString()}` : '';
    return request(`/analytics/summary${suffix}`);
  },
  getEngineReport: (engineId) =>
    request(`/analytics/report/${encodeURIComponent(engineId)}`),
  getBaseUrl: () => API_BASE,
};
