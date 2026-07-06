import { getCameras, getStatus } from "./api.js";
import { renderCameraGrid } from "./components/CameraGrid.js";
import { renderStatusFooter } from "./components/StatusFooter.js";

const STATUS_POLL_INTERVAL_MS = 30_000;

// Live View, Clip Browser, and PTZ overlay land in later tasks; onSelect is
// a placeholder until Live View exists.
const app = document.querySelector("#app");
const statusFooter = document.querySelector("#status-footer");
app.innerHTML = "<p>Loading cameras…</p>";

getCameras()
  .then((cameras) => {
    renderCameraGrid(app, cameras, {
      onSelect: (cameraId) => {
        console.log("Selected camera:", cameraId);
      },
    });

    const cameraNames = Object.fromEntries(cameras.map((c) => [c.id, c.name]));
    const refreshStatus = () =>
      getStatus()
        .then((status) => renderStatusFooter(statusFooter, status, cameraNames))
        .catch((err) => {
          statusFooter.textContent = `Status unavailable: ${err.message}`;
        });

    refreshStatus();
    setInterval(refreshStatus, STATUS_POLL_INTERVAL_MS);
  })
  .catch((err) => {
    app.innerHTML = `<p>Failed to load cameras: ${err.message}</p>`;
  });
