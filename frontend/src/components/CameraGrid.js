// Camera Grid (spec §8.1): a card per camera with name, live thumbnail
// polled every ~10s, and an online/offline indicator. Tapping a card
// invokes onSelect(cameraId) — navigation to Live View is the caller's job.

const THUMBNAIL_POLL_INTERVAL_MS = 10_000;

export function renderCameraGrid(container, cameras, { onSelect } = {}) {
  container.innerHTML = "";
  container.className = "camera-grid";

  const timers = [];

  for (const camera of cameras) {
    const card = document.createElement("button");
    card.type = "button";
    card.className = "camera-card";
    card.dataset.cameraId = camera.id;

    const img = document.createElement("img");
    img.alt = camera.name;
    img.className = "camera-card__thumbnail";
    setThumbnailSrc(img, camera);

    const name = document.createElement("span");
    name.className = "camera-card__name";
    name.textContent = camera.name;

    const status = document.createElement("span");
    status.className = `camera-card__status camera-card__status--${camera.is_online ? "online" : "offline"}`;
    status.textContent = camera.is_online ? "Online" : "Offline";

    card.append(img, name, status);
    card.addEventListener("click", () => onSelect?.(camera.id));
    container.appendChild(card);

    const timer = setInterval(() => setThumbnailSrc(img, camera), THUMBNAIL_POLL_INTERVAL_MS);
    timers.push(timer);
  }

  // Callers should invoke this when the view unmounts, so polling doesn't
  // keep running (and keep the cameras/dom nodes alive) after navigating away.
  return () => timers.forEach(clearInterval);
}

function setThumbnailSrc(img, camera) {
  if (!camera.thumbnail_url) {
    img.removeAttribute("src");
    img.classList.add("camera-card__thumbnail--empty");
    return;
  }
  img.classList.remove("camera-card__thumbnail--empty");
  // Cache-bust so polling actually re-fetches a fresh frame rather than
  // reusing the browser's cached image.
  img.src = `${camera.thumbnail_url}?t=${Date.now()}`;
}
