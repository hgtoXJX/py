// 注意：这是 Node 备用实现，未做 gzip / 长缓存优化；优先使用 server.py（start.cmd 会优先选 Python）。
// 圣诞回忆树 · Node 版本地服务器（可选，和 server.py 等价）
// 用法: node server.js [--https]
const http = require('http');
const https = require('https');
const fs = require('fs');
const path = require('path');
const os = require('os');
const { exec } = require('child_process');

const ROOT = __dirname;
const USE_HTTPS = process.argv.includes('--https');
const PORT = Number(process.env.PORT || (USE_HTTPS ? 8443 : 8000));

const MIME = {
  '.html': 'text/html; charset=utf-8',
  '.js': 'text/javascript; charset=utf-8',
  '.mjs': 'text/javascript; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.json': 'application/json; charset=utf-8',
  '.wasm': 'application/wasm',
  '.task': 'application/octet-stream',
  '.png': 'image/png',
  '.jpg': 'image/jpeg',
  '.jpeg': 'image/jpeg',
  '.webp': 'image/webp',
  '.svg': 'image/svg+xml',
  '.ico': 'image/x-icon',
  '.map': 'application/json',
};

function photos() {
  const dir = path.join(ROOT, 'images');
  if (!fs.existsSync(dir)) return [];
  return fs.readdirSync(dir)
    .filter(f => /\.(jpe?g|png|webp|gif|bmp|avif)$/i.test(f))
    .sort((a, b) => a.localeCompare(b, 'zh-CN', { numeric: true }))
    .map(f => './images/' + encodeURIComponent(f));
}

function handler(req, res) {
  const url = decodeURIComponent((req.url || '/').split('?')[0]);
  res.setHeader('Cache-Control', 'no-store');
  res.setHeader('Access-Control-Allow-Origin', '*');

  if (url === '/api/photos') {
    const body = JSON.stringify(photos());
    res.writeHead(200, { 'Content-Type': 'application/json; charset=utf-8' });
    return res.end(body);
  }

  let file = path.join(ROOT, url === '/' ? 'index.html' : url);
  if (!file.startsWith(ROOT)) { res.writeHead(403); return res.end('forbidden'); }
  fs.stat(file, (err, st) => {
    if (err) { res.writeHead(404); return res.end('not found'); }
    if (st.isDirectory()) file = path.join(file, 'index.html');
    fs.readFile(file, (e, buf) => {
      if (e) { res.writeHead(404); return res.end('not found'); }
      res.writeHead(200, { 'Content-Type': MIME[path.extname(file).toLowerCase()] || 'application/octet-stream' });
      res.end(buf);
    });
  });
}

function localIP() {
  const isPrivate = ip => /^(10\.|192\.168\.|172\.(1[6-9]|2\d|3[01])\.)/.test(ip);
  const skip = /vEthernet|VPN|Radmin|Tailscale|ZeroTier|VMware|VirtualBox|Hyper-V/i;
  const all = [];
  for (const [name, list] of Object.entries(os.networkInterfaces())) {
    for (const n of list || []) {
      if (n.family !== 'IPv4' || n.internal) continue;
      all.push({ name, ip: n.address });
    }
  }
  const priv = all.filter(x => isPrivate(x.ip) && !skip.test(x.name));
  if (priv.length) {
    priv.sort((a, b) => (b.ip.startsWith('192.168.') ? 1 : 0) - (a.ip.startsWith('192.168.') ? 1 : 0));
    return priv[0].ip;
  }
  return all.length ? all[0].ip : '127.0.0.1';
}

let server;
if (USE_HTTPS) {
  const cert = path.join(ROOT, 'cert.pem'), key = path.join(ROOT, 'key.pem');
  if (!fs.existsSync(cert) || !fs.existsSync(key)) {
    console.error('缺少 cert.pem / key.pem，先运行 .\\make-cert.ps1');
    process.exit(1);
  }
  server = https.createServer({ cert: fs.readFileSync(cert), key: fs.readFileSync(key) }, handler);
} else {
  server = http.createServer(handler);
}

server.listen(PORT, '0.0.0.0', () => {
  const scheme = USE_HTTPS ? 'https' : 'http';
  console.log('='.repeat(52));
  console.log('  圣诞回忆树 已启动');
  console.log(`  电脑： ${scheme}://localhost:${PORT}/`);
  console.log(`  手机： ${scheme}://${localIP()}:${PORT}/`);
  console.log('  按 Ctrl+C 停止');
  console.log('='.repeat(52));
  if (!USE_HTTPS) {
    const url = `${scheme}://localhost:${PORT}/`;
    setTimeout(() => {
      if (process.platform === 'win32') exec(`start "" "${url}"`);
    }, 800);
  }
});
