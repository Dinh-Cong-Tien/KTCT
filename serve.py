"""Máy chủ web ôn tập KTCT: chạy ngầm, tự tắt khi đóng hết tab trình duyệt.

Trang web gửi /__ping định kỳ (mỗi 20 giây) và /__bye khi đóng tab.
- Đóng hết tab  -> sau 5 giây không còn tab nào thì máy chủ tự tắt.
- Tải lại trang (F5) -> tab mới ping ngay nên máy chủ không tắt.
- Tab bị trình duyệt "ngủ" (chạy nền) vẫn được giữ tối đa 3 phút giữa hai lần ping.
- Không mở được trình duyệt -> sau 2 phút không có ai truy cập thì tự tắt.
"""
import http.server
import os
import socket
import sys
import threading
import time
import webbrowser
from urllib.parse import urlparse, parse_qs

WEB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "web")
GRACE_EMPTY = 5      # giây chờ sau khi tab cuối cùng đóng
STALE = 180          # giây không ping thì coi tab đã mất
FIRST_WAIT = 120     # giây chờ lần truy cập đầu tiên

tabs = {}            # id tab -> thời điểm ping gần nhất
lock = threading.Lock()


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **k):
        super().__init__(*a, directory=WEB, **k)

    def log_message(self, *a):  # chạy ngầm: không ghi log
        pass

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def _beat(self, bye):
        q = parse_qs(urlparse(self.path).query)
        tid = (q.get("id") or [""])[0][:40]
        with lock:
            if bye:
                tabs.pop(tid, None)
            elif tid:
                tabs[tid] = time.time()
        self.send_response(204)
        self.end_headers()

    def do_GET(self):
        p = urlparse(self.path).path
        if p == "/__ping":
            return self._beat(False)
        if p == "/__bye":
            return self._beat(True)
        return super().do_GET()

    def do_POST(self):  # sendBeacon dùng POST
        p = urlparse(self.path).path
        if p in ("/__ping", "/__bye"):
            length = int(self.headers.get("Content-Length") or 0)
            if length:
                self.rfile.read(length)
            return self._beat(p == "/__bye")
        self.send_error(405)


def free_port():
    for port in range(8000, 8011):
        with socket.socket() as s:
            try:
                s.bind(("127.0.0.1", port))
                return port
            except OSError:
                continue
    return 0


def watchdog(server):
    start = time.time()
    seen = False
    empty_since = None
    while True:
        time.sleep(1)
        now = time.time()
        with lock:
            for tid, t in list(tabs.items()):
                if now - t > STALE:
                    del tabs[tid]
            n = len(tabs)
        if n:
            seen = True
            empty_since = None
            continue
        if not seen:
            if now - start > FIRST_WAIT:
                break
            continue
        empty_since = empty_since or now
        if now - empty_since >= GRACE_EMPTY:
            break
    server.shutdown()


def main():
    port = free_port()
    if not port:
        sys.exit("Không tìm được cổng trống từ 8000 đến 8010.")
    server = http.server.ThreadingHTTPServer(("127.0.0.1", port), Handler)
    threading.Thread(target=watchdog, args=(server,), daemon=True).start()
    url = f"http://localhost:{port}/index.html"
    if not os.environ.get("KTCT_NO_BROWSER"):
        threading.Timer(0.5, webbrowser.open, args=(url,)).start()
    else:
        print(port, flush=True)
    server.serve_forever()
    server.server_close()


if __name__ == "__main__":
    main()
