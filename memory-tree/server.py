#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""圣诞回忆树 · 本地服务器

- 静态文件（index.html / vendor / images）
- /api/photos 返回 images 目录下的图片列表
- vendor 资源 gzip 压缩 + 长缓存（公网隧道下模型加载快很多）
- --https 时用 cert.pem + key.pem 起 HTTPS

用法:
    python server.py                # http://localhost:8000
    python server.py --https        # https://<局域网IP>:8443
"""
from __future__ import annotations

import argparse
import gzip
import json
import os
import re
import socket
import ssl
import sys
import threading
import webbrowser
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

ROOT = os.path.dirname(os.path.abspath(__file__))
IMAGE_EXT = {".jpg", ".jpeg", ".png", ".webp", ".gif", ".bmp", ".avif"}
GZIP_EXT = {".js", ".mjs", ".wasm", ".task", ".json", ".css", ".svg", ".html", ".txt"}
GZIP_MIN = 2048

_gz_lock = threading.Lock()
_gz_cache: dict[tuple[str, float, int], bytes] = {}


def gzip_body(path: str, mtime: float, size: int) -> bytes:
    key = (path, mtime, size)
    with _gz_lock:
        cached = _gz_cache.get(key)
    if cached is not None:
        return cached
    with open(path, "rb") as f:
        raw = f.read()
    packed = gzip.compress(raw, 5)
    with _gz_lock:
        if len(_gz_cache) >= 6:
            _gz_cache.pop(next(iter(_gz_cache)))
        _gz_cache[key] = packed
    return packed


def natural_key(name: str):
    return [int(t) if t.isdigit() else t.lower() for t in re.split(r"(\d+)", name)]


def _is_private_ip(ip: str) -> bool:
    parts = ip.split(".")
    if len(parts) != 4 or not all(p.isdigit() for p in parts):
        return False
    a, b = int(parts[0]), int(parts[1])
    return a == 10 or (a == 192 and b == 168) or (a == 172 and 16 <= b <= 31)


def lan_ip() -> str:
    """优先返回 RFC1918 内网地址（避开 Radmin / 虚拟网卡）。"""
    cands = []
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        cands.append(s.getsockname()[0])
        s.close()
    except Exception:
        pass
    try:
        for info in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
            cands.append(info[4][0])
    except Exception:
        pass
    priv = [ip for ip in cands if _is_private_ip(ip)]
    if priv:
        priv.sort(key=lambda ip: (not ip.startswith("192.168."), not ip.startswith("10.")))
        return priv[0]
    return cands[0] if cands else "127.0.0.1"


class Handler(SimpleHTTPRequestHandler):
    extensions_map = {
        **SimpleHTTPRequestHandler.extensions_map,
        ".js": "text/javascript",
        ".mjs": "text/javascript",
        ".wasm": "application/wasm",
        ".task": "application/octet-stream",
        ".json": "application/json",
        ".webmanifest": "application/manifest+json",
        ".svg": "image/svg+xml",
    }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=ROOT, **kwargs)

    # ---------- 响应头 ----------
    def end_headers(self):
        path = self.path.split("?")[0]
        if path.startswith("/api/"):
            self.send_header("Cache-Control", "no-store")
        elif path.startswith(("/vendor/", "/images/")):
            # 一年缓存：手机第二次打开不再重新下载 17MB 模型
            self.send_header("Cache-Control", "public, max-age=31536000, immutable")
        else:
            self.send_header("Cache-Control", "no-cache")
        self.send_header("Access-Control-Allow-Origin", "*")
        super().end_headers()

    # ---------- API ----------
    def _is_api(self) -> bool:
        return self.path.split("?")[0].rstrip("/") == "/api/photos"

    def api_photos(self, head: bool = False):
        folder = os.path.join(ROOT, "images")
        items = []
        if os.path.isdir(folder):
            for name in sorted(os.listdir(folder), key=natural_key):
                if os.path.splitext(name)[1].lower() in IMAGE_EXT:
                    items.append("./images/" + name)
        body = json.dumps(items, ensure_ascii=False).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        if not head:
            self.wfile.write(body)

    # ---------- 静态文件 ----------
    def do_GET(self):
        self._serve(False)

    def do_HEAD(self):
        self._serve(True)

    def _serve(self, head: bool):
        if self._is_api():
            return self.api_photos(head)

        path = self.translate_path(self.path)
        if os.path.isdir(path):
            path = os.path.join(path, "index.html")
        if not os.path.isfile(path):
            self.send_error(404, "File not found")
            return

        try:
            st = os.stat(path)
        except OSError:
            self.send_error(404, "File not found")
            return

        ext = os.path.splitext(path)[1].lower()
        ctype = self.guess_type(path)
        accepts_gzip = "gzip" in (self.headers.get("Accept-Encoding") or "").lower()

        if accepts_gzip and ext in GZIP_EXT and st.st_size >= GZIP_MIN:
            try:
                body = gzip_body(path, st.st_mtime, st.st_size)
            except OSError:
                self.send_error(404, "File not found")
                return
            self.send_response(200)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Encoding", "gzip")
            self.send_header("Vary", "Accept-Encoding")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            if not head:
                self.wfile.write(body)
            return

        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(st.st_size))
        self.end_headers()
        if head:
            return
        with open(path, "rb") as f:
            while True:
                chunk = f.read(64 * 1024)
                if not chunk:
                    break
                self.wfile.write(chunk)

    # 静态资源太多，只在出错时打日志
    def log_message(self, fmt, *args):
        try:
            if self.command in ("GET", "HEAD") and self.path.startswith(("/vendor/", "/images/")):
                return
        except Exception:
            pass
        super().log_message(fmt, *args)


def main() -> int:
    ap = argparse.ArgumentParser(description="圣诞回忆树 本地服务器")
    ap.add_argument("--port", type=int, default=8000, help="HTTP 端口（默认 8000）")
    ap.add_argument("--https", action="store_true", help="启动 HTTPS（需要 cert.pem / key.pem）")
    ap.add_argument("--https-port", type=int, default=8443, help="HTTPS 端口（默认 8443）")
    ap.add_argument("--no-open", action="store_true", help="不自动打开浏览器")
    args = ap.parse_args()

    ip = lan_ip()
    scheme, port = "http", args.port

    if args.https:
        cert, key = os.path.join(ROOT, "cert.pem"), os.path.join(ROOT, "key.pem")
        if not (os.path.exists(cert) and os.path.exists(key)):
            print("[!] 没找到 cert.pem / key.pem，先运行： .\\make-cert.ps1")
            return 1
        port = args.https_port
        httpd = ThreadingHTTPServer(("0.0.0.0", port), Handler)
        ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        ctx.load_cert_chain(certfile=cert, keyfile=key)
        httpd.socket = ctx.wrap_socket(httpd.socket, server_side=True)
        scheme = "https"
    else:
        httpd = ThreadingHTTPServer(("0.0.0.0", port), Handler)

    local_url = f"{scheme}://localhost:{port}/"
    lan_url = f"{scheme}://{ip}:{port}/"

    print("=" * 52)
    print("  圣诞回忆树 已启动")
    print(f"  电脑： {local_url}")
    print(f"  手机： {lan_url}")
    if scheme == "http":
        print("  提示：手机用摄像头需要 HTTPS，运行  .\\start.cmd --https")
    print("  按 Ctrl+C 停止")
    print("=" * 52)

    if not args.no_open and scheme == "http":
        threading.Timer(0.8, lambda: webbrowser.open(local_url)).start()

    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\n已停止")
    finally:
        httpd.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
