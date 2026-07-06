// Thin fetch-based client for the backend API (spec §6.3/§6.4).
// nginx proxies /api/* straight to the backend, so relative paths work
// both in dev (via Vite's proxy, once configured) and in production.

const API_BASE = "/api";

async function request(path, options = {}) {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  if (!res.ok) {
    throw new Error(`API request failed: ${options.method || "GET"} ${path} -> ${res.status}`);
  }
  if (res.status === 204) return null;
  return res.json();
}

export function getCameras() {
  return request("/cameras");
}

export function getStatus() {
  return request("/status");
}

export function getLiveUrl(cameraId) {
  return request(`/live/${cameraId}`);
}

export function getClips(params = {}) {
  const query = new URLSearchParams(params).toString();
  return request(`/clips${query ? `?${query}` : ""}`);
}

export function getClip(clipId) {
  return request(`/clips/${clipId}`);
}

export function deleteClip(clipId) {
  return request(`/clips/${clipId}`, { method: "DELETE" });
}

export function clipDownloadUrl(clipId) {
  return `${API_BASE}/clips/${clipId}/download`;
}

export function clipThumbnailUrl(clipId) {
  return `${API_BASE}/clips/${clipId}/thumbnail`;
}

export function ptzMove(cameraId, direction, step) {
  return request(`/cameras/${cameraId}/ptz/move`, {
    method: "POST",
    body: JSON.stringify(step ? { direction, step } : { direction }),
  });
}

export function ptzGetPresets(cameraId) {
  return request(`/cameras/${cameraId}/ptz/presets`);
}

export function ptzSavePreset(cameraId, name) {
  return request(`/cameras/${cameraId}/ptz/presets`, {
    method: "POST",
    body: JSON.stringify({ name }),
  });
}

export function ptzGotoPreset(cameraId, presetId) {
  return request(`/cameras/${cameraId}/ptz/preset`, {
    method: "POST",
    body: JSON.stringify({ preset_id: presetId }),
  });
}
