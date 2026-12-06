// Run the broker under Node 20+ (a small VPS, or locally for tests): environment variables as in README.md.
//   node node.mjs [--port 8787] [--media-dir ./media]
// Put it behind HTTPS (nginx, Caddy): the platforms accept only https redirect addresses.
import http from "node:http";
import fs from "node:fs";
import path from "node:path";
import { Readable } from "node:stream";
import { pipeline } from "node:stream/promises";
import { handle } from "./broker.js";

const arg = (name, def) => { const i = process.argv.indexOf(name); return i > 0 ? process.argv[i + 1] : def; };
const port = Number(arg("--port", process.env.PORT || 8787));
const mediaDir = arg("--media-dir", process.env.MEDIA_DIR || "");

class DirBucket {                      // the part of the Cloudflare R2 bucket API the broker uses
  constructor(dir) { this.dir = dir; fs.mkdirSync(dir, { recursive: true }); }
  file(key) { return path.join(this.dir, key.replace(/[^A-Za-z0-9_-]/g, "")); }
  async put(key, body, opts = {}) {
    const f = this.file(key);
    await pipeline(Readable.fromWeb(body), fs.createWriteStream(f + ".part"));
    fs.renameSync(f + ".part", f);
    fs.writeFileSync(f + ".meta.json", JSON.stringify(opts.customMetadata || {}));
  }
  async get(key) {
    const f = this.file(key);
    if (!fs.existsSync(f)) return null;
    return { body: Readable.toWeb(fs.createReadStream(f)), size: fs.statSync(f).size,
      customMetadata: JSON.parse(fs.readFileSync(f + ".meta.json", "utf8")) };
  }
  async delete(key) { const f = this.file(key); for (const x of [f, f + ".meta.json"]) fs.rmSync(x, { force: true }); }
  async list() {
    return { objects: fs.readdirSync(this.dir).filter((n) => n.endsWith(".meta.json")).map((n) => ({
      key: n.slice(0, -10), customMetadata: JSON.parse(fs.readFileSync(path.join(this.dir, n), "utf8")) })) };
  }
}

const env = { ...process.env, ...(mediaDir ? { MEDIA: new DirBucket(mediaDir) } : {}) };
http.createServer(async (req, res) => {
  try {
    const origin = env.BROKER_URL || `http://${req.headers.host}`;
    const hasBody = !["GET", "HEAD"].includes(req.method);
    const request = new Request(new URL(req.url, origin), { method: req.method, headers: req.headers,
      body: hasBody ? Readable.toWeb(req) : undefined, duplex: "half" });
    const r = await handle(request, env);
    res.writeHead(r.status, Object.fromEntries(r.headers));
    if (r.body) await pipeline(Readable.fromWeb(r.body), res); else res.end();
  } catch (e) {
    if (process.env.DEBUG) console.error(req.method, req.url.split("?")[0], e.code || e.message);
    if (res.headersSent) res.destroy();   // the client went away mid-stream
    else { res.writeHead(500, { "Content-Type": "text/plain" }); res.end("internal error"); }
  }
}).listen(port, () => console.log(`kp-video publish broker: http://127.0.0.1:${port} (media: ${mediaDir || "off"})`));
