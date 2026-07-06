import { getCameras } from "./api.js";
import { renderCameraGrid } from "./components/CameraGrid.js";

// Live View, Clip Browser, PTZ overlay, and status footer land in later
// tasks; onSelect is a placeholder until Live View exists.
const app = document.querySelector("#app");
app.innerHTML = "<p>Loading cameras…</p>";

getCameras()
  .then((cameras) => {
    renderCameraGrid(app, cameras, {
      onSelect: (cameraId) => {
        console.log("Selected camera:", cameraId);
      },
    });
  })
  .catch((err) => {
    app.innerHTML = `<p>Failed to load cameras: ${err.message}</p>`;
  });
