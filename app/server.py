# -*- coding: utf-8 -*-
"""
PswebYue Lab - 本地前端服务器（独立项目，不改动 YuE2-Studio 安装目录）

职责：
- 托管 app/index.html、presets/*.json、samples/*
- 代理 /api/* -> yue-server（默认 127.0.0.1:18087），规避浏览器跨域
- /api/logs 以流式转发引擎的 SSE 实时日志（不能走普通 read() 代理）
- /api/presets 返回预设清单，前端据此动态生成按钮

启动：
    python app/server.py [--engine-host 127.0.0.1] [--engine-port 18087] [--port 8765]
"""
import argparse
import glob
import http.client
import json
import mimetypes
import os
import sys
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

BASE = os.path.dirname(os.path.abspath(__file__))   # .../app
ROOT = os.path.dirname(BASE)                       # 项目根
INDEX = os.path.join(BASE, "index.html")
PRESETS = os.path.join(ROOT, "presets")
ENGINE_HOST = "127.0.0.1"
ENGINE_PORT = 18087


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    server_version = "PswebYue/1.0"

    def log_message(self, fmt, *args):
        sys.stderr.write("[web] " + (fmt % args) + "\n")

    def _send(self, code, body=b"", ctype="text/plain; charset=utf-8", extra=None):
        if isinstance(body, str):
            body = body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        if extra:
            for k, v in extra.items():
                self.send_header(k, v)
        self.end_headers()
        if body:
            self.wfile.write(body)

    # ---------- 静态文件 ----------
    def _serve_file(self, path):
        rel = urllib.parse.unquote(path).lstrip("/")
        full = os.path.abspath(os.path.join(ROOT, rel))
        # 防目录穿越
        if full != ROOT and not full.startswith(ROOT + os.sep):
            return self._send(403, "forbidden")
        if os.path.isdir(full):
            full = os.path.join(full, "index.html")
        if not os.path.isfile(full):
            return self._send(404, "not found: " + rel)
        ctype = mimetypes.guess_type(full)[0] or "application/octet-stream"
        if full.endswith(".json"):
            ctype = "application/json; charset=utf-8"
        elif full.endswith(".html"):
            ctype = "text/html; charset=utf-8"
        with open(full, "rb") as f:
            return self._send(200, f.read(), ctype)

    # ---------- 引擎代理 ----------
    def _engine(self, method, path, body=None, timeout=120):
        conn = http.client.HTTPConnection(ENGINE_HOST, ENGINE_PORT, timeout=timeout)
        headers = {"Accept-Encoding": "identity"}
        if body is not None:
            if not isinstance(body, bytes):
                body = json.dumps(body, ensure_ascii=False).encode("utf-8")
            headers["Content-Type"] = "application/json"
        try:
            conn.request(method, path, body=body, headers=headers)
            resp = conn.getresponse()
            data = resp.read()
            # 完整透传 Content-Type：multipart 的 boundary 不能丢
            return resp.status, dict(resp.getheaders()), data
        finally:
            conn.close()

    def _proxy(self, method, parsed, body=None, timeout=120):
        target = parsed.path[len("/api"):]
        if parsed.query:
            target += "?" + parsed.query
        try:
            st, hdrs, data = self._engine(method, target, body=body, timeout=timeout)
            ct = hdrs.get("Content-Type", "application/octet-stream")
            return self._send(st, data, ct)
        except OSError as e:
            # 引擎进程掉了 / 端口没监听，别把裸 WinError 甩给前端，给一条能照做的提示
            if isinstance(e, ConnectionRefusedError) or getattr(e, "winerror", None) == 10061:
                msg = ("引擎未运行或已退出（%s:%d 拒绝连接）。请重新运行 start.bat 启动引擎，"
                       "刚启动的话等约 12 秒自检完成后再提交。" % (ENGINE_HOST, ENGINE_PORT))
            else:
                msg = "引擎通信失败：%s" % e
            return self._send(502, json.dumps({"error": msg}, ensure_ascii=False),
                              "application/json; charset=utf-8")
        except Exception as e:
            return self._send(502, json.dumps({"error": str(e)}, ensure_ascii=False),
                              "application/json; charset=utf-8")

    # ---------- SSE 日志流 ----------
    def _stream_logs(self):
        conn = None
        try:
            conn = http.client.HTTPConnection(ENGINE_HOST, ENGINE_PORT, timeout=None)
            conn.request("GET", "/logs", headers={"Accept": "text/event-stream",
                                                  "Accept-Encoding": "identity"})
            resp = conn.getresponse()
            self.send_response(resp.status)
            self.send_header("Content-Type", "text/event-stream; charset=utf-8")
            self.send_header("Cache-Control", "no-cache")
            self.send_header("Connection", "close")
            self.end_headers()
            while True:
                chunk = resp.read(512)
                if not chunk:
                    break
                self.wfile.write(chunk)
                self.wfile.flush()
        except Exception as e:
            sys.stderr.write("[web] logs stream ended: %r\n" % (e,))
        finally:
            if conn:
                try:
                    conn.close()
                except Exception:
                    pass

    # ---------- 预设清单 ----------
    def _preset_list(self):
        items = []
        for f in sorted(glob.glob(os.path.join(PRESETS, "*.json"))):
            try:
                with open(f, encoding="utf-8") as fh:
                    d = json.load(fh)
                # 分组：预设可用 _group 显式指定（翻唱），否则按是否带 adapter 判人声/器乐
                inst = bool(d.get("adapters"))
                grp = d.get("_group") or ("器乐" if inst else "人声")
                order = {"人声": 0, "器乐": 1, "翻唱": 2}.get(grp, 3)
                items.append({
                    "name": os.path.splitext(os.path.basename(f))[0],
                    "file": "/presets/" + os.path.basename(f),
                    "note": d.get("_note", ""),
                    "label": d.get("_label", os.path.splitext(os.path.basename(f))[0]),
                    "style": d.get("style", ""),
                    "group": grp,
                    "_sort": (order, os.path.basename(f)),
                })
            except Exception as e:
                items.append({"name": os.path.basename(f), "error": str(e),
                              "group": "其他", "_sort": (2, os.path.basename(f))})
        items.sort(key=lambda x: x["_sort"])
        for it in items:
            it.pop("_sort", None)
        return self._send(200, json.dumps(items, ensure_ascii=False),
                          "application/json; charset=utf-8")

    # ---------- 路由 ----------
    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path == "/favicon.ico":
            return self._send(204, b"", "image/x-icon")
        if parsed.path == "/api/logs":
            return self._stream_logs()
        if parsed.path == "/api/presets":
            return self._preset_list()
        if parsed.path.startswith("/api/"):
            return self._proxy("GET", parsed, timeout=30)
        if parsed.path in ("/", "/index.html"):
            if not os.path.exists(INDEX):
                return self._send(500, "index.html not found")
            with open(INDEX, "rb") as f:
                return self._send(200, f.read(), "text/html; charset=utf-8")
        return self._serve_file(parsed.path)

    def do_POST(self):
        parsed = urllib.parse.urlparse(self.path)
        if not parsed.path.startswith("/api/"):
            return self._send(404, "not found")
        length = int(self.headers.get("Content-Length", "0") or 0)
        body = self.rfile.read(length) if length else b""
        return self._proxy("POST", parsed, body=body, timeout=180)

    def do_HEAD(self):
        # 预览面板 / 健康检查会发 HEAD，不应回 501
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path == "/favicon.ico":
            return self._send_head(204, "image/x-icon")
        if parsed.path.startswith("/api/"):
            return self._send_head(200, "application/json; charset=utf-8")
        return self._send_head(200, "text/html; charset=utf-8")

    def _send_head(self, code, ctype):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", "0")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--engine-host", default="127.0.0.1")
    ap.add_argument("--engine-port", type=int, default=18087)
    ap.add_argument("--port", type=int, default=8765)
    args = ap.parse_args()
    global ENGINE_HOST, ENGINE_PORT
    ENGINE_HOST, ENGINE_PORT = args.engine_host, args.engine_port
    srv = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    print("PswebYue Lab: http://127.0.0.1:%d" % args.port)
    print("Project root : %s" % ROOT)
    print("Engine       : http://%s:%d" % (ENGINE_HOST, ENGINE_PORT))
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\nstopped")
        srv.shutdown()


if __name__ == "__main__":
    main()
