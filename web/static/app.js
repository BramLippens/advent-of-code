// AoC Workbench: puzzle on the left, Monaco editor on the right.
"use strict";

const $ = (sel) => document.querySelector(sel);
const state = {
  year: null,
  day: null,
  savedCode: "",
  answers: {},     // answers from the last run on the real input: {"1": "...", "2": "..."}
  overview: [],
  running: false,
};
let editor = null;

// ---------------------------------------------------------------- helpers

async function api(method, url, body) {
  const res = await fetch(url, {
    method,
    headers: body ? { "Content-Type": "application/json" } : {},
    body: body ? JSON.stringify(body) : undefined,
  });
  const data = await res.json().catch(() => ({ error: `HTTP ${res.status}` }));
  if (!res.ok && !data.log) throw new Error(data.error || `HTTP ${res.status}`);
  return data;
}

const esc = (s) => s.replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));

function show(text, cls = "") {
  $("#output").innerHTML = text
    .split("\n")
    .map((line) => {
      let c = cls;
      if (/\bOK$/.test(line) || /right answer/.test(line)) c = "ok";
      if (/FAIL|Traceback|Error|not the right answer|\[stopped/.test(line)) c = "bad";
      return c ? `<span class="${c}">${esc(line)}</span>` : esc(line);
    })
    .join("\n");
}

const starsHtml = (n) =>
  `<span class="${n ? (n === 2 ? "gold" : "silver") : "none"}">${"★".repeat(n)}${"☆".repeat(2 - n)}</span>`;

const daysIn = (year) => (year < 2025 ? 25 : 12);
const isDirty = () => editor && editor.getValue() !== state.savedCode;

function updateDirty() {
  $("#dirty").textContent = isDirty() ? "●" : "";
}

function setRunning(on) {
  state.running = on;
  for (const id of ["#run-example", "#run-real", "#submit1", "#submit2", "#commit", "#save"]) {
    $(id).disabled = on;
  }
  $("#stop").disabled = !on;
  if (!on) updateSubmitButtons();
}

function updateSubmitButtons() {
  for (const p of ["1", "2"]) {
    const ans = state.answers[p];
    const btn = $(`#submit${p}`);
    btn.disabled = !ans || ans === "None";
    btn.textContent = btn.disabled ? `Submit part ${p}` : `Submit part ${p}: ${ans}`;
  }
}

// ---------------------------------------------------------- year / day

function fillDaySelect() {
  const info = state.overview.find((y) => y.year === state.year);
  $("#day").innerHTML = info.days
    .map((d) => {
      const s = d.stars === 2 ? " ★★" : d.stars === 1 ? " ★" : "";
      return `<option value="${d.day}" ${d.unlocked ? "" : "disabled"}>Day ${d.day}${s}</option>`;
    })
    .join("");
  $("#day").value = state.day;
}

function renderOverview() {
  $("#overview").innerHTML = state.overview
    .map(
      (y) =>
        `<div class="row"><b>${y.year}</b>` +
        y.days
          .map((d) => {
            const cls = ["cell", d.started && "started", d.stars && `s${d.stars}`, !d.unlocked && "locked"]
              .filter(Boolean)
              .join(" ");
            return `<button class="${cls}" data-year="${y.year}" data-day="${d.day}" ${
              d.unlocked ? "" : "disabled"
            } title="${y.year} day ${d.day}${d.started ? " (started)" : ""}">${d.day}</button>`;
          })
          .join("") +
        `</div>`
    )
    .join("");
}

async function refreshOverview() {
  state.overview = (await api("GET", "/api/overview")).years;
  renderOverview();
  if (state.year) fillDaySelect();
}

function defaultDay() {
  const now = new Date();
  const years = state.overview.map((y) => y.year);
  if (now.getMonth() === 11 && years.includes(now.getFullYear())) {
    const info = state.overview.find((y) => y.year === now.getFullYear());
    const open = info.days.filter((d) => d.unlocked);
    if (open.length) return [info.year, open[open.length - 1].day];
  }
  return [Math.max(...years), 1];
}

async function loadDay(year, day) {
  if (isDirty()) await save();
  state.year = year;
  state.day = day;
  state.answers = {};
  updateSubmitButtons();
  history.replaceState(null, "", `#${year}/${day}`);
  $("#year").value = year;
  fillDaySelect();
  $("#aoc-link").href = `https://adventofcode.com/${year}/day/${day}`;
  document.title = `${year} day ${day} · AoC Workbench`;
  $("#input").dataset.loaded = "";
  if (!$("#input").hidden) loadInput();

  const sol = await api("GET", `/api/solution/${year}/${day}`);
  editor.setValue(sol.code);
  // A missing file shows the template; it is only written once you edit and save/run.
  state.savedCode = editor.getValue();
  updateDirty();
  show(sol.exists ? "Ready." : "New day: this is the template. Saving creates the file.", "info");

  await loadPuzzle(false);
}

async function loadPuzzle(refresh) {
  const { year, day } = state;
  $("#puzzle").innerHTML = `<p class="info">Loading puzzle…</p>`;
  try {
    const p = await api("GET", `/api/puzzle/${year}/${day}${refresh ? "?refresh=1" : ""}`);
    if (year !== state.year || day !== state.day) return; // user moved on
    $("#puzzle").innerHTML = p.html;
    $("#stars").innerHTML = starsHtml(p.stars);
    decoratePuzzle();
    if (refresh) refreshOverview();
  } catch (e) {
    $("#puzzle").innerHTML = `<p class="error">${esc(e.message)}</p>`;
    $("#stars").innerHTML = starsHtml(0);
  }
}

async function loadInput() {
  const el = $("#input");
  if (el.dataset.loaded === `${state.year}/${state.day}`) return;
  el.textContent = "Loading input…";
  try {
    const { text } = await api("GET", `/api/input/${state.year}/${state.day}`);
    el.textContent = text;
    el.dataset.loaded = `${state.year}/${state.day}`;
  } catch (e) {
    el.textContent = e.message;
  }
}

// Add "use as EXAMPLE" buttons to the example blocks in the puzzle text.
function decoratePuzzle() {
  const articles = [...$("#puzzle").querySelectorAll("article")];
  articles.forEach((article, i) => {
    for (const pre of article.querySelectorAll("pre")) {
      const name = i === 0 ? "EXAMPLE" : "EXAMPLE2";
      const btn = document.createElement("button");
      btn.className = "use-example";
      btn.textContent = `→ ${name}`;
      btn.title = `Put this block in ${name} in your code`;
      btn.onclick = () => {
        const code = pre.querySelector("code");
        setConstant(name, (code || pre).textContent.replace(`→ ${name}`, ""));
      };
      pre.appendChild(btn);
    }
  });
  for (const a of $("#puzzle").querySelectorAll("a")) {
    a.target = "_blank";
    a.rel = "noopener";
  }
}

function setConstant(name, text) {
  if (!text.endsWith("\n")) text += "\n";
  const body = text.replace(/\\/g, "\\\\").replace(/"""/g, '\\"\\"\\"');
  const value = `${name} = """\\\n${body}"""`;
  const model = editor.getModel();
  const src = model.getValue();
  const re = new RegExp(`^${name} = """[\\s\\S]*?"""`, "m");
  let start, end, insert = value;
  const m = re.exec(src);
  if (m) {
    start = m.index;
    end = m.index + m[0].length;
  } else {
    // EXAMPLE2 doesn't exist yet: put it right after EXAMPLE_ANSWERS (or EXAMPLE).
    const anchor = /^EXAMPLE_ANSWERS = .*$/m.exec(src) || /^EXAMPLE = """[\s\S]*?"""/m.exec(src);
    start = end = anchor ? anchor.index + anchor[0].length : 0;
    insert = (anchor ? "\n" : "") + value + (anchor ? "" : "\n");
  }
  const a = model.getPositionAt(start);
  const b = model.getPositionAt(end);
  editor.executeEdits("use-example", [
    { range: new monaco.Range(a.lineNumber, a.column, b.lineNumber, b.column), text: insert },
  ]);
  editor.revealPositionInCenter(a);
  show(`Pasted the example into ${name}. Fill in EXAMPLE_ANSWERS and press ▶ Example.`, "info");
}

// --------------------------------------------------------------- actions

async function save() {
  const code = editor.getValue();
  await api("PUT", `/api/solution/${state.year}/${state.day}`, { code });
  state.savedCode = code;
  updateDirty();
}

async function run(example) {
  if (state.running) return;
  setRunning(true);
  show(example ? "Running on the example…" : "Running on your input…", "info");
  try {
    await save();
    const r = await api("POST", `/api/run/${state.year}/${state.day}`, { example });
    show(`${r.output.trimEnd()}\n\n[exit ${r.code} · ${r.seconds} s]`);
    if (!example) state.answers = r.answers || {};
    refreshOverview();
  } catch (e) {
    show(e.message, "bad");
  } finally {
    setRunning(false);
  }
}

async function submitPart(part) {
  const answer = state.answers[part];
  if (!answer || !confirm(`Submit "${answer}" for ${state.year} day ${state.day} part ${part}?`)) return;
  setRunning(true);
  show("Submitting…", "info");
  try {
    const r = await api("POST", `/api/submit/${state.year}/${state.day}/${part}`, { answer });
    show(r.output.trim());
    if (r.correct) {
      delete state.answers[part];
      await loadPuzzle(false); // the server already re-downloaded it
      refreshOverview();
    }
  } catch (e) {
    show(e.message, "bad");
  } finally {
    setRunning(false);
  }
}

async function commitDay() {
  setRunning(true);
  show("Committing…", "info");
  try {
    await save();
    const r = await api("POST", `/api/commit/${state.year}/${state.day}`);
    show(r.ok ? `${r.message}\n\n${r.log}` : `Commit failed:\n\n${r.log}`, r.ok ? "" : "bad");
  } catch (e) {
    show(e.message, "bad");
  } finally {
    setRunning(false);
  }
}

function step(delta) {
  let { year, day } = state;
  day += delta;
  if (day < 1) {
    if (!state.overview.some((y) => y.year === year - 1)) return;
    year -= 1;
    day = daysIn(year);
  } else if (day > daysIn(year)) {
    if (!state.overview.some((y) => y.year === year + 1)) return;
    year += 1;
    day = 1;
  }
  const info = state.overview.find((y) => y.year === year).days[day - 1];
  if (info.unlocked) loadDay(year, day);
}

// ------------------------------------------------------------------ setup

function setupUi() {
  $("#year").innerHTML = state.overview.map((y) => `<option>${y.year}</option>`).join("");
  $("#year").onchange = () => {
    const year = +$("#year").value;
    loadDay(year, Math.min(state.day, daysIn(year)));
  };
  $("#day").onchange = () => loadDay(state.year, +$("#day").value);
  $("#prev").onclick = () => step(-1);
  $("#next").onclick = () => step(1);
  $("#toggle-overview").onclick = () => ($("#overview").hidden = !$("#overview").hidden);
  $("#overview").onclick = (e) => {
    const b = e.target.closest(".cell");
    if (b && !b.disabled) {
      loadDay(+b.dataset.year, +b.dataset.day);
      $("#overview").hidden = true;
    }
  };
  $("#refresh").onclick = () => loadPuzzle(true);
  for (const tab of document.querySelectorAll(".tabs [data-tab]")) {
    tab.onclick = () => {
      document.querySelectorAll(".tabs [data-tab]").forEach((t) => t.classList.toggle("active", t === tab));
      $("#puzzle").hidden = tab.dataset.tab !== "puzzle";
      $("#input").hidden = tab.dataset.tab !== "input";
      if (tab.dataset.tab === "input") loadInput();
    };
  }
  $("#save").onclick = () => save().then(() => show("Saved.", "info"), (e) => show(e.message, "bad"));
  $("#run-example").onclick = () => run(true);
  $("#run-real").onclick = () => run(false);
  $("#stop").onclick = () => api("POST", "/api/stop");
  $("#submit1").onclick = () => submitPart("1");
  $("#submit2").onclick = () => submitPart("2");
  $("#commit").onclick = commitDay;

  document.addEventListener("keydown", (e) => {
    if (e.altKey && e.key === "ArrowLeft") step(-1);
    if (e.altKey && e.key === "ArrowRight") step(1);
  });
  window.addEventListener("beforeunload", (e) => {
    if (isDirty()) e.preventDefault();
  });

  // drag the divider to resize the two panes
  $("#divider").onmousedown = (down) => {
    down.preventDefault();
    const move = (e) => ($("#left").style.width = `${Math.max(200, e.clientX)}px`);
    const up = () => {
      document.removeEventListener("mousemove", move);
      document.removeEventListener("mouseup", up);
    };
    document.addEventListener("mousemove", move);
    document.addEventListener("mouseup", up);
  };
}

function setupEditor() {
  return new Promise((resolve) => {
    require.config({ paths: { vs: "https://cdn.jsdelivr.net/npm/monaco-editor@0.52.2/min/vs" } });
    require(["vs/editor/editor.main"], () => {
      editor = monaco.editor.create($("#editor"), {
        language: "python",
        theme: "vs-dark",
        automaticLayout: true,
        fontSize: 14,
        minimap: { enabled: false },
        scrollBeyondLastLine: false,
        tabSize: 4,
        insertSpaces: true,
      });
      const K = monaco.KeyMod, C = monaco.KeyCode;
      editor.addCommand(K.CtrlCmd | C.KeyS, () => save().then(() => show("Saved.", "info")));
      editor.addCommand(K.CtrlCmd | C.Enter, () => run(true));
      editor.addCommand(K.CtrlCmd | K.Shift | C.Enter, () => run(false));
      editor.onDidChangeModelContent(updateDirty);
      resolve();
    });
  });
}

(async function main() {
  await Promise.all([refreshOverview(), setupEditor()]);
  setupUi();
  const m = /^#(\d{4})\/(\d{1,2})$/.exec(location.hash);
  const [year, day] = m ? [+m[1], +m[2]] : defaultDay();
  await loadDay(year, day);
})();
