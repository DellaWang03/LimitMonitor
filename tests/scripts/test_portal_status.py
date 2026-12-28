"""门户数据日期接口：缓存、失败与恢复。"""
from __future__ import annotations

import json
import threading
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer

import pytest

from scripts.portal_status import CACHE_SECONDS, DateReader, make_handler


class FakeDB:
    def __init__(self):
        self.calls = 0
        self.error = None

    def get_current_data_date(self):
        self.calls += 1
        if self.error:
            raise self.error
        return "2026-12-24"


def test_date_is_cached_until_expiry() -> None:
    db, now = FakeDB(), [0.0]
    reader = DateReader(lambda: db, clock=lambda: now[0])

    assert reader.read() == reader.read() == "2026-12-24"
    assert db.calls == 1
    now[0] = CACHE_SECONDS
    reader.read()
    assert db.calls == 2


def test_failure_returns_503_without_details_then_recovers() -> None:
    db = FakeDB()
    db.error = ConnectionError("mysql://secret")
    server = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(DateReader(lambda: db)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{server.server_port}/"
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        with pytest.raises(urllib.error.HTTPError) as caught:
            opener.open(url)
        assert caught.value.code == 503
        assert json.loads(caught.value.read()) == {"data_date": None}

        db.error = None
        assert json.loads(opener.open(url).read()) == {"data_date": "2026-12-24"}
    finally:
        server.shutdown()
        server.server_close()
