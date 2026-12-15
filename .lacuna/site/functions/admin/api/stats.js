// GET /admin/api/stats: the data behind the private dashboard at /admin.
//
// Runs on Cloudflare Pages Functions, never in the browser, so the tokens below
// stay on Cloudflare. Cloudflare Access guards /admin/* on lacunamethod.net; this
// function also checks the Access login itself, so a request that slips past
// Access (for example through the pages.dev address) gets nothing.
//
// Settings (Cloudflare Pages > lacuna > Settings > Variables and Secrets):
//   ACCESS_TEAM_DOMAIN  your Zero Trust team domain, e.g. lacuna.cloudflareaccess.com
//   ACCESS_AUD          the Application Audience (AUD) tag of the Access application
//   GITHUB_TOKEN        fine-grained PAT, owner lacuna-socratic, repos lacuna and
//                       lacuna-stats, Administration: read + Contents: read (secret)
//   CF_API_TOKEN        Cloudflare API token with Account Analytics: Read (secret)
//   CF_ACCOUNT_ID       your Cloudflare account ID
//   CF_WA_SITE_TAG      the Web Analytics site tag for lacunamethod.net
// The site section is skipped when the three CF_* values are missing.

const REPO = "lacuna-socratic/lacuna";
const STATS_REPO = "lacuna-socratic/lacuna-stats";
const SITE_DAYS = 30;

export async function onRequestGet({ request, env }) {
  const who = await verifyAccess(request, env);
  if (!who) return json({ error: "Not signed in through Cloudflare Access." }, 403);

  const [github, site] = await Promise.all([
    githubStats(env).catch((e) => ({ error: String(e.message || e) })),
    siteStats(env).catch((e) => ({ configured: true, error: String(e.message || e) })),
  ]);
  return json({ generatedAt: new Date().toISOString(), viewer: who, github, site });
}

function json(body, status = 200) {
  return new Response(JSON.stringify(body), {
    status,
    headers: {
      "Content-Type": "application/json; charset=utf-8",
      "Cache-Control": "no-store",
      "X-Robots-Tag": "noindex",
    },
  });
}

// ---------- Cloudflare Access ----------

function b64urlBytes(s) {
  s = s.replace(/-/g, "+").replace(/_/g, "/");
  while (s.length % 4) s += "=";
  return Uint8Array.from(atob(s), (c) => c.charCodeAt(0));
}

async function verifyAccess(request, env) {
  const team = (env.ACCESS_TEAM_DOMAIN || "").replace(/^https?:\/\//, "").replace(/\/+$/, "");
  const aud = env.ACCESS_AUD || "";
  const token = request.headers.get("Cf-Access-Jwt-Assertion");
  if (!team || !aud || !token) return null;
  const parts = token.split(".");
  if (parts.length !== 3) return null;
  try {
    const dec = new TextDecoder();
    const header = JSON.parse(dec.decode(b64urlBytes(parts[0])));
    const payload = JSON.parse(dec.decode(b64urlBytes(parts[1])));
    if (header.alg !== "RS256") return null;
    const res = await fetch(`https://${team}/cdn-cgi/access/certs`, { cf: { cacheTtl: 3600 } });
    const { keys = [] } = await res.json();
    const jwk = keys.find((k) => k.kid === header.kid);
    if (!jwk) return null;
    const key = await crypto.subtle.importKey(
      "jwk", jwk, { name: "RSASSA-PKCS1-v1_5", hash: "SHA-256" }, false, ["verify"]);
    const ok = await crypto.subtle.verify(
      "RSASSA-PKCS1-v1_5", key, b64urlBytes(parts[2]),
      new TextEncoder().encode(`${parts[0]}.${parts[1]}`));
    if (!ok) return null;
    const auds = Array.isArray(payload.aud) ? payload.aud : [payload.aud];
    const now = Date.now() / 1000;
    if (!auds.includes(aud)) return null;
    if (payload.iss !== `https://${team}`) return null;
    if (!payload.exp || payload.exp < now) return null;
    if (payload.nbf && payload.nbf > now + 60) return null;
    return payload.email || "signed in";
  } catch {
    return null;
  }
}

// ---------- GitHub: daily history from lacuna-stats, plus live numbers ----------

async function gh(env, path, raw = false) {
  const res = await fetch(`https://api.github.com${path}`, {
    headers: {
      Accept: raw ? "application/vnd.github.raw+json" : "application/vnd.github+json",
      "X-GitHub-Api-Version": "2022-11-28",
      "User-Agent": "lacuna-admin",
      ...(env.GITHUB_TOKEN ? { Authorization: `Bearer ${env.GITHUB_TOKEN}` } : {}),
    },
  });
  if (res.status === 404 && raw) return "";
  if (!res.ok) throw new Error(`GitHub ${path.split("?")[0]}: ${res.status}`);
  return raw ? res.text() : res.json();
}

function parseCsv(text) {
  const rows = [];
  let row = [], cell = "", q = false;
  for (let i = 0; i < text.length; i++) {
    const c = text[i];
    if (q) {
      if (c === '"' && text[i + 1] === '"') { cell += '"'; i++; }
      else if (c === '"') q = false;
      else cell += c;
    } else if (c === '"') q = true;
    else if (c === ",") { row.push(cell); cell = ""; }
    else if (c === "\n") { row.push(cell.replace(/\r$/, "")); rows.push(row); row = []; cell = ""; }
    else cell += c;
  }
  if (cell || row.length) { row.push(cell); rows.push(row); }
  const [head, ...body] = rows.filter((r) => r.length > 1 || r[0]);
  if (!head) return [];
  return body.map((r) => Object.fromEntries(head.map((h, i) => [h, r[i] ?? ""])));
}

async function githubStats(env) {
  const csv = (name) => gh(env, `/repos/${STATS_REPO}/contents/data/${name}`, true).then(parseCsv);
  const live = (p) => gh(env, `/repos/${REPO}${p}`).catch(() => null);

  const [views, clones, downloads, referrers, paths, repo, liveViews, liveClones, liveRefs, livePaths, releases] =
    await Promise.all([
      csv("views.csv"), csv("clones.csv"), csv("downloads.csv"), csv("referrers.csv"), csv("paths.csv"),
      gh(env, `/repos/${REPO}`),
      live("/traffic/views"), live("/traffic/clones"),
      live("/traffic/popular/referrers"), live("/traffic/popular/paths"),
      gh(env, `/repos/${REPO}/releases?per_page=100`),
    ]);

  // Saved history, with today's live 14-day window laid over it (newer counts win).
  const daily = (saved, fresh) => {
    const m = new Map(saved.map((r) => [r.date, { date: r.date, count: +r.count, uniques: +r.uniques }]));
    for (const it of fresh || []) {
      const date = it.timestamp.slice(0, 10);
      if (date >= repo.created_at.slice(0, 10)) m.set(date, { date, count: it.count, uniques: it.uniques });
    }
    return [...m.values()].sort((a, b) => a.date.localeCompare(b.date));
  };

  const assets = releases.flatMap((r) =>
    (r.assets || []).map((a) => ({ tag: r.tag_name, asset: a.name, downloads: a.download_count })));
  const zipTotal = assets.reduce((s, a) => s + a.downloads, 0);

  // Download total per saved day, then today's live total.
  const byDay = new Map();
  for (const r of downloads) byDay.set(r.date, (byDay.get(r.date) || 0) + +r.downloads);
  const today = new Date().toISOString().slice(0, 10);
  byDay.set(today, zipTotal);
  const downloadHistory = [...byDay].sort((a, b) => a[0].localeCompare(b[0]))
    .map(([date, total]) => ({ date, total }));

  const latest = (rows) => {
    const d = rows.reduce((m, r) => (r.date > m ? r.date : m), "");
    return rows.filter((r) => r.date === d);
  };
  const refs = liveRefs ?? latest(referrers);
  const pops = livePaths ?? latest(paths);

  return {
    repo: REPO,
    createdAt: repo.created_at,
    stars: repo.stargazers_count,
    forks: repo.forks_count,
    watchers: repo.subscribers_count,
    zipTotal,
    assets,
    views: daily(views, liveViews?.views),
    clones: daily(clones, liveClones?.clones),
    downloadHistory,
    referrers: refs.map((r) => ({ name: r.referrer, count: +r.count, uniques: +r.uniques })),
    paths: pops.map((p) => ({ name: p.path, count: +p.count, uniques: +p.uniques })),
    trafficIsLive: !!liveViews,
  };
}

// ---------- Cloudflare Web Analytics ----------

async function siteStats(env) {
  if (!env.CF_API_TOKEN || !env.CF_ACCOUNT_ID || !env.CF_WA_SITE_TAG) return { configured: false };
  const iso = (d) => d.toISOString().slice(0, 10);
  const end = new Date();
  const start = new Date(end.getTime() - (SITE_DAYS - 1) * 864e5);
  const safe = (s) => String(s).replace(/[^A-Za-z0-9_-]/g, "");
  const filter = `{ siteTag: "${safe(env.CF_WA_SITE_TAG)}", date_geq: "${iso(start)}", date_leq: "${iso(end)}" }`;
  const group = (alias, dim, limit, order) =>
    `${alias}: rumPageloadEventsAdaptiveGroups(limit: ${limit}, filter: ${filter}, orderBy: [${order}]) { count sum { visits } dimensions { ${dim} } }`;
  const query = `{ viewer { accounts(filter: { accountTag: "${safe(env.CF_ACCOUNT_ID)}" }) {
    ${group("days", "date", 100, "date_ASC")}
    ${group("paths", "requestPath", 15, "count_DESC")}
    ${group("referrers", "refererHost", 15, "count_DESC")}
    ${group("countries", "countryName", 15, "count_DESC")}
    ${group("devices", "deviceType", 6, "count_DESC")}
  } } }`;

  const res = await fetch("https://api.cloudflare.com/client/v4/graphql", {
    method: "POST",
    headers: { Authorization: `Bearer ${env.CF_API_TOKEN}`, "Content-Type": "application/json" },
    body: JSON.stringify({ query }),
  });
  const body = await res.json();
  if (body.errors?.length) throw new Error(`Cloudflare: ${body.errors[0].message}`);
  const acct = body.data?.viewer?.accounts?.[0] || {};
  const rows = (k, dim) => (acct[k] || []).map((g) => ({
    name: g.dimensions[dim] || "(none)", views: g.count, visits: g.sum?.visits ?? 0,
  }));

  // Fill missing days with zeros so the chart has an even time axis.
  const got = new Map(rows("days", "date").map((r) => [r.name, r]));
  const days = [];
  for (let t = start.getTime(); t <= end.getTime(); t += 864e5) {
    const d = iso(new Date(t));
    const r = got.get(d);
    days.push({ date: d, views: r?.views ?? 0, visits: r?.visits ?? 0 });
  }
  return {
    configured: true,
    rangeDays: SITE_DAYS,
    days,
    paths: rows("paths", "requestPath"),
    referrers: rows("referrers", "refererHost").map((r) => ({ ...r, name: r.name === "(none)" ? "Direct / none" : r.name })),
    countries: rows("countries", "countryName"),
    devices: rows("devices", "deviceType"),
  };
}
