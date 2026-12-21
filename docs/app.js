"use strict";
const HOUR = 3600e3, GAP = 45 * 60e3, STALE = 2 * HOUR; // samples are 15 minutes apart, plus queue delay
const RANGES = [["24 hours", 24 * HOUR], ["7 days", 168 * HOUR], ["30 days", 720 * HOUR], ["All", Infinity]];
const alloc = p => r => r[p + "_total"] ? 100 * (1 - r[p + "_free"] / r[p + "_total"]) : null;
const pressure = p => r => r[p + "_total"] ? r[p + "_queued"] / r[p + "_total"] : null;
const pctFmt = v => v.toFixed(1) + "%", intFmt = v => Math.round(v).toLocaleString("en-US"), xFmt = v => v.toFixed(1) + "x";
const CHARTS = [
  {title: "Allocation", sub: "Share of available resources held by jobs", max: 100, fmt: pctFmt, tick: v => v + "%",
    series: [["GPUs", "--s1", alloc("gpu")], ["CPU cores (CPU-only nodes)", "--s2", alloc("cpu")]]},
  {title: "Usable GPUs", sub: "Free GPUs a job could actually be placed on", fmt: intFmt, tick: intFmt,
    series: [["Whole cluster", "--s1", r => r.gpu_usable], ["Public gpu partition", "--s3", r => r.gpupart_usable]]},
  {title: "Queue pressure", sub: "Resources requested by pending jobs, as a multiple of capacity", fmt: xFmt, tick: v => v + "x",
    series: [["GPUs", "--s1", pressure("gpu")], ["CPU cores", "--s2", pressure("cpu")]]},
];

function parseCSV(text) {
  const [head, ...lines] = text.trim().split(/\r?\n/).map(l => l.split(","));
  return lines.map(l => Object.fromEntries(head.map((h, i) => [h, i ? Number(l[i]) : Date.parse(l[0])])))
    .filter(r => Object.values(r).every(Number.isFinite)).sort((a, b) => a.time - b.time);
}
function segments(rows, get) { // split where samples are missing
  const out = []; let prev = -Infinity;
  for (const r of rows) {
    const v = get(r);
    if (v === null) { prev = -Infinity; continue; }
    if (r.time - prev > GAP) out.push([]);
    out[out.length - 1].push([r.time, v]); prev = r.time;
  }
  return out;
}
function niceStep(max) { // about 4 intervals
  const raw = max / 4 || 1, p = 10 ** Math.floor(Math.log10(raw));
  return [1, 2, 5, 10].find(m => m * p >= raw) * p;
}
function nearest(rows, t) {
  let best = 0;
  rows.forEach((r, i) => { if (Math.abs(r.time - t) < Math.abs(rows[best].time - t)) best = i; });
  return best;
}

const el = (tag, props = {}, ...kids) => { const e = Object.assign(document.createElement(tag), props); e.append(...kids); return e; };
const sv = (tag, attrs, text) => {
  const e = document.createElementNS("http://www.w3.org/2000/svg", tag);
  for (const k in attrs) e.setAttribute(k, attrs[k]);
  if (text !== undefined) e.textContent = text;
  return e;
};
const when = t => new Date(t).toLocaleString("en-US", {month: "short", day: "numeric", hour: "numeric", minute: "2-digit"});
const stroke = c => { const s = el("span", {className: "stroke"}); s.style.background = `var(${c})`; return s; };

function drawChart(c, rows) {
  const card = el("section", {className: "card"}, el("h2", {textContent: c.title}), el("p", {className: "sub", textContent: c.sub}));
  card.append(el("div", {className: "key"}, ...c.series.map(([n, col]) => el("span", {}, stroke(col), n))));
  const W = Math.max(320, Math.min(926, document.querySelector("main").clientWidth - 66)), H = 240, L = 48, R = 12, T = 12, B = 28;
  const peak = Math.max(1, ...rows.flatMap(r => c.series.map(s => s[2](r) ?? 0)));
  const step = c.max ? c.max / 4 : niceStep(peak), top = c.max || Math.ceil(peak / step) * step;
  const t0 = rows[0].time, t1 = Math.max(rows[rows.length - 1].time, t0 + HOUR);
  const x = t => L + (W - L - R) * (t - t0) / (t1 - t0), y = v => T + (H - T - B) * (1 - v / top);
  const svg = sv("svg", {viewBox: `0 0 ${W} ${H}`, tabindex: 0, role: "img", "aria-label": `${c.title} over time. Use arrow keys to read values.`});
  for (let i = 0; i * step <= top * 1.0001; i++) {
    const v = +(i * step).toFixed(6);
    svg.append(sv("line", {x1: L, x2: W - R, y1: y(v), y2: y(v), stroke: `var(${i ? "--grid" : "--axis"})`}),
      sv("text", {x: L - 8, y: y(v) + 4, "text-anchor": "end"}, c.tick(v)));
  }
  const n = W < 560 ? 2 : 4, short = t1 - t0 <= 48 * HOUR;
  for (let i = 0; i <= n; i++) {
    const t = t0 + (t1 - t0) * i / n;
    svg.append(sv("text", {x: x(t), y: H - 8, "text-anchor": i === 0 ? "start" : i === n ? "end" : "middle"},
      new Date(t).toLocaleString("en-US", short ? {weekday: "short", hour: "numeric", minute: "2-digit"} : {month: "short", day: "numeric"})));
  }
  for (const [, col, get] of c.series) for (const seg of segments(rows, get))
    svg.append(seg.length === 1 ? sv("circle", {cx: x(seg[0][0]), cy: y(seg[0][1]), r: 4, fill: `var(${col})`})
      : sv("path", {d: "M" + seg.map(([t, v]) => x(t).toFixed(1) + "," + y(v).toFixed(1)).join("L"), fill: "none", stroke: `var(${col})`, "stroke-width": 2, "stroke-linejoin": "round"}));
  const hair = sv("line", {y1: T, y2: H - B, stroke: "var(--axis)", visibility: "hidden"}), tip = el("div", {className: "tip", hidden: true});
  svg.append(hair); card.append(svg, tip);
  let at = rows.length - 1;
  const show = i => {
    at = i; const r = rows[i], px = x(r.time);
    hair.setAttribute("x1", px); hair.setAttribute("x2", px); hair.setAttribute("visibility", "visible");
    tip.replaceChildren(el("div", {className: "sub", textContent: when(r.time)}), ...c.series.map(([name, col, get]) => {
      const v = get(r); return el("div", {}, stroke(col), el("strong", {textContent: v === null ? "n/a" : c.fmt(v)}), " " + name);
    }));
    tip.hidden = false;
    const sx = svg.offsetLeft || 16, left = sx + px * svg.getBoundingClientRect().width / W;
    tip.style.top = "84px";
    tip.style.left = Math.max(4, left + 12 + tip.offsetWidth > card.clientWidth ? left - tip.offsetWidth - 12 : left + 12) + "px";
  };
  const hide = () => { tip.hidden = true; hair.setAttribute("visibility", "hidden"); };
  svg.addEventListener("pointermove", e => {
    const b = svg.getBoundingClientRect();
    show(nearest(rows, t0 + ((e.clientX - b.left) * W / b.width - L) / (W - L - R) * (t1 - t0)));
  });
  svg.addEventListener("pointerleave", hide); svg.addEventListener("blur", hide);
  svg.addEventListener("focus", () => show(at));
  svg.addEventListener("keydown", e => {
    const d = {ArrowLeft: -1, ArrowRight: 1}[e.key];
    if (d) { e.preventDefault(); show(Math.min(rows.length - 1, Math.max(0, at + d))); }
  });
  return card;
}

function start(all) {
  const $ = id => document.getElementById(id), last = all[all.length - 1];
  let range = RANGES[1][1];
  const stat = (label, value, cls) => el("div", {}, el("div", {className: "sub", textContent: label}), el("div", {className: cls, textContent: value}));
  $("hero").append(stat("Busy Index", Math.round(alloc("gpu")(last)) + " / 100", "big"),
    stat("Usable GPUs", `${intFmt(last.gpu_usable)} of ${intFmt(last.gpu_total)}`, "mid"),
    stat("CPU cores allocated", pctFmt(alloc("cpu")(last)), "mid"), stat("GPU queue", xFmt(pressure("gpu")(last)) + " capacity", "mid"),
    el("div", {className: "sub", textContent: "Updated " + when(last.time)}));
  if (Date.now() - last.time > STALE) {
    $("stale").textContent = `⚠ Data is stale. The last sample is from ${when(last.time)}.`; $("stale").hidden = false;
  }
  const render = () => {
    const rows = all.filter(r => last.time - r.time <= range);
    $("ranges").replaceChildren(...RANGES.map(([name, ms]) => {
      const b = el("button", {type: "button", textContent: name, onclick: () => { range = ms; render(); }});
      b.setAttribute("aria-pressed", ms === range); return b;
    }));
    $("charts").replaceChildren(...CHARTS.map(c => drawChart(c, rows)));
    const cols = CHARTS.flatMap(c => c.series.map(([n, , get]) => [`${c.title}: ${n}`, r => { const v = get(r); return v === null ? "n/a" : c.fmt(v); }]));
    $("table").replaceChildren(el("tr", {}, el("th", {textContent: "Time"}), ...cols.map(([n]) => el("th", {textContent: n}))),
      ...rows.slice(-96).reverse().map(r => el("tr", {}, el("td", {textContent: when(r.time)}), ...cols.map(([, f]) => el("td", {textContent: f(r)})))));
  };
  $("msg").hidden = true; $("app").hidden = false; render();
  let w = innerWidth; addEventListener("resize", () => { if (innerWidth !== w) { w = innerWidth; render(); } });
}

if (typeof document === "undefined") module.exports = {parseCSV, segments, niceStep, nearest, alloc, pressure, CHARTS};
else {
  // Data lives on the `data` branch so samples do not clutter the code history.
  const url = location.hostname.endsWith("github.io") ? "https://raw.githubusercontent.com/chansigit/sherlock-pulse/data/busy.csv" : "../data/busy.csv";
  fetch(url, {cache: "no-cache"}).then(r => { if (!r.ok) throw Error(r.status); return r.text(); })
    .then(t => { const rows = parseCSV(t); if (!rows.length) throw Error("empty"); start(rows); })
    .catch(e => { console.error(e); document.getElementById("msg").textContent = "No data available yet."; });
}
