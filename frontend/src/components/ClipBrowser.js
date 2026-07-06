// Clip Browser (spec §8.3): filter bar (camera/date range/event type),
// scrollable results (thumbnail + timestamp + duration), tap a clip for an
// inline preview player + Download button. Bulk download is out of scope
// for v1.
import { getClips } from "../api.js";

const EVENT_TYPES = [
  ["", "All types"],
  ["motion", "Motion"],
  ["person", "Person"],
  ["unknown", "Unknown"],
];

function todayDateString() {
  return new Date().toISOString().slice(0, 10);
}

export function renderClipBrowser(container, cameras) {
  container.innerHTML = "";
  container.className = "clip-browser";

  const filterBar = document.createElement("div");
  filterBar.className = "clip-browser__filters";

  const cameraSelect = document.createElement("select");
  cameraSelect.className = "clip-browser__camera-filter";
  const allOption = document.createElement("option");
  allOption.value = "";
  allOption.textContent = "All";
  cameraSelect.appendChild(allOption);
  for (const cam of cameras) {
    const opt = document.createElement("option");
    opt.value = cam.id;
    opt.textContent = cam.name;
    cameraSelect.appendChild(opt);
  }

  const today = todayDateString();
  const dateFromInput = document.createElement("input");
  dateFromInput.type = "date";
  dateFromInput.className = "clip-browser__date-from";
  dateFromInput.value = today;

  const dateToInput = document.createElement("input");
  dateToInput.type = "date";
  dateToInput.className = "clip-browser__date-to";
  dateToInput.value = today;

  const eventTypeSelect = document.createElement("select");
  eventTypeSelect.className = "clip-browser__event-type-filter";
  for (const [value, label] of EVENT_TYPES) {
    const opt = document.createElement("option");
    opt.value = value;
    opt.textContent = label;
    eventTypeSelect.appendChild(opt);
  }

  filterBar.append(cameraSelect, dateFromInput, dateToInput, eventTypeSelect);
  container.appendChild(filterBar);

  const results = document.createElement("div");
  results.className = "clip-browser__results";
  container.appendChild(results);

  const preview = document.createElement("div");
  preview.className = "clip-browser__preview";
  container.appendChild(preview);

  function currentFilters() {
    const filters = {};
    if (cameraSelect.value) filters.camera_id = cameraSelect.value;
    if (dateFromInput.value) filters.date_from = `${dateFromInput.value}T00:00:00`;
    if (dateToInput.value) filters.date_to = `${dateToInput.value}T23:59:59`;
    if (eventTypeSelect.value) filters.event_type = eventTypeSelect.value;
    return filters;
  }

  function refresh() {
    results.textContent = "Loading…";
    return getClips(currentFilters())
      .then((body) => renderResults(body.clips))
      .catch((err) => {
        results.textContent = `Failed to load clips: ${err.message}`;
      });
  }

  function renderResults(clips) {
    results.innerHTML = "";
    if (clips.length === 0) {
      results.textContent = "No clips found.";
      return;
    }
    for (const clip of clips) {
      const item = document.createElement("button");
      item.type = "button";
      item.className = "clip-browser__item";
      item.dataset.clipId = clip.id;

      const thumb = document.createElement("img");
      thumb.className = "clip-browser__thumbnail";
      thumb.alt = clip.timestamp;
      thumb.src = clip.thumbnail_url;

      const meta = document.createElement("span");
      meta.className = "clip-browser__meta";
      meta.textContent = clip.duration ? `${clip.timestamp} · ${clip.duration}s` : clip.timestamp;

      item.append(thumb, meta);
      item.addEventListener("click", () => showPreview(clip));
      results.appendChild(item);
    }
  }

  function showPreview(clip) {
    preview.innerHTML = "";

    const video = document.createElement("video");
    video.className = "clip-browser__player";
    video.controls = true;
    video.src = clip.download_url;

    const downloadLink = document.createElement("a");
    downloadLink.className = "clip-browser__download";
    downloadLink.href = clip.download_url;
    downloadLink.setAttribute("download", "");
    downloadLink.textContent = "Download";

    preview.append(video, downloadLink);
  }

  cameraSelect.addEventListener("change", refresh);
  dateFromInput.addEventListener("change", refresh);
  dateToInput.addEventListener("change", refresh);
  eventTypeSelect.addEventListener("change", refresh);

  refresh();
}
