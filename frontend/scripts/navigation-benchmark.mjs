import { createRequire } from "node:module";
import { mkdir, writeFile } from "node:fs/promises";
import path from "node:path";

const require = createRequire(import.meta.url);
const { chromium } = require(process.env.PLAYWRIGHT_PACKAGE);
const chromePath = process.env.CHROME_PATH || "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe";
const target = process.env.TARGET || "prod";
const baseURL = target === "dev" ? "http://localhost:3002" : "http://localhost:3000";
const cpuThrottle = Number(process.env.CPU_THROTTLE || 1);
const loops = Number(process.env.LOOPS || 5);
const routes = ["/history", "/advisor", "/account", "/history", "/vehicles", "/cost", "/installment", "/"];
const headings = {
  "/history": "Yêu cầu của tôi", "/advisor": "Hỏi về xe điện VinFast", "/account": "Tổng quan",
  "/vehicles": "Catalog xe VinFast", "/cost": "Công cụ tính chi phí sử dụng", "/installment": "Ước tính trả góp", "/": "",
};

const browser = await chromium.launch({ headless: true, executablePath: chromePath, args: ["--disable-dev-shm-usage"] });
const context = await browser.newContext({ viewport: { width: 1600, height: 950 }, deviceScaleFactor: 1 });
const page = await context.newPage();
const cdp = await context.newCDPSession(page);
if (cpuThrottle !== 1) await cdp.send("Emulation.setCPUThrottlingRate", { rate: cpuThrottle });
await page.addInitScript(() => {
  localStorage.setItem("xe-x-access-token", "navigation-benchmark-only");
  window.__navBench = { documentId: crypto.randomUUID(), started: 0, shifts: [], longTasks: [], headerReplacements: 0, authReplacements: 0 };
  const state = window.__navBench;
  let header = null, auth = null;
  new MutationObserver(() => {
    const nextHeader = document.querySelector(".site-header");
    if (header && nextHeader && nextHeader !== header) state.headerReplacements++;
    if (nextHeader) header = nextHeader;
    const nextAuth = nextHeader?.querySelector(".header-auth-actions, .header-profile");
    if (auth && nextAuth && nextAuth !== auth) state.authReplacements++;
    if (nextAuth) auth = nextAuth;
  }).observe(document, { childList: true, subtree: true });
  document.addEventListener("click", event => {
    const link = event.target instanceof Element ? event.target.closest("a[href]") : null;
    if (link?.getAttribute("href") === state.targetRoute) state.started = performance.now();
  }, true);
  try {
    new PerformanceObserver(list => state.shifts.push(...list.getEntries().map(e => ({ at: e.startTime, value: e.value, recentInput: e.hadRecentInput, sources: e.sources })))).observe({ type: "layout-shift", buffered: true });
    new PerformanceObserver(list => state.longTasks.push(...list.getEntries().map(e => ({ at: e.startTime, duration: e.duration })))).observe({ type: "longtask", buffered: true });
  } catch {}
});
await page.route("**/api/v1/**", async route => {
  const request = route.request();
  const cors = { "access-control-allow-origin": baseURL, "access-control-allow-methods": "GET, POST, PATCH, OPTIONS", "access-control-allow-headers": "accept, authorization, content-type", vary: "Origin" };
  if (request.method() === "OPTIONS") return route.fulfill({ status: 204, headers: cors });
  if (new URL(request.url()).pathname.endsWith("/auth/me")) return route.fulfill({ status: 200, contentType: "application/json", headers: cors, body: JSON.stringify({ id: "benchmark-user", email: "benchmark@example.test", role: "customer", full_name: "Benchmark User" }) });
  if (new URL(request.url()).pathname.endsWith("/leads/mine")) return route.fulfill({ status: 200, contentType: "application/json", headers: cors, body: JSON.stringify({ items: [] }) });
  const response = await route.fetch();
  const headers = { ...response.headers(), ...cors };
  await route.fulfill({ response, headers });
});

const requests = [];
const consoleIssues = [];
const documentNavigations = [];
page.on("request", request => requests.push({ url: request.url(), method: request.method(), startedAt: Date.now(), resourceType: request.resourceType() }));
page.on("requestfinished", async request => {
  const item = requests.findLast(x => x.url === request.url() && x.method === request.method() && x.durationMs == null);
  if (item) { item.durationMs = Math.round(request.timing().responseEnd); try { item.status = (await request.response())?.status(); } catch {} }
});
page.on("requestfailed", request => { const item = requests.findLast(x => x.url === request.url() && x.durationMs == null); if (item) item.failure = request.failure()?.errorText; });
page.on("framenavigated", frame => { if (frame === page.mainFrame()) documentNavigations.push({ at: Date.now(), url: frame.url() }); });
page.on("console", msg => { if (msg.type() === "warning" || msg.type() === "error") consoleIssues.push({ type: msg.type(), text: msg.text().slice(0, 400) }); });
page.on("pageerror", error => consoleIssues.push({ type: "pageerror", text: String(error).slice(0, 400) }));

async function waitForRoute(route) {
  const heading = headings[route];
  await page.waitForFunction(({ route, heading }) => {
    if (location.pathname !== route) return false;
    const title = document.querySelector("main h1");
    if (!title) return false;
    return !heading || title.textContent.trim() === heading;
  }, { route, heading }, { timeout: 30000, polling: 50 }).catch(async error => {
    console.error("Route heading missing", route, await page.locator("main").innerText().catch(() => "<no main>"));
    throw error;
  });
}
async function clickRoute(route) {
  const point = await page.evaluate(route => {
    if (route === "/history") {
      const menu = document.querySelector(".nav-more");
      if (menu) menu.open = true;
    }
    const selector = route === "/account"
      ? ".header-profile:not(.header-profile--mobile)"
      : route === "/history"
        ? location.pathname === "/account"
          ? ".account-list-head a[href='/history']"
          : ".nav-popover a[href='/history']"
        : `.desktop-nav a[href="${route}"]`;
    const link = document.querySelector(selector);
    if (!link) throw new Error(`Navigation link not found: ${route}`);
    const rect = link.getBoundingClientRect();
    window.__navBench.targetRoute = route;
    return { x: rect.left + rect.width / 2, y: rect.top + rect.height / 2, geometry: { clientWidth: document.documentElement.clientWidth, scrollHeight: document.documentElement.scrollHeight, scrollY: window.scrollY } };
  }, route);
  const startedAt = Date.now();
  await page.mouse.click(point.x, point.y);
  return { startedAt, geometry: point.geometry };
}

const results = [];
let documentId;
for (let loop = 0; loop < loops; loop++) {
  const initialStarted = Date.now();
  await page.goto(`${baseURL}/history`, { waitUntil: "domcontentloaded", timeout: 60000 });
  await waitForRoute("/history");
  await page.waitForFunction(() => Boolean(document.querySelector(".header-profile:not(.header-profile--mobile)")), null, { timeout: 5000, polling: 50 }).catch(async () => console.error("Profile link unavailable", await page.locator(".header-actions").innerText().catch(() => "<no header>"), requests.filter(r => r.url.includes("/auth/me"))));
  const loopDocumentId = await page.evaluate(() => window.__navBench.documentId);
  for (let i = 1; i < routes.length; i++) {
    const from = routes[i - 1], to = routes[i];
    const navCountBefore = documentNavigations.length;
    const profileThisNavigation = process.env.CPU_PROFILE === "1" && to === "/" && loop === 0;
    if (profileThisNavigation) { await cdp.send("Profiler.enable"); await cdp.send("Profiler.start"); }
    const { startedAt: clickStarted, geometry: geometryBefore } = await clickRoute(to);
    await waitForRoute(to);
    let cpuProfileTop = null;
    if (profileThisNavigation) {
      const { profile } = await cdp.send("Profiler.stop");
      const totals = new Map();
      const frames = new Map(profile.nodes.map(node => [node.id, node.callFrame]));
      const parents = new Map();
      for (const node of profile.nodes) for (const childId of node.children || []) parents.set(childId, node.id);
      const stackFor = id => {
        const stack = [];
        let current = id;
        while (current != null && stack.length < 12) {
          const frame = frames.get(current);
          if (frame) stack.push(`${frame.functionName || "(anonymous)"} @ ${frame.url || "native"}`);
          current = parents.get(current);
        }
        return stack.reverse();
      };
      const nodeSelf = new Map();
      for (let i = 0; i < profile.samples.length; i++) {
        nodeSelf.set(profile.samples[i], (nodeSelf.get(profile.samples[i]) || 0) + (profile.timeDeltas[i] || 0) / 1000);
        const frame = frames.get(profile.samples[i]);
        if (!frame) continue;
        const key = `${frame.functionName || "(anonymous)"} @ ${frame.url || "native"}`;
        const entry = totals.get(key) || { function: frame.functionName || "(anonymous)", url: frame.url || "native", selfMs: 0 };
        entry.selfMs += (profile.timeDeltas[i] || 0) / 1000;
        totals.set(key, entry);
      }
      cpuProfileTop = [...totals.values()].sort((a, b) => b.selfMs - a.selfMs).slice(0, 20).map(entry => ({ ...entry, selfMs: Number(entry.selfMs.toFixed(2)) }));
      cpuProfileTop.push(...profile.nodes.filter(node => node.callFrame.functionName === "getBoundingClientRect").sort((a, b) => (nodeSelf.get(b.id) || 0) - (nodeSelf.get(a.id) || 0)).slice(0, 3).map(node => ({ function: "getBoundingClientRect stack", selfMs: Number((nodeSelf.get(node.id) || 0).toFixed(2)), stack: stackFor(node.id) })));
    }
    const visible = await page.evaluate(() => ({
      ms: performance.now() - window.__navBench.started,
      documentId: window.__navBench.documentId,
      navigationEntries: performance.getEntriesByType("navigation").length,
      headingTop: document.querySelector("main h1")?.getBoundingClientRect().top ?? null,
      geometryAfter: { clientWidth: document.documentElement.clientWidth, scrollHeight: document.documentElement.scrollHeight, scrollY: window.scrollY },
      shifts: window.__navBench.shifts.filter(x => x.at >= window.__navBench.started).map(x => ({ ...x, sources: x.sources?.map(source => ({ node: source.node?.nodeName, className: source.node?.className?.toString?.() ?? "", previousRect: source.previousRect, currentRect: source.currentRect })) ?? [] })),
      longTasks: window.__navBench.longTasks.filter(x => x.at >= window.__navBench.started),
      headerReplacements: window.__navBench.headerReplacements,
      authReplacements: window.__navBench.authReplacements,
    }));
    let dataReadyMs = null;
    if (to === "/account" || to === "/history") {
      await page.waitForFunction(() => document.querySelector('.account-page[data-account-ready="true"]'), null, { timeout: 30000, polling: 50 });
      dataReadyMs = await page.evaluate(() => Math.round(performance.now() - window.__navBench.started));
    }
    await page.waitForFunction(() => new Promise(resolve => {
      const height = document.documentElement.scrollHeight;
      setTimeout(() => resolve(height === document.documentElement.scrollHeight), 250);
    }), null, { timeout: 10000 }).catch(() => {});
    const stableMs = await page.evaluate(() => performance.now() - window.__navBench.started);
    results.push({
      loop, first: loop === 0, from, to, throttle: `${cpuThrottle}x`, visibleMs: Math.round(visible.ms), stableMs: Math.round(stableMs), dataReadyMs, cpuProfileTop,
      geometryBefore, geometryAfter: visible.geometryAfter,
      fullDocumentReload: visible.documentId !== loopDocumentId || visible.navigationEntries !== 1,
      headingTop: visible.headingTop, cls: Number(visible.shifts.filter(x => !x.recentInput).reduce((sum, x) => sum + x.value, 0).toFixed(4)),
      layoutShiftEvents: visible.shifts, longTasks: visible.longTasks.filter(x => x.duration > 50),
      headerReplacements: visible.headerReplacements, authReplacements: visible.authReplacements,
      requests: requests.filter(r => r.startedAt >= clickStarted).map(r => ({ url: r.url, method: r.method, status: r.status, durationMs: r.durationMs, resourceType: r.resourceType })),
      initialLoadMs: loop === 0 && i === 1 ? Date.now() - initialStarted : undefined,
    });
  }
}
const report = { target, baseURL, cpuThrottle, loops, routes, generatedAt: new Date().toISOString(), results, documentNavigations, consoleIssues, requestSummary: requests };
const outDir = path.resolve("reports/navigation-jank");
await mkdir(outDir, { recursive: true });
const out = path.join(outDir, `${target}-${cpuThrottle}x-${process.env.PHASE || "baseline"}.json`);
await writeFile(out, JSON.stringify(report, null, 2));
const grouped = Object.groupBy(results, r => `${r.from} → ${r.to}`);
const percentile = (values, p) => [...values].sort((a, b) => a - b)[Math.min(values.length - 1, Math.ceil(values.length * p) - 1)];
const summary = Object.entries(grouped).map(([route, entries]) => ({
  route,
  first: entries.find(e => e.loop === 0)?.visibleMs,
  warmMedian: percentile(entries.filter(e => e.loop > 0).map(e => e.visibleMs), 0.5),
  warmP95: percentile(entries.filter(e => e.loop > 0).map(e => e.visibleMs), 0.95),
  dataReadyMedian: percentile(entries.filter(e => e.loop > 0 && e.dataReadyMs != null).map(e => e.dataReadyMs), 0.5),
  maxCls: Math.max(...entries.map(e => e.cls)),
  reloads: entries.filter(e => e.fullDocumentReload).length,
  longTasks: entries.reduce((sum, e) => sum + e.longTasks.length, 0),
  backendCalls: entries.reduce((sum, e) => sum + e.requests.filter(r => r.url.includes("/api/v1/")).length, 0),
}));
console.log(JSON.stringify({ out, transitions: results.length, fullReloads: results.filter(r => r.fullDocumentReload).length, hydrationIssues: consoleIssues.filter(x => /hydrat|server rendered html|did not match|didn't match/i.test(x.text)), consoleIssues: consoleIssues.length, summary }, null, 2));
await context.close();
await browser.close();
