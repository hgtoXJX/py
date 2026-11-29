#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把本地页面通过 Cloudflare 临时隧道暴露到公网 —— 手机用流量、别的 WiFi 都能打开。

用法:
    python share.py              # 默认 8000 端口
    python share.py --port 8080
    python share.py --no-qr      # 不生成二维码

原理：cloudflared 从本机主动连到 Cloudflare，拿到一个 https://xxx.trycloudflare.com
的临时域名并反向转发到 localhost:8000。不需要公网 IP、不需要路由器端口映射。
因为是 HTTPS，手机浏览器允许开摄像头，手势和照片都能用。
"""
import argparse
import os
import re
import subprocess
import sys
import time

try:
    sys.stdout.reconfigure(line_buffering=True)
except Exception:
    pass

ROOT = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.join(ROOT, "tools")
CLOUDFLARED = os.path.join(TOOLS, "cloudflared.exe")
URL_RE = re.compile(r"https://[a-z0-9-]+\.trycloudflare\.com")


def make_qr(url: str):
    """用自带的 segno 生成二维码，方便手机扫。"""
    try:
        sys.path.insert(0, os.path.join(TOOLS, "_vendor"))
        import segno  # type: ignore

        path = os.path.join(ROOT, "公网扫码.png")
        segno.make(url, error="m").save(
            path, scale=10, border=3, dark="#0b1a2a", light="#ffffff"
        )
        return path
    except Exception as exc:  # noqa: BLE001
        print("  （二维码生成失败：%s）" % exc)
        return None


def main() -> int:
    ap = argparse.ArgumentParser(description="通过 Cloudflare 隧道把页面放到公网")
    ap.add_argument("--port", type=int, default=8000, help="本地端口，默认 8000")
    ap.add_argument("--no-qr", action="store_true", help="不生成二维码")
    args = ap.parse_args()

    if not os.path.exists(CLOUDFLARED):
        print("[错误] 缺少 tools/cloudflared.exe")
        return 1

    print("正在启动本地服务器（端口 %d）..." % args.port)
    server = subprocess.Popen(
        [sys.executable, os.path.join(ROOT, "server.py"), "--no-open", "--port", str(args.port)]
    )
    time.sleep(1.2)

    print("正在建立 Cloudflare 隧道 ...")
    cf = subprocess.Popen(
        [CLOUDFLARED, "tunnel", "--url", "http://localhost:%d" % args.port, "--no-autoupdate"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        errors="replace",
        bufsize=1,
    )

    url = None
    try:
        for line in cf.stderr:
            if url is None:
                m = URL_RE.search(line or "")
                if m:
                    url = m.group(0)
                    print()
                    print("=" * 66)
                    print("  公网地址（手机用流量 / 别的 WiFi 都能打开）")
                    print("  " + url)
                    print("=" * 66)
                    print("  · 链接是公开的，拿到链接的人都能访问，别随便外发")
                    print("  · 电脑和这个窗口要保持开着，关掉就断开")
                    print("  · 这个地址每次启动都会变")
                    print()
                    if not args.no_qr:
                        p = make_qr(url)
                        if p:
                            print("  已生成二维码：" + p)
                            print()
                    print("  按 Ctrl+C 结束")
                    print()
    except KeyboardInterrupt:
        pass
    finally:
        print("正在关闭 ...")
        for proc in (cf, server):
            try:
                proc.terminate()
            except Exception:
                pass
        time.sleep(0.5)
        for proc in (cf, server):
            try:
                proc.kill()
            except Exception:
                pass
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
