/* Rat Accountability Atlas – reines Client-JS, keine Abhaengigkeiten ausser Leaflet (CDN). */
const state = { meta: null, rows: {}, loading: {}, active: new Set() };
const $ = (id) => document.getElementById(id);

const map = L.map("map", { preferCanvas: true, worldCopyJump: true }).setView([39.5, -90], 4);
L.tileLayer("https://{s}.basemaps.cartocdn.com/light_all/{z}/{x}/{y}{r}.png", {
  maxZoom: 18, attribution: "&copy; OpenStreetMap contributors &copy; CARTO"
});
const layer = L.layerGroup().addTo(map);

function parseCSV(text) {
  const lines = text.split(/\r?\n/);
  const head = lines[0].split(",");
  const out = [];
  for (let i = 1; i < lines.length; i++) {
    const l = lines[i];
    if (!l) continue;
    const cells = [];
    let cur = "", inQ = false;
    for (let j = 0; j < l.length; j++) {
      const ch = l[j];
      if (inQ) {
        if (ch === '"') { if (l[j + 1] === '"') { cur += '"'; j++; } else inQ = false; }
        else cur += ch;
      } else if (ch === '"') inQ = true;
      else if (ch === ",") { cells.push(cur); cur = ""; }
      else cur += ch;
    }
    cells.push(cur);
    const o = {};
    head.forEach((h, k) => o[h] = cells[k] || "");
    out.push(o);
  }
  return out;
}

async function loadCity(slug) {
  if (state.rows[slug] || state.loading[slug]) return state.loading[slug];
  state.loading[slug] = (async () => {
    $("status").textContent = "loading " + slug + " …";
    const r = await fetch("data/" + slug + ".csv");
    const t = await r.text();
    state.rows[slug] = parseCSV(t);
    $("status").textContent = "";
  })();
  return state.loading[slug];
}

function inRange(r) {
  const d = r.created_date || "";
  if ($("from").value && d < $("from").value) return false;
  if ($("to").value && d > $("to").value) return false;
  return true;
}

function median(a) {
  if (!a.length) return null;
  const s = [...a].sort((x, y) => x - y);
  const m = Math.floor(s.length / 2);
  return s.length % 2 ? s[m] : (s[m - 1] + s[m]) / 2;
}

function computeFiltered() {
  const rows = [];
  for (const slug of state.active) {
    const all = state.rows[slug] || [];
    for (const r of all) if (inRange(r)) rows.push(r);
  }
  return rows;
}

function render() {
  const rows = computeFiltered();
  const byCity = {};
  let closed = 0, withClose = 0, days = [], geo = 0;
  const cells = {}, addr = {};
  let minD = null, maxD = null;
  for (const r of rows) {
    const c = r.city;
    const b = byCity[c] || (byCity[c] = { n: 0, closed: 0, withClose: 0, days: [], geo: 0 });
    b.n++;
    if (r.created_date) { if (!minD || r.created_date < minD) minD = r.created_date; if (!maxD || r.created_date > maxD) maxD = r.created_date; }
    if (/closed|resolved|completed/i.test(r.status || "")) b.closed++;
    if (r.created_date && r.closed_date) {
      const d = (new Date(r.closed_date) - new Date(r.created_date)) / 86400000;
      if (d >= 0 && d < 3650) { b.days.push(d); days.push(d); b.withClose++; withClose++; }
    }
    if (r.latitude && r.longitude) {
      geo++; b.geo++;
      const key = (Math.round(r.latitude/0.005)*0.005).toFixed(3) + "," + (Math.round(r.longitude/0.005)*0.005).toFixed(3);
      (cells[key] || (cells[key] = { n: 0, c: c })).n++;
    }
    if (r.address) {
      const k = c + "|" + r.address.toUpperCase().trim();
      (addr[k] || (addr[k] = { n: 0, city: c, address: r.address, geo: r.latitude && r.longitude })).n++;
    }
  }
  // KPIs
  const meta = state.meta.cities;
  let html = "";
  const totals = { n: rows.length, pop: 0 };
  for (const m of meta) {
    if (!state.active.has(m.slug)) continue;
    const b = byCity[m.name] || { n: 0, closed: 0, withClose: 0, days: [], geo: 0 };
    totals.pop += m.population;
    const rate = m.population ? (b.n / m.population * 100000).toFixed(0) : "–";
    const cRate = (b.closed / (b.n || 1) * 100).toFixed(1);
    const med = median(b.days);
    html += `<div class="kpi"><div class="city">${m.name}, ${m.state}</div>
      <div class="big">${b.n.toLocaleString()}</div><div class="muted">in filter (sample)</div>
      <div class="row2"><span title="Records per 100,000 residents in the sample">${rate}</span> per 100k</div>
      <div class="row2"><span>${cRate}%</span> closed/resolved</div>
      <div class="row2"><span>${med === null ? "n/a" : med.toFixed(1)}</span> median days to close</div>
      <div class="row2 muted">official total ${m.total_complaints.toLocaleString()} · ${m.sample_with_coords.toLocaleString()}/${m.sample_records.toLocaleString()} geocoded</div></div>`;
  }
  if (!html) html = `<div class="muted">Select at least one city.</div>`;
  $("kpis").innerHTML = html;

  // Map bubbles
  layer.clearLayers();
  const entries = Object.entries(cells);
  const max = entries.reduce((a, [, v]) => Math.max(a, v.n), 1);
  for (const [key, v] of entries) {
    const [la, lo] = key.split(",").map(Number);
    const t = Math.sqrt(v.n / max);
    L.circleMarker([la, lo], {
      radius: 3 + 12 * t, color: "#b2182b", weight: 1,
      fillColor: v.n > max * 0.25 ? "#67001f" : "#d6604d", fillOpacity: 0.25 + 0.55 * t
    }).bindPopup(`<b>${v.c}</b><br>${v.n} complaint(s) in this ~0.2 km cell`).addTo(layer);
  }
  // Coverage table
  let cov = `<table><tr><th>City</th><th>Dataset</th><th>Official total</th><th>Sample</th><th>Geocoded</th><th>Sample range</th></tr>`;
  for (const m of meta) {
    const on = state.active.has(m.slug) ? "" : ' class="off"';
    cov += `<tr${on}><td>${m.name}, ${m.state}</td><td><a href="${m.source_url}" target="_blank" rel="noopener">${m.dataset_id}</a></td>
      <td>${m.total_complaints.toLocaleString()}</td><td>${m.sample_records.toLocaleString()}</td>
      <td>${m.sample_with_coords.toLocaleString()} (${(m.sample_with_coords / m.sample_records * 100).toFixed(1)}%)</td>
      <td>${m.sample_from || "?"} → ${m.sample_to || "?"}</td></tr>`;
  }
  cov += `</table><p class="muted small">Sources: ${meta.map(m => m.note).join(" ")}</p>`;
  $("coverage").innerHTML = cov;

  // Hotspots
  const top = Object.values(addr).sort((a, b) => b.n - a.n).slice(0, 12);
  let hs = `<table><tr><th>#</th><th>Address</th><th>City</th><th>Complaints</th></tr>`;
  top.forEach((t, i) => hs += `<tr><td>${i + 1}</td><td>${t.address}</td><td>${t.city}</td><td>${t.n}</td></tr>`);
  hs += "</table>";
  if (!top.length) hs = `<div class="muted">No addresses in filter.</div>`;
  $("hotspots").innerHTML = hs;
  $("status").textContent = `${rows.length.toLocaleString()} records in filter · ${Object.keys(cells).length.toLocaleString()} map cells` +
    (minD ? ` · ${minD} → ${maxD}` : "");
}

function downloadCSV() {
  const rows = computeFiltered();
  const cols = ["city", "record_id", "created_date", "closed_date", "complaint_type", "detail", "status", "address", "latitude", "longitude", "source_dataset"];
  const esc = (v) => '"' + String(v == null ? "" : v).replace(/"/g, '""') + '"';
  const body = [cols.join(",")].concat(rows.map(r => cols.map(c => esc(r[c])).join(","))).join("\n");
  const blob = new Blob([body], { type: "text/csv;charset=utf-8" });
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = `rat_complaints_${$("from").value || "start"}_${$("to").value || "end"}.csv`;
  a.click();
  URL.revokeObjectURL(a.href);
}

async function init() {
  const r = await fetch("data/cities.json");
  state.meta = await r.json();
  $("gen").textContent = "Pulled " + state.meta.generated + ".";
  const box = $("cityBoxes");
  state.meta.cities.forEach(m => {
    const lab = document.createElement("label");
    lab.className = "chip";
    lab.innerHTML = `<input type="checkbox" data-slug="${m.slug}" checked> ${m.name}`;
    lab.querySelector("input").addEventListener("change", async (e) => {
      const slug = e.target.dataset.slug, name = m.name;
      if (e.target.checked) { state.active.add(slug); await loadCity(slug); }
      else { state.active.delete(slug); render(); }
      render();
    });
    box.appendChild(lab);
    state.active.add(m.slug);
  });
  for (const m of state.meta.cities) await loadCity(m.slug);
  $("from").addEventListener("change", render);
  $("to").addEventListener("change", render);
  $("reset").addEventListener("click", () => { $("from").value = ""; $("to").value = ""; render(); });
  $("dl").addEventListener("click", downloadCSV);
  render();
  const bounds = [];
  for (const slug of state.active) for (const r of state.rows[slug] || []) if (r.latitude && r.longitude) { bounds.push([+r.latitude, +r.longitude]); if (bounds.length > 5000) break; }
  if (bounds.length) map.fitBounds(bounds, { padding: [20, 20] });
}
init();
