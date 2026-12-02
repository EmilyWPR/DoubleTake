let lines = [];
let current = 0;
let showTranslation = true;
let layout = "corner";

// Called from Python with the scene's data
function loadScene(data) {
  lines = data.lines;
  current = 0;
  layout = data.layout || "corner";
  document.getElementById("title").textContent = data.title;
  document.getElementById("app").classList.toggle("no-video", !data.hasVideo);
  applyLayout();
  render();

  // Re-measure whenever the video box changes size or the window resizes
  new ResizeObserver(reportVideoRect).observe(document.getElementById("video-slot"));
  window.addEventListener("resize", reportVideoRect);
}

function applyLayout() {
  const app = document.getElementById("app");
  app.classList.toggle("layout-corner", layout === "corner");
  app.classList.toggle("layout-stacked", layout === "stacked");
  document.getElementById("layout").textContent =
    layout === "corner" ? "Wide video" : "Video in corner";
  // Wait one frame so the browser has applied the new CSS before measuring
  requestAnimationFrame(reportVideoRect);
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