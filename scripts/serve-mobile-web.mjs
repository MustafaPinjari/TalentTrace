import fs from "node:fs";
import http from "node:http";
import path from "node:path";

const webDir = path.resolve(process.argv[2] || "apps/mobile/build/web");
const port = Number(process.argv[3] || 8090);

const MIME_TYPES = {
  ".html": "text/html; charset=utf-8",
  ".js": "application/javascript; charset=utf-8",
  ".mjs": "application/javascript; charset=utf-8",
  ".css": "text/css; charset=utf-8",
  ".json": "application/json; charset=utf-8",
  ".wasm": "application/wasm",
  ".png": "image/png",
  ".jpg": "image/jpeg",
  ".jpeg": "image/jpeg",
  ".svg": "image/svg+xml",
  ".ico": "image/x-icon",
  ".ttf": "font/ttf",
  ".otf": "font/otf",
  ".woff": "font/woff",
  ".woff2": "font/woff2",
  ".symbols": "text/plain; charset=utf-8",
};

if (!fs.existsSync(path.join(webDir, "index.html"))) {
  console.error(`[ERROR] Built Flutter web directory not found: ${webDir}`);
  process.exit(1);
}

const server = http.createServer((req, res) => {
  const urlPath = decodeURIComponent((req.url || "/").split("?")[0]);
  const safeRel = path.normalize(urlPath).replace(/^(\.\.[/\\])+/, "");
  let filePath = path.join(webDir, safeRel === "/" || safeRel === "\\" ? "index.html" : safeRel);

  if (!filePath.startsWith(webDir)) {
    res.writeHead(403, { "Content-Type": "text/plain; charset=utf-8" });
    res.end("Forbidden");
    return;
  }

  if (fs.existsSync(filePath) && fs.statSync(filePath).isDirectory()) {
    filePath = path.join(filePath, "index.html");
  }

  if (!fs.existsSync(filePath)) {
    // SPA client-side route fallback (for GoRouter paths like /login, /dashboard/*)
    if (!path.extname(urlPath)) {
      filePath = path.join(webDir, "index.html");
    } else {
      res.writeHead(404, { "Content-Type": "text/plain; charset=utf-8" });
      res.end("Not Found");
      return;
    }
  }

  const ext = path.extname(filePath).toLowerCase();
  res.writeHead(200, {
    "Content-Type": MIME_TYPES[ext] || "application/octet-stream",
    "Cache-Control": "no-store",
  });
  fs.createReadStream(filePath).pipe(res);
});

server.on("error", (err) => {
  if (err && err.code === "EADDRINUSE") {
    console.error(`[ERROR] Port ${port} is already in use. Close any previous mobile window on port ${port} and retry.`);
  } else {
    console.error(`[ERROR] Mobile static server error: ${err?.message || err}`);
  }
  process.exit(1);
});

// Listen without explicit IPv4-only bind so Node serves both IPv6 (::1) and IPv4 (127.0.0.1) for localhost.
server.listen(port, () => {
  console.log(`[READY] TalentTrace Flutter Companion serving ${webDir} at http://localhost:${port}/`);
});
