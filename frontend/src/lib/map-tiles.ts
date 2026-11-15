// Server route only. A fixed upstream avoids an arbitrary URL proxy.
// The local network used by this deployment sinkholes *.openstreetmap.org to
// loopback and resets TLS to the OSMF CDN. The German OSM community endpoint
// serves the same no-key, OSM-derived raster tiles and is reachable here.
const UPSTREAM = "https://tile.openstreetmap.de";
const APP_AGENT = "P148-HuyHieuMaps/1.0 (+https://47-131-66-107.sslip.io/)";
const FALLBACK_TTL = 7 * 86400;
const MAX_ENTRIES = 128;
const MAX_CONCURRENT_UPSTREAM = 2;
type Tile = { body: Uint8Array; expiresAt: number; ttl: number; etag: string | null; modified: string | null };
const cache = new Map<string, Tile>();
const pending = new Map<string, Promise<Tile>>();
const upstreamWaiters: Array<() => void> = [];
let activeUpstream = 0;

type ErrorDiagnostic = {
  name: string;
  message: string;
  code?: string;
  errno?: string | number;
  syscall?: string;
  address?: string;
  port?: string | number;
  cause?: ErrorDiagnostic;
};

class TileFailure extends Error {
  constructor(public status: number, public code: string, public diagnostic?: ErrorDiagnostic) { super(code); }
}

function errorDiagnostic(value: unknown, depth = 0): ErrorDiagnostic {
  if (!(value instanceof Error)) return { name: typeof value, message: String(value) };
  const details = value as Error & {
    code?: string;
    errno?: string | number;
    syscall?: string;
    address?: string;
    port?: string | number;
    cause?: unknown;
  };
  return {
    name: details.name,
    message: details.message,
    ...(details.code !== undefined ? { code: details.code } : {}),
    ...(details.errno !== undefined ? { errno: details.errno } : {}),
    ...(details.syscall !== undefined ? { syscall: details.syscall } : {}),
    ...(details.address !== undefined ? { address: details.address } : {}),
    ...(details.port !== undefined ? { port: details.port } : {}),
    ...(depth < 3 && details.cause !== undefined ? { cause: errorDiagnostic(details.cause, depth + 1) } : {}),
  };
}

function isTimeout(diagnostic: ErrorDiagnostic): boolean {
  return diagnostic.name === "TimeoutError"
    || ["ETIMEDOUT", "UND_ERR_CONNECT_TIMEOUT", "ABORT_ERR"].includes(diagnostic.code ?? "")
    || (diagnostic.cause ? isTimeout(diagnostic.cause) : false);
}

function ttlFrom(response: Response): number {
  const maxAge = response.headers.get("cache-control")?.match(/(?:^|,)\s*max-age=(\d+)/i)?.[1];
  const ttl = maxAge !== undefined ? Number(maxAge) : response.headers.has("expires")
    ? Math.max(0, Math.floor((Date.parse(response.headers.get("expires")!) - Date.now()) / 1000)) : FALLBACK_TTL;
  const age = Number(response.headers.get("age") ?? 0);
  return Number.isFinite(ttl) ? Math.max(0, ttl - (maxAge !== undefined && Number.isFinite(age) ? age : 0)) : FALLBACK_TTL;
}

async function withUpstreamSlot<T>(task: () => Promise<T>): Promise<T> {
  if (activeUpstream >= MAX_CONCURRENT_UPSTREAM) {
    await new Promise<void>(resolve => upstreamWaiters.push(resolve));
  }
  activeUpstream++;
  try { return await task(); }
  finally {
    activeUpstream--;
    upstreamWaiters.shift()?.();
  }
}

async function loadTile(key: string, referer: string): Promise<Tile> {
  const previous = cache.get(key);
  if (previous && previous.expiresAt > Date.now()) return previous;
  const existing = pending.get(key);
  if (existing) return existing;
  const task = withUpstreamSlot(async () => {
    const headers: Record<string, string> = { "User-Agent": APP_AGENT, Referer: referer };
    if (previous?.etag) headers["If-None-Match"] = previous.etag;
    else if (previous?.modified) headers["If-Modified-Since"] = previous.modified;
    let response: Response;
    // The route is force-dynamic; our cache controls expiry. Avoid fetch cache:
    // no-store, which also sends no-cache headers upstream in Node/Undici.
    try { response = await fetch(`${UPSTREAM}/${key}.png`, { headers, signal: AbortSignal.timeout(12000) }); }
    catch (cause) {
      const diagnostic = errorDiagnostic(cause);
      throw new TileFailure(isTimeout(diagnostic) ? 504 : 502, isTimeout(diagnostic) ? "tile_timeout" : "tile_network", diagnostic);
    }
    if (!response.ok && response.status !== 304) {
      throw new TileFailure(response.status, `tile_upstream_${response.status}`, {
        name: "UpstreamHttpError",
        message: `Tile server returned HTTP ${response.status} ${response.statusText}`.trim(),
        code: `HTTP_${response.status}`,
      });
    }
    let body: Uint8Array;
    if (response.status === 304 && previous) body = previous.body;
    else {
      if (!response.headers.get("content-type")?.startsWith("image/png")) throw new TileFailure(502, "tile_invalid_image");
      body = new Uint8Array(await response.arrayBuffer());
      if (body.length > 1024 * 1024 || ![137, 80, 78, 71, 13, 10, 26, 10].every((value, i) => body[i] === value)) throw new TileFailure(502, "tile_invalid_image");
    }
    const ttl = response.status === 304 && !response.headers.has("cache-control") && !response.headers.has("expires") ? previous!.ttl : ttlFrom(response);
    const tile = { body, ttl, expiresAt: Date.now() + ttl * 1000, etag: response.headers.get("etag") ?? previous?.etag ?? null, modified: response.headers.get("last-modified") ?? previous?.modified ?? null };
    cache.delete(key);
    if (cache.size >= MAX_ENTRIES) cache.delete(cache.keys().next().value!);
    cache.set(key, tile);
    return tile;
  });
  pending.set(key, task);
  try { return await task; } finally { pending.delete(key); }
}

export async function mapTileResponse(request: Request, coords: { z: string; x: string; y: string }): Promise<Response> {
  const parts = [coords.z, coords.x, coords.y];
  const [z, x, y] = parts.map(Number);
  if (parts.some(value => !/^\d{1,6}$/.test(value)) || z > 19 || x >= 2 ** z || y >= 2 ** z) return Response.json({ error: "tile_invalid_coordinates" }, { status: 400 });
  const key = `${z}/${x}/${y}`;
  const referrer = request.headers.get("referer");
  let referer: string;
  try {
    const url = new URL(referrer ?? "");
    if (url.protocol !== "https:" && url.protocol !== "http:") throw new Error();
    url.search = ""; url.hash = ""; url.username = ""; url.password = "";
    referer = url.toString();
  } catch { return Response.json({ error: "tile_missing_referer" }, { status: 400, headers: { "Cache-Control": "no-store" } }); }
  try {
    const tile = await loadTile(key, referer);
    const remaining = Math.max(0, Math.floor((tile.expiresAt - Date.now()) / 1000));
    const headers = new Headers({ "Content-Type": "image/png", "Cache-Control": `public, max-age=${remaining}`, "X-Content-Type-Options": "nosniff" });
    if (tile.etag) headers.set("ETag", tile.etag);
    if (tile.modified) headers.set("Last-Modified", tile.modified);
    return new Response(tile.body as BodyInit, { headers });
  } catch (cause) {
    const failure = cause instanceof TileFailure ? cause : new TileFailure(502, "tile_network", errorDiagnostic(cause));
    console.warn("[store-map] tile request failed", {
      code: failure.code,
      status: failure.status,
      upstream: new URL(UPSTREAM).host,
      tile: key,
      error: failure.diagnostic,
    });
    return Response.json({ error: failure.code }, { status: failure.status, headers: { "Cache-Control": "no-store" } });
  }
}
