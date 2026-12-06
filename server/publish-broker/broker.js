// Publishing broker of kp-video: a small stateless server that keeps the client secrets of the owner's shared
// apps (Google, TikTok, Meta) so that users only sign in (decision 79). It stores no user tokens: the
// sign-in code and refresh tokens pass through and stay on the user's computer (~/.kp-video/publish.json).
// Optional: short-lived video hosting for Instagram, whose API takes a reel only by a public URL.
//
// One fetch handler (Web standard Request/Response): Cloudflare Workers (`export default`), Node 20 (node.mjs),
// Deno and others. Settings - environment variables, see README.md.
//
//   GET  /                         {"ok", "platforms": [...], "media": bool} - what this broker serves
//   GET  /oauth/<p>/start?port&c&s  redirect to the platform's sign-in (p: google | tiktok | instagram)
//   GET  /oauth/<p>/callback        platform -> broker -> http://127.0.0.1:<port>/callback/?code&state&s
//   POST /token/<p>  {code, state, verifier}   code -> tokens (the verifier must match c from start)
//   POST /refresh/<p> {refresh_token}          new access token (google, tiktok)
//   POST /media {size}  header X-IG-Token      slot for a video: {id, upload, url, delete, expires}
//   PUT  /media/<id>?e&sig  (video bytes)      GET /media/<id>.mp4 (public)   DELETE /media/<id>?e&sig
//   GET  /privacy  /terms                      pages required by the platforms' app reviews

import { PRIVACY, TERMS } from "./pages.js";

const PROVIDERS = {
  google: {
    id: "GOOGLE_CLIENT_ID", secret: "GOOGLE_CLIENT_SECRET",
    auth: "https://accounts.google.com/o/oauth2/v2/auth", token: "https://oauth2.googleapis.com/token",
    scope: "https://www.googleapis.com/auth/youtube.upload https://www.googleapis.com/auth/youtube.readonly",
    extra: { access_type: "offline", prompt: "consent", include_granted_scopes: "true" },
  },
  tiktok: {
    id: "TIKTOK_CLIENT_KEY", secret: "TIKTOK_CLIENT_SECRET", idParam: "client_key",
    auth: "https://www.tiktok.com/v2/auth/authorize/", token: "https://open.tiktokapis.com/v2/oauth/token/",
    scope: "user.info.basic,video.upload,video.publish",
  },
  instagram: {
    id: "INSTAGRAM_APP_ID", secret: "INSTAGRAM_APP_SECRET",
    auth: "https://www.instagram.com/oauth/authorize", token: "https://api.instagram.com/oauth/access_token",
    scope: "instagram_business_basic,instagram_business_content_publish",
    extra: { enable_fb_login: "false" },
  },
};
const STATE_TTL = 15 * 60;            // seconds from start to token exchange
const enc = new TextEncoder();

// ---------- helpers ----------
const json = (data, status = 200) => new Response(JSON.stringify(data), {
  status, headers: { "Content-Type": "application/json; charset=utf-8", "Cache-Control": "no-store" } });
const fail = (status, error, message) => json({ error, message }, status);
const b64u = (bytes) => btoa(String.fromCharCode(...new Uint8Array(bytes))).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
const b64uText = (s) => b64u(enc.encode(s));
const unb64uText = (s) => new TextDecoder().decode(Uint8Array.from(atob(s.replace(/-/g, "+").replace(/_/g, "/")), (c) => c.charCodeAt(0)));
const now = () => Math.floor(Date.now() / 1000);

async function hmac(env, text) {
  const key = await crypto.subtle.importKey("raw", enc.encode(env.STATE_KEY), { name: "HMAC", hash: "SHA-256" }, false, ["sign"]);
  return b64u(await crypto.subtle.sign("HMAC", key, enc.encode(text)));
}
function same(a, b) {               // constant-time compare of two strings
  if (a.length !== b.length) return false;
  let d = 0;
  for (let i = 0; i < a.length; i++) d |= a.charCodeAt(i) ^ b.charCodeAt(i);
  return d === 0;
}
async function sign(env, obj) {
  const body = b64uText(JSON.stringify(obj));
  return `${body}.${await hmac(env, body)}`;
}
async function unsign(env, token) {
  const [body, mac] = String(token || "").split(".");
  if (!body || !mac || !same(mac, await hmac(env, body))) return null;
  try { return JSON.parse(unb64uText(body)); } catch { return null; }
}
const sha256b64u = async (text) => b64u(await crypto.subtle.digest("SHA-256", enc.encode(text)));
const base = (env, url) => env.PROVIDER_BASE ? env.PROVIDER_BASE + new URL(url).pathname : url;  // tests only
const brokerUrl = (env, req) => (env.BROKER_URL || new URL(req.url).origin).replace(/\/$/, "");
const configured = (env) => Object.keys(PROVIDERS).filter((p) => env[PROVIDERS[p].id] && env[PROVIDERS[p].secret]);

async function providerPost(env, url, form) {
  const r = await fetch(base(env, url), { method: "POST", body: new URLSearchParams(form),
    headers: { "Content-Type": "application/x-www-form-urlencoded", "Accept": "application/json" } });
  let d; try { d = await r.json(); } catch { d = {}; }
  return [r.status, d];
}
async function providerGet(env, url, params) {
  const r = await fetch(base(env, url) + "?" + new URLSearchParams(params));
  let d; try { d = await r.json(); } catch { d = {}; }
  return [r.status, d];
}
const strip = (d) => {               // the broker answers with tokens only, never with its own secrets
  const out = {};
  for (const k of ["access_token", "refresh_token", "expires_in", "refresh_expires_in", "scope", "open_id", "user_id", "token_type"])
    if (d[k] !== undefined) out[k] = d[k];
  return out;
};

// ---------- OAuth ----------
async function start(env, req, p, q) {
  const port = Number(q.get("port")), c = q.get("c") || "", s = q.get("s") || "";
  if (!Number.isInteger(port) || port < 1024 || port > 65535) return fail(400, "bad_port", "port 1024-65535");
  if (!/^[A-Za-z0-9_-]{43}$/.test(c)) return fail(400, "bad_challenge", "c = base64url(sha256(verifier))");
  if (!/^[A-Za-z0-9_-]{8,64}$/.test(s)) return fail(400, "bad_state", "s: 8-64 [A-Za-z0-9_-]");
  const P = PROVIDERS[p];
  const state = await sign(env, { p, port, c, s, exp: now() + STATE_TTL });
  const params = { [P.idParam || "client_id"]: env[P.id], redirect_uri: `${brokerUrl(env, req)}/oauth/${p}/callback`,
    response_type: "code", scope: P.scope, state, ...(P.extra || {}) };
  return Response.redirect(`${P.auth}?${new URLSearchParams(params)}`, 302);
}

async function callback(env, p, q) {
  const st = await unsign(env, q.get("state"));
  if (!st || st.p !== p || st.exp < now()) return new Response(page("Вход не выполнен", "Ссылка входа устарела. Вернитесь к агенту и запустите вход снова."), { status: 400, headers: { "Content-Type": "text/html; charset=utf-8" } });
  const back = new URL(`http://127.0.0.1:${st.port}/callback/`);
  const code = (q.get("code") || "").replace(/#_$/, "");
  if (code) back.search = new URLSearchParams({ code, state: q.get("state"), s: st.s });
  else back.search = new URLSearchParams({ error: q.get("error") || "no_code",
    error_description: q.get("error_description") || q.get("error_reason") || "", s: st.s });
  return Response.redirect(back.toString(), 302);
}

async function token(env, p, body) {
  const st = await unsign(env, body.state);
  if (!st || st.p !== p || st.exp < now()) return fail(400, "bad_state", "вход устарел — запустите login снова");
  if (!body.verifier || !same(await sha256b64u(String(body.verifier)), st.c)) return fail(400, "bad_verifier", "verifier не совпадает");
  if (!body.code) return fail(400, "no_code", "нет кода");
  const P = PROVIDERS[p];
  const form = { [P.idParam || "client_id"]: env[P.id], client_secret: env[P.secret], code: String(body.code),
    grant_type: "authorization_code", redirect_uri: `${body._origin}/oauth/${p}/callback` };
  let [code, d] = await providerPost(env, P.token, form);
  if (p === "instagram" && code === 200 && Array.isArray(d.data)) d = d.data[0] || {};   // {data: [{access_token, user_id, permissions}]}
  if (code !== 200 || !d.access_token) return json({ error: "exchange_failed", status: code, provider: providerError(d) }, 502);
  if (p === "instagram") {           // short-lived (1 h) -> long-lived (60 days); needs the app secret
    const [c2, l] = await providerGet(env, "https://graph.instagram.com/access_token",
      { grant_type: "ig_exchange_token", client_secret: env[P.secret], access_token: d.access_token });
    if (c2 !== 200 || !l.access_token) return json({ error: "long_lived_failed", status: c2, provider: providerError(l) }, 502);
    return json({ ...strip(l), user_id: d.user_id, scope: d.permissions });
  }
  return json(strip(d));
}

async function refresh(env, p, body) {
  if (p === "instagram") return fail(400, "not_needed", "токен Instagram продлевается без сервера: graph.instagram.com/refresh_access_token");
  if (!body.refresh_token) return fail(400, "no_refresh_token", "нет refresh_token");
  const P = PROVIDERS[p];
  const [code, d] = await providerPost(env, P.token, { [P.idParam || "client_id"]: env[P.id], client_secret: env[P.secret],
    refresh_token: String(body.refresh_token), grant_type: "refresh_token" });
  if (code !== 200 || !d.access_token) return json({ error: "refresh_failed", status: code, provider: providerError(d) }, code === 400 || code === 401 ? 400 : 502);
  return json(strip(d));
}

function providerError(d) {
  const e = d && (d.error_description || d.error_message || (d.error && (d.error.message || d.error)) || d.message);
  return typeof e === "string" ? e.slice(0, 300) : JSON.stringify(e || d || {}).slice(0, 300);
}

// ---------- media for Instagram ----------
const maxBytes = (env) => Number(env.MEDIA_MAX_MB || 95) * 1024 * 1024;   // Workers free/pro: request body up to 100 MB
const ttl = (env) => Number(env.MEDIA_TTL_MIN || 60) * 60;

async function mediaSlot(env, req, body) {
  if (!env.MEDIA) return fail(404, "no_media", "хранилище не подключено");
  const size = Number(body.size);
  if (!Number.isInteger(size) || size <= 0 || size > maxBytes(env)) return fail(413, "too_big", `до ${maxBytes(env) / 1048576} МБ`);
  const ig = req.headers.get("X-IG-Token") || "";
  const [code, me] = await providerGet(env, "https://graph.instagram.com/me", { fields: "user_id", access_token: ig });
  if (code !== 200 || !(me.user_id || me.id)) return fail(401, "bad_ig_token", "нужен рабочий токен Instagram этого приложения");
  await cleanup(env);
  const id = b64u(crypto.getRandomValues(new Uint8Array(18)));
  const e = now() + ttl(env);
  const sig = await hmac(env, `media:${id}:${e}:${size}`);
  const b = brokerUrl(env, req);
  return json({ id, upload: `${b}/media/${id}?e=${e}&n=${size}&sig=${sig}`, url: `${b}/media/${id}.mp4`,
    delete: `${b}/media/${id}?e=${e}&n=${size}&sig=${sig}`, expires: e });
}

async function mediaSigned(env, id, q) {
  const e = Number(q.get("e")), n = Number(q.get("n"));
  return e > now() && same(q.get("sig") || "", await hmac(env, `media:${id}:${e}:${n}`)) ? { e, n } : null;
}

async function mediaPut(env, req, id, q) {
  const ok = await mediaSigned(env, id, q);
  if (!ok) return fail(403, "bad_signature", "ссылка загрузки неверна или устарела");
  if (Number(req.headers.get("Content-Length")) !== ok.n) return fail(400, "bad_length", `ожидается ${ok.n} байт`);
  await env.MEDIA.put(id, req.body, { httpMetadata: { contentType: "video/mp4" }, customMetadata: { exp: String(ok.e) } });
  return json({ ok: true });
}

async function mediaGet(env, id, method) {
  const obj = await env.MEDIA.get(id);
  if (!obj || Number(obj.customMetadata?.exp || 0) < now()) return new Response("not found", { status: 404 });
  return new Response(method === "HEAD" ? null : obj.body, { headers: { "Content-Type": "video/mp4",
    "Content-Length": String(obj.size), "Cache-Control": "no-store" } });
}

async function mediaDelete(env, id, q) {
  if (!(await mediaSigned(env, id, q))) return fail(403, "bad_signature", "ссылка неверна или устарела");
  await env.MEDIA.delete(id);
  return json({ ok: true });
}

async function cleanup(env) {        // expired videos go when a new slot is asked for (and by the bucket's lifecycle rule)
  const list = await env.MEDIA.list({ include: ["customMetadata"] });
  for (const o of list.objects || []) if (Number(o.customMetadata?.exp || 0) < now()) await env.MEDIA.delete(o.key);
}

// ---------- pages ----------
function page(title, text) {
  return `<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">` +
    `<title>${title}</title><body style="font:17px/1.5 system-ui,sans-serif;max-width:760px;margin:40px auto;padding:0 20px">` +
    `<h1>${title}</h1>${text.startsWith("<") ? text : `<p>${text}</p>`}</body></html>`;
}
const fill = (html, env) => html.replace(/\{\{(\w+)\}\}/g, (_, k) => env[k] || `[${k}]`);

// ---------- router ----------
export async function handle(req, env) {
  if (!env.STATE_KEY || env.STATE_KEY.length < 32) return fail(500, "not_configured", "STATE_KEY: не меньше 32 символов");
  const url = new URL(req.url), path = url.pathname, q = url.searchParams;
  const parts = path.split("/").filter(Boolean);
  try {
    if (req.method === "GET" && path === "/") return json({ ok: true, service: "kp-video publish broker", platforms: configured(env), media: !!env.MEDIA });
    if (req.method === "GET" && path === "/privacy") return new Response(fill(PRIVACY, env), { headers: { "Content-Type": "text/html; charset=utf-8" } });
    if (req.method === "GET" && path === "/terms") return new Response(fill(TERMS, env), { headers: { "Content-Type": "text/html; charset=utf-8" } });
    if (parts[0] === "media") {
      if (req.method === "POST" && parts.length === 1) return mediaSlot(env, req, await req.json().catch(() => ({})));
      if (!env.MEDIA || parts.length !== 2) return fail(404, "not_found", path);
      const id = parts[1].replace(/\.mp4$/, "");
      if (!/^[A-Za-z0-9_-]{24}$/.test(id)) return fail(404, "not_found", path);
      if (req.method === "PUT") return mediaPut(env, req, id, q);
      if (req.method === "GET" || req.method === "HEAD") return mediaGet(env, id, req.method);
      if (req.method === "DELETE") return mediaDelete(env, id, q);
    }
    const p = parts[1];
    if (!PROVIDERS[p]) return fail(404, "not_found", path);
    if (!configured(env).includes(p)) return fail(404, "not_configured", `${p} не настроен на сервере`);
    if (req.method === "GET" && parts[0] === "oauth" && parts[2] === "start") return start(env, req, p, q);
    if (req.method === "GET" && parts[0] === "oauth" && parts[2] === "callback") return callback(env, p, q);
    if (req.method === "POST" && (parts[0] === "token" || parts[0] === "refresh")) {
      const body = await req.json().catch(() => ({}));
      body._origin = brokerUrl(env, req);
      return parts[0] === "token" ? token(env, p, body) : refresh(env, p, body);
    }
    return fail(404, "not_found", path);
  } catch (e) {
    return fail(500, "internal", String(e && e.message || e).slice(0, 200));
  }
}

export default { fetch: (req, env) => handle(req, env) };
