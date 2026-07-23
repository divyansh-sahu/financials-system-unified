// Tiny reverse proxy: forwards every request to the always-on VM and rewrites the origin
// URL inside JSON/text responses (so France PDF-download links point back here, not at the
// org-blocked domain). Deployed on Render (onrender.com, an allowed domain); the real API +
// background jobs stay on the VM. Stateless. Uses only built-in modules (any Node version).

const http = require("http");
const https = require("https");
const { URL } = require("url");

const ORIGIN = "https://financials-extractor.proximaelite.com"; // the VM (via Caddy)
const ORIGIN_URL = new URL(ORIGIN);
const ORIGIN_HOST = ORIGIN_URL.host; // financials-extractor.proximaelite.com
// The API builds absolute links from its own request scheme, which is http behind Caddy —
// so responses can contain either http:// or https:// origin URLs. Rewrite both.
const ORIGIN_VARIANTS = ["https://" + ORIGIN_HOST, "http://" + ORIGIN_HOST];
const PORT = process.env.PORT || 3000;
const HOP = ["content-length", "content-encoding", "transfer-encoding", "connection"];

const server = http.createServer((req, res) => {
  const chunks = [];
  req.on("data", (c) => chunks.push(c));
  req.on("end", () => {
    const body = Buffer.concat(chunks);

    const headers = Object.assign({}, req.headers);
    headers.host = ORIGIN_URL.host;          // Caddy on the VM routes by Host
    headers["accept-encoding"] = "identity"; // no gzip, so the text rewrite below is safe

    const proxyReq = https.request(
      { hostname: ORIGIN_URL.hostname, port: 443, path: req.url, method: req.method, headers },
      (up) => {
        // this proxy's own public URL (https on Render, which sets x-forwarded-proto)
        const proto = req.headers["x-forwarded-proto"] || (req.connection.encrypted ? "https" : "http");
        const front = proto + "://" + req.headers.host;
        const rewrite = (s) => ORIGIN_VARIANTS.reduce((acc, v) => acc.split(v).join(front), s);
        const ct = up.headers["content-type"] || "";
        const isText = ct.indexOf("application/json") !== -1 || ct.indexOf("text/") === 0;

        const outHeaders = {};
        for (const k in up.headers) {
          if (HOP.indexOf(k.toLowerCase()) === -1) outHeaders[k] = up.headers[k];
        }
        if (outHeaders.location) outHeaders.location = rewrite(outHeaders.location);

        if (isText) {
          const buf = [];
          up.on("data", (d) => buf.push(d));
          up.on("end", () => {
            const text = rewrite(Buffer.concat(buf).toString("utf8"));
            res.writeHead(up.statusCode, outHeaders);
            res.end(text);
          });
        } else {
          res.writeHead(up.statusCode, outHeaders); // binary (PDFs) — stream untouched
          up.pipe(res);
        }
      }
    );

    proxyReq.on("error", (e) => {
      res.writeHead(502, { "content-type": "text/plain" });
      res.end("proxy error: " + e.message);
    });

    if (body.length) proxyReq.write(body);
    proxyReq.end();
  });
});

server.listen(PORT, () => console.log("proxy listening on " + PORT + " -> " + ORIGIN));
