"""向门户提供当前数据日期的只读接口（独立进程，仅监听本机）。

返回 {"data_date": "YYYY-MM-DD"}；数据库不可用时返回 503，门户显示“暂未获取”。
"""
import argparse
import json
import logging
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

CACHE_SECONDS = 60
logger = logging.getLogger("portal_status")


class DateReader:
    """缓存一分钟，避免门户轮询频繁访问数据库。"""

    def __init__(self, db_factory, clock=time.monotonic):
        self._db_factory = db_factory
        self._clock = clock
        self._lock = threading.Lock()
        self._db = None
        self._value = None
        self._expires_at = None

    def read(self):
        with self._lock:
            now = self._clock()
            if self._expires_at is None or now >= self._expires_at:
                if self._db is None:
                    self._db = self._db_factory()
                value = self._db.get_current_data_date()
                self._value = str(value) if value else None
                self._expires_at = now + CACHE_SECONDS
            return self._value


def make_handler(reader):
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            try:
                status, payload = 200, {"data_date": reader.read()}
            except Exception:
                logger.exception("数据日期读取失败")
                status, payload = 503, {"data_date": None}
            body = json.dumps(payload).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args):
            pass

    return Handler


def main():
    from src.utils.archive_db import ArchiveDB

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8503)
    args = parser.parse_args()
    server = ThreadingHTTPServer(
        ("127.0.0.1", args.port), make_handler(DateReader(ArchiveDB.from_env))
    )
    print(f"数据日期接口已启动：http://127.0.0.1:{args.port}/", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
