// Status footer (spec §8.4): small, unobtrusive display of disk usage and
// last sync time per camera, sourced from /api/status. cameraNames maps
// camera id -> display name (the /api/status response only has ids).

export function renderStatusFooter(container, status, cameraNames = {}) {
  container.innerHTML = "";
  container.className = "status-footer";

  const disk = document.createElement("span");
  disk.className = "status-footer__disk";
  disk.textContent =
    `${status.disk_used_gb.toFixed(1)} GB used / ${status.disk_free_gb.toFixed(1)} GB free ` +
    `(${status.storage_backend})`;
  container.appendChild(disk);

  const syncList = document.createElement("span");
  syncList.className = "status-footer__sync";
  syncList.textContent = status.camera_statuses
    .map((cs) => {
      const name = cameraNames[cs.id] || cs.id;
      const lastSync = cs.last_synced_at ? formatRelativeTime(cs.last_synced_at) : "never";
      return `${name}: ${lastSync}`;
    })
    .join(" · ");
  container.appendChild(syncList);
}

export function formatRelativeTime(isoString, now = Date.now()) {
  // Stored as naive UTC ISO strings (no offset) — force UTC interpretation,
  // since new Date() would otherwise parse an offset-less string as local
  // time and skew the result by the browser's timezone.
  const then = new Date(`${isoString}Z`);
  const diffMin = Math.round((now - then.getTime()) / 60000);
  if (diffMin < 1) return "just now";
  if (diffMin < 60) return `${diffMin}m ago`;
  const diffHr = Math.round(diffMin / 60);
  if (diffHr < 24) return `${diffHr}h ago`;
  const diffDay = Math.round(diffHr / 24);
  return `${diffDay}d ago`;
}
