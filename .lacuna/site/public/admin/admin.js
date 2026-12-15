// Private stats dashboard. Data comes from /admin/api/stats (a Pages Function).
const $ = (id) => document.getElementById(id);
const fmt = new Intl.NumberFormat("en-US");
const n = (v) => fmt.format(v ?? 0);
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const shortDate = (d) => new Date(`${d}T00:00:00Z`).toLocaleDateString("en-US", { month: "short", day: "numeric", timeZone: "UTC" });
const SVGNS = "http://www.w3.org/2000/svg";

let data = null;

async function load() {
  const btn = $("refresh");
  btn.disabled = true;
  $("updated").textContent = "Loading…";
  try {
    const res = await fetch("/admin/api/stats", { credentials: "same-origin", cache: "no-store" });
    if (!res.ok) {
      const body = await res.json().catch(() => ({}));
      throw new Error(body.error || `The stats service answered ${res.status}.`);
    }
    data = await res.json();
    $("error").hidden = true;
    render();
    $("updated").textContent = `Updated ${new Date(data.generatedAt).toLocaleTimeString([], { hour: "numeric", minute: "2-digit" })}`;
  } catch (e) {
    const msg = e instanceof TypeError
      ? "Your sign-in may have expired. Reload the page to sign in again."
      : e.message;
    showError(msg);
    $("updated").textContent = "";
  } finally {
    btn.disabled = false;
  }
}

function showError(msg) {
  $("error").textContent = msg;
  $("error").hidden = false;
}

function sumLast(rows, key, days) {
  return rows.slice(-days).reduce((s, r) => s + (r[key] || 0), 0);
}

function render() {
  const g = data.github || {};
  const s = data.site || {};
  const errs = [];
  if (g.error) errs.push(`GitHub: ${g.error}`);
  if (s.error) errs.push(s.error);
  if (errs.length) showError(errs.join(" · "));

  // Tiles
  const tiles = [
    { label: "ZIP downloads", value: g.zipTotal, note: "all time" },
    s.configured && !s.error
      ? { label: "Site visits", value: sumLast(s.days, "visits", 30), note: `${n(sumLast(s.days, "views", 30))} page views, 30 days` }
      : { label: "Site visits", value: null, note: s.configured ? "unavailable" : "not set up yet" },
    { label: "Repo views", value: g.views ? sumLast(g.views, "count", 30) : null, note: g.views ? `${n(sumLast(g.views, "uniques", 30))} daily uniques, 30 days` : "" },
    { label: "GitHub stars", value: g.stars, note: g.forks != null ? `${n(g.forks)} forks` : "" },
  ];
  $("tiles").innerHTML = tiles.map((t) => `
    <div class="tile">
      <div class="label">${esc(t.label)}</div>
      <div class="value">${t.value == null ? "–" : n(t.value)}</div>
      <div class="note">${esc(t.note)}</div>
    </div>`).join("");

  // Site chart
  if (!s.configured) {
    $("site-chart").innerHTML = `<p class="empty">Add the Cloudflare analytics settings to see website visitors here. See ADMIN.md in the site folder.</p>`;
  } else if (s.error) {
    $("site-chart").innerHTML = `<p class="empty">Couldn't load website numbers.</p>`;
  } else {
    lineChart($("site-chart"), s.days, [
      { key: "views", name: "Page views", color: "--series-1" },
      { key: "visits", name: "Visits", color: "--series-2" },
    ]);
  }

  // Repo views
  if (g.views?.length) {
    lineChart($("repo-chart"), g.views, [
      { key: "count", name: "Views", color: "--series-1" },
      { key: "uniques", name: "Uniques", color: "--series-2" },
    ]);
  } else {
    $("repo-chart").innerHTML = `<p class="empty">No repo views yet.</p>`;
  }

  // Downloads
  if (g.downloadHistory?.length) {
    lineChart($("dl-chart"), g.downloadHistory, [{ key: "total", name: "Downloads", color: "--series-1" }], { area: true });
  } else {
    $("dl-chart").innerHTML = `<p class="empty">No downloads yet.</p>`;
  }

  // Tables
  const siteOk = s.configured && !s.error;
  rankTable($("site-paths"), siteOk ? s.paths : null, "Page", "views", "Views");
  rankTable($("site-refs"), siteOk ? s.referrers : null, "Source", "views", "Views");
  rankTable($("site-countries"), siteOk ? s.countries : null, "Country", "views", "Views");
  rankTable($("gh-refs"), g.referrers, "Source", "count", "Views");
  rankTable($("gh-paths"), g.paths?.map((p) => ({ ...p, name: p.name.replace(/^\/lacuna-socratic\/lacuna/, "") || "/" })), "Page", "count", "Views");
  rankTable($("gh-assets"), g.assets?.map((a) => ({ name: `${a.tag} · ${a.asset}`, downloads: a.downloads })), "Release", "downloads", "Downloads");
}

function rankTable(el, rows, nameHead, key, valueHead) {
  if (!rows) { el.innerHTML = `<p class="empty">Not available.</p>`; return; }
  if (!rows.length) { el.innerHTML = `<p class="empty">Nothing yet.</p>`; return; }
  const max = Math.max(...rows.map((r) => r[key] || 0), 1);
  el.innerHTML = `<table>
    <thead><tr><th>${esc(nameHead)}</th><th class="num">${esc(valueHead)}</th></tr></thead>
    <tbody>${rows.slice(0, 10).map((r) => `
      <tr><td class="name" title="${esc(r.name)}">${esc(r.name)}<div class="bar" style="width:${(100 * (r[key] || 0) / max).toFixed(1)}%"></div></td>
      <td class="num">${n(r[key])}</td></tr>`).join("")}
    </tbody></table>`;
}

// ---------- Line chart with crosshair tooltip and table view ----------

function niceMax(v) {
  if (v <= 4) return 4;
  const p = 10 ** Math.floor(Math.log10(v));
  for (const m of [1, 2, 2.5, 5, 10]) if (m * p >= v) return m * p;
  return 10 * p;
}

function el(tag, attrs = {}, parent) {
  const e = document.createElementNS(SVGNS, tag);
  for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, v);
  if (parent) parent.appendChild(e);
  return e;
}

function lineChart(host, rows, series, opts = {}) {
  host.innerHTML = "";
  if (series.length > 1) {
    const lg = document.createElement("div");
    lg.className = "legend";
    lg.innerHTML = series.map((s) => `<span><i style="background:var(${s.color})"></i>${esc(s.name)}</span>`).join("");
    host.appendChild(lg);
  }
  const W = Math.max(host.clientWidth || 600, 280), H = 220;
  const m = { t: 10, r: 96, b: 26, l: 40 };
  const iw = W - m.l - m.r, ih = H - m.t - m.b;
  const max = niceMax(Math.max(...rows.flatMap((r) => series.map((s) => r[s.key] || 0)), 0));
  const x = (i) => m.l + (rows.length === 1 ? iw / 2 : (i * iw) / (rows.length - 1));
  const y = (v) => m.t + ih - (v / max) * ih;

  const svg = el("svg", { viewBox: `0 0 ${W} ${H}`, width: W, height: H, role: "img",
    "aria-label": `${series.map((s) => s.name).join(" and ")} by day` }, host);
  const axis = el("g", { class: "axis" }, svg);
  for (let k = 0; k <= 4; k++) {
    const v = (max / 4) * k;
    el("line", { class: k === 0 ? "baseline" : "grid-line", x1: m.l, x2: m.l + iw, y1: y(v), y2: y(v) }, axis);
    const t = el("text", { x: m.l - 8, y: y(v) + 4, "text-anchor": "end" }, axis);
    t.textContent = n(v);
  }
  const ticks = Math.min(rows.length, Math.max(2, Math.floor(iw / 90)));
  const seen = new Set();
  for (let k = 0; k < ticks; k++) {
    const i = ticks === 1 ? 0 : Math.round((k * (rows.length - 1)) / (ticks - 1));
    if (seen.has(i)) continue;
    seen.add(i);
    const t = el("text", { x: x(i), y: H - 6, "text-anchor": k === 0 ? "start" : k === ticks - 1 ? "end" : "middle" }, axis);
    t.textContent = shortDate(rows[i].date);
  }

  const labels = [];
  for (const s of series) {
    const pts = rows.map((r, i) => `${x(i).toFixed(1)},${y(r[s.key] || 0).toFixed(1)}`);
    if (opts.area) {
      el("path", { class: "area", fill: `var(${s.color})`,
        d: `M${x(0)},${y(0)} L${pts.join(" L")} L${x(rows.length - 1)},${y(0)} Z` }, svg);
    }
    el("polyline", { class: "series", stroke: `var(${s.color})`, points: pts.join(" ") }, svg);
    if (rows.length === 1) el("circle", { class: "dot", cx: x(0), cy: y(rows[0][s.key] || 0), r: 4, fill: `var(${s.color})` }, svg);
    const last = rows[rows.length - 1][s.key] || 0;
    labels.push({ y: y(last), text: `${n(last)} ${series.length > 1 ? s.name.toLowerCase() : ""}`.trim() });
  }
  // End labels, nudged apart so they never overlap.
  labels.sort((a, b) => a.y - b.y);
  for (let i = 1; i < labels.length; i++) if (labels[i].y - labels[i - 1].y < 14) labels[i].y = labels[i - 1].y + 14;
  for (const l of labels) {
    const t = el("text", { class: "end-label", x: x(rows.length - 1) + 8, y: l.y + 4 }, svg);
    t.textContent = l.text.length > 16 ? l.text.slice(0, 15) + "…" : l.text;
  }

  // Hover layer
  const cross = el("line", { class: "cross", y1: m.t, y2: m.t + ih, visibility: "hidden" }, svg);
  const dots = series.map((s) => el("circle", { class: "dot", r: 4, fill: `var(${s.color})`, visibility: "hidden" }, svg));
  const hit = el("rect", { x: m.l - 10, y: 0, width: iw + 20, height: H, fill: "transparent" }, svg);
  const tip = $("tip");
  const move = (ev) => {
    const box = svg.getBoundingClientRect();
    const px = ((ev.clientX - box.left) / box.width) * W;
    const i = Math.max(0, Math.min(rows.length - 1, Math.round(((px - m.l) / iw) * (rows.length - 1))));
    const r = rows[i];
    cross.setAttribute("x1", x(i)); cross.setAttribute("x2", x(i)); cross.setAttribute("visibility", "visible");
    series.forEach((s, k) => {
      dots[k].setAttribute("cx", x(i)); dots[k].setAttribute("cy", y(r[s.key] || 0)); dots[k].setAttribute("visibility", "visible");
    });
    tip.innerHTML = `<b>${shortDate(r.date)}</b><br>${series.map((s) =>
      `<i style="background:var(${s.color})"></i>${esc(s.name)} <b>${n(r[s.key])}</b>`).join("<br>")}`;
    tip.hidden = false;
    const tx = ev.clientX + 14, tw = tip.offsetWidth;
    tip.style.left = `${tx + tw > window.innerWidth - 8 ? ev.clientX - tw - 14 : tx}px`;
    tip.style.top = `${ev.clientY + 14}px`;
  };
  const leave = () => {
    tip.hidden = true;
    cross.setAttribute("visibility", "hidden");
    dots.forEach((d) => d.setAttribute("visibility", "hidden"));
  };
  hit.addEventListener("pointermove", move);
  hit.addEventListener("pointerleave", leave);

  // Table view
  const det = document.createElement("details");
  det.innerHTML = `<summary>Show as table</summary><table>
    <thead><tr><th>Date</th>${series.map((s) => `<th class="num">${esc(s.name)}</th>`).join("")}</tr></thead>
    <tbody>${rows.slice().reverse().map((r) => `<tr><td>${shortDate(r.date)}</td>${series.map((s) => `<td class="num">${n(r[s.key])}</td>`).join("")}</tr>`).join("")}</tbody>
  </table>`;
  host.appendChild(det);
}

$("refresh").addEventListener("click", load);
let resizeTimer;
window.addEventListener("resize", () => {
  clearTimeout(resizeTimer);
  resizeTimer = setTimeout(() => data && render(), 150);
});
load();
