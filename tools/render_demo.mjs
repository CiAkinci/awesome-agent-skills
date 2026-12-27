// Captures tools/demo.html frame by frame. Needs Chrome, ffmpeg and Node 22+.
// Usage: node tools/render_demo.mjs OUT.mp4 [OUT.gif]
import { execFile, spawn } from "node:child_process";
import { mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { pathToFileURL } from "node:url";
import { promisify } from "node:util";

const [mp4, gif] = process.argv.slice(2);
if (!mp4) { console.error("usage: node tools/render_demo.mjs OUT.mp4 [OUT.gif]"); process.exit(2); }
const FPS = 30, BROWSERS = 4, SCALE = 1.5;
const chrome = process.env.CHROME ?? "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome";
const tmp = mkdtempSync(join(tmpdir(), "demo-"));
const url = pathToFileURL(join(import.meta.dirname, "demo.html")).href;
const running = [];

// One browser per worker: Chrome does not draw frames for tabs in the background.
async function openBrowser(n) {
  const proc = spawn(chrome, ["--headless=new", "--hide-scrollbars", "--remote-debugging-port=0", `--user-data-dir=${join(tmp, "profile" + n)}`, "about:blank"], { stdio: ["ignore", "ignore", "pipe"] });
  running.push(proc);
  const endpoint = await new Promise((ok, no) => {
    let log = "";
    proc.stderr.on("data", (d) => { log += d; const m = log.match(/ws:\/\/\S+/); if (m) ok(m[0]); });
    proc.on("exit", () => no(new Error("Chrome did not start:\n" + log)));
  });
  const ws = new WebSocket(endpoint), waiting = new Map();
  let id = 0;
  await new Promise((ok) => ws.addEventListener("open", ok));
  ws.addEventListener("message", ({ data }) => { const m = JSON.parse(data), w = waiting.get(m.id); if (w) { waiting.delete(m.id); m.error ? w.no(new Error(m.error.message)) : w.ok(m.result); } });
  let sessionId;
  const send = (method, params = {}) => new Promise((ok, no) => {
    const timer = setTimeout(() => no(new Error(method + " timed out")), 15000);
    waiting.set(++id, { ok: (r) => { clearTimeout(timer); ok(r); }, no });
    ws.send(JSON.stringify({ id, method, params, sessionId }));
  });
  const { targetInfos } = await send("Target.getTargets");
  ({ sessionId } = await send("Target.attachToTarget", { targetId: targetInfos.find((t) => t.type === "page").targetId, flatten: true }));
  await send("Emulation.setDeviceMetricsOverride", { width: 1280, height: 720, deviceScaleFactor: SCALE, mobile: false });
  await send("Page.navigate", { url });
  const run = (expression) => send("Runtime.evaluate", { expression, awaitPromise: true, returnByValue: true }).then((r) => r.result.value);
  while (!(await run("document.readyState === 'complete' && typeof render === 'function'"))) await new Promise((r) => setTimeout(r, 50));
  await run("Promise.all([...document.images].map((i) => i.decode())).then(() => true)");
  return { run, send };
}

try {
  const pages = await Promise.all(Array.from({ length: BROWSERS }, (_, n) => openBrowser(n)));
  const frames = Math.round((await pages[0].run("DURATION")) * FPS);
  let next = 0;
  await Promise.all(pages.map(async ({ run, send }) => {
    while (next < frames) {
      const n = next++;
      await run(`render(${n / FPS})`);
      const { data } = await send("Page.captureScreenshot", { format: "jpeg", quality: 95 });
      writeFileSync(join(tmp, `f${String(n).padStart(5, "0")}.jpg`), Buffer.from(data, "base64"));
    }
  }));
  const ffmpeg = (args) => promisify(execFile)("ffmpeg", ["-y", "-loglevel", "error", "-framerate", String(FPS), "-i", join(tmp, "f%05d.jpg"), ...args]);
  await Promise.all([
    ffmpeg(["-c:v", "libx264", "-crf", "18",
      // The JPEG frames are full range. Video sites expect limited range and bt709.
      "-vf", "scale=in_range=pc:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709,format=yuv420p",
      "-color_range", "tv", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-movflags", "+faststart", mp4]),
    gif && ffmpeg(["-vf", "fps=12,scale=880:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=96:stats_mode=full[p];[b][p]paletteuse=dither=none:diff_mode=rectangle", gif]),
  ]);
  console.log(`${frames} frames -> ${[mp4, gif].filter(Boolean).join(", ")}`);
} finally {
  await Promise.all(running.map((p) => new Promise((done) => { p.exitCode === null ? p.on("exit", done) : done(); p.kill("SIGKILL"); })));
  rmSync(tmp, { recursive: true, force: true, maxRetries: 5, retryDelay: 200 });
  process.exit();
}
