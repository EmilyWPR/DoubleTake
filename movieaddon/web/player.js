let lines = [];
let current = 0;
let showTranslation = true;

// Called from Python with the scene's data
function loadScene(data) {
  lines = data.lines;
  current = 0;
  document.getElementById("title").textContent = data.title;
  render();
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

// One listener for the whole page handles the fixed buttons
document.addEventListener("click", (event) => {
  const id = event.target.closest("button")?.id;
  if (id === "prev") select(current - 1);
  if (id === "next") select(current + 1);
  if (id === "replay") select(current);
  if (id === "toggle") { showTranslation = !showTranslation; render(); }
});

// Keyboard shortcuts: arrows move between lines, space replays
document.addEventListener("keydown", (event) => {
  if (event.key === "ArrowRight" || event.key === "ArrowDown") select(current + 1);
  if (event.key === "ArrowLeft" || event.key === "ArrowUp") select(current - 1);
  if (event.key === " ") { event.preventDefault(); select(current); }
});