let lines = [];
let current = 0;
let showTranslation = true;
let layout = "corner";
let hasVideo = false;
let videoOn = true;
let sizes = { x: 65, y: 55 };  // left column width and video height, in percent

// Called from Python with the scene's data
function loadScene(data) {
  lines = data.lines;
  hasVideo = data.hasVideo;
  videoOn = data.showVideo;
  layout = data.layout || "corner";
  sizes = data.sizes || sizes;
  const start = lines.findIndex((l) => l.id === data.startId);
  current = start >= 0 ? start : 0;
  document.getElementById("title").textContent = data.title;

  applySizes();
  applyLayout();
  render();
  setupGutters();

  new ResizeObserver(reportVideoRect).observe(document.getElementById("video-slot"));
  window.addEventListener("resize", reportVideoRect);

  if (data.autoplay) select(current);  // opened from a card: play its line right away
}

function applyLayout() {
  const app = document.getElementById("app");
  app.classList.toggle("layout-corner", layout === "corner");
  app.classList.toggle("layout-stacked", layout === "stacked");
  app.classList.toggle("no-video", !hasVideo);
  app.classList.toggle("video-off", hasVideo && !videoOn);
  document.getElementById("layout").textContent =
    layout === "corner" ? "Wide video" : "Video in corner";
  document.getElementById("video-toggle").textContent =
    videoOn ? "Hide video" : "Show video";
  requestAnimationFrame(reportVideoRect);
}

function applySizes() {
  const main = document.querySelector("main");
  main.style.setProperty("--split-x", `${sizes.x}%`);
  main.style.setProperty("--split-y", `${sizes.y}%`);
}

function clamp(value, min, max) {
  return Math.min(max, Math.max(min, value));
}

function setupGutters() {
  for (const [id, axis] of [["gutter-x", "x"], ["gutter-y", "y"]]) {
    document.getElementById(id).addEventListener("pointerdown", (event) => {
      event.preventDefault();
      event.target.setPointerCapture(event.pointerId);  // keep receiving moves while dragging
      const main = document.querySelector("main");
      const box = main.getBoundingClientRect();
      const style = getComputedStyle(main);
      // Grid percentages are measured inside the padding, so leave the padding out
      const left = box.left + parseFloat(style.paddingLeft);
      const width = box.width - parseFloat(style.paddingLeft) - parseFloat(style.paddingRight);
      const top = box.top + parseFloat(style.paddingTop);
      const height = box.height - parseFloat(style.paddingTop) - parseFloat(style.paddingBottom);

      const move = (e) => {
        if (axis === "x") sizes.x = clamp(((e.clientX - left) / width) * 100, 30, 80);
        else sizes.y = clamp(((e.clientY - top) / height) * 100, 20, 80);
        applySizes();
      };
      const up = () => {
        event.target.removeEventListener("pointermove", move);
        event.target.removeEventListener("pointerup", up);
        pycmd(`sizes:${sizes.x.toFixed(1)}:${sizes.y.toFixed(1)}`);  // remember them
      };
      event.target.addEventListener("pointermove", move);
      event.target.addEventListener("pointerup", up);
    });
  }
}

// Called from Python when a review moves to a card in this scene
function goToNote(id) {
  const index = lines.findIndex((l) => l.id === id);
  if (index >= 0) select(index);
}

function reportVideoRect() {
  const r = document.getElementById("video-slot").getBoundingClientRect();
  pycmd(`video:${Math.round(r.left)}:${Math.round(r.top)}:` +
        `${Math.round(r.width)}:${Math.round(r.height)}`);
}

function render() {
  const line = lines[current];
  document.getElementById("line-number").textContent =
    `Line ${current + 1} of ${lines.length}`;
  document.getElementById("sentence").textContent = line.sentence;
  const translation = document.getElementById("translation");
  translation.textContent = line.translation;
  translation.hidden = !showTranslation;
  document.getElementById("toggle").textContent =
    showTranslation ? "Hide translation" : "Show translation";

  const rated = lines.filter((l) => l.status).length;
  document.getElementById("progress").textContent =
    rated === lines.length ? "Scene complete!" : `${rated} of ${lines.length} rated`;
  document.getElementById("save-label").textContent =
    line.saved ? "Saved ✓" : "Save to deck";
  document.getElementById("save").classList.toggle("on", line.saved);

  const list = document.getElementById("lines");
  list.replaceChildren();  // clear the old list
  lines.forEach((l, i) => {
    const button = document.createElement("button");
    button.className = i === current ? "line current" : "line";
    const s = document.createElement("span");
    s.textContent = l.sentence;
    button.append(s);
    if (showTranslation && l.translation) {
      const t = document.createElement("span");
      t.className = "t";
      t.textContent = l.translation;
      button.append(t);
    }
    //status chips
    const chips = document.createElement("span");
    chips.className = "chips";
    if (l.status === "got") chips.append(chip("Got it", "got"));
    if (l.status === "missed") chips.append(chip("Review", "missed"));
    if (l.saved) chips.append(chip("In deck", "saved"));
    if (chips.childElementCount) button.append(chips);

    button.addEventListener("click", () => select(i));
    const item = document.createElement("li");
    item.append(button);
    list.append(item);
  });
  list.children[current]?.scrollIntoView({ block: "nearest" });
}

function select(i) {
  current = Math.max(0, Math.min(i, lines.length - 1));
  render();
  pycmd(`play:${current}`);  // ask Python to play this line's clip
}

function rate(status) {
  const line = lines[current];
  line.status = status;
  if (status === "missed") line.saved = true;  // Python saves it too; keep both in sync
  pycmd(`rate:${current}:${status}`);
  if (status === "got" && current < lines.length - 1) {
    select(current + 1);  // understood it, so move on and play the next line
  } else {
    render();             // stay on missed lines so you can replay them
  }
}

function toggleSave() {
  const line = lines[current];
  line.saved = !line.saved;
  pycmd(`save:${current}:${line.saved ? 1 : 0}`);
  render();
}

function chip(text, kind) {
  const c = document.createElement("span");
  c.className = `chip ${kind}`;
  c.textContent = text;
  return c;
}

// One listener for the whole page handles the fixed buttons
document.addEventListener("click", (event) => {
  const id = event.target.closest("button")?.id;
  if (id === "prev") select(current - 1);
  if (id === "next") select(current + 1);
  if (id === "replay") select(current);
  if (id === "toggle") { showTranslation = !showTranslation; render(); }
  if (id === "missed") rate("missed");
  if (id === "got") rate("got");
  if (id === "save") toggleSave();
  if (id === "continue") select(current + 1);
  if (id === "layout") {
    layout = layout === "corner" ? "stacked" : "corner";
    applyLayout();
    pycmd(`layout:${layout}`);  // ask Python to remember the choice
  };
  if (id === "video-toggle") {
    videoOn = !videoOn;
    applyLayout();
    pycmd(`showvideo:${videoOn ? 1 : 0}`);
  }
});

// Keyboard shortcuts: arrows move between lines, space replays
document.addEventListener("keydown", (event) => {
  if (event.key === "ArrowRight" || event.key === "ArrowDown") select(current + 1);
  if (event.key === "ArrowLeft" || event.key === "ArrowUp") select(current - 1);
  if (event.key === " ") { event.preventDefault(); select(current); }
  if (event.key === "1") rate("missed");
  if (event.key === "2") rate("got");
  if (event.key === "s" || event.key === "S") toggleSave();
  if (event.key === "Enter") select(current + 1);
});