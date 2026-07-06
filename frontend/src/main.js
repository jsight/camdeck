import { getCameras } from "./api.js";

// Real views (Camera Grid, Live View, Clip Browser, PTZ overlay, status
// footer) are implemented in later tasks. This just proves the api.js
// wiring reaches the backend end-to-end.
const app = document.querySelector("#app");
app.innerHTML = "<p>Loading cameras…</p>";

getCameras()
  .then((cameras) => {
    app.innerHTML = `<pre>${JSON.stringify(cameras, null, 2)}</pre>`;
  })
  .catch((err) => {
    app.innerHTML = `<p>Failed to load cameras: ${err.message}</p>`;
  });
