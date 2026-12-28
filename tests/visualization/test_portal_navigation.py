"""侧边栏导航与网址同步、数据日期不可用时的降级显示。"""
from __future__ import annotations

import pytest
from streamlit.testing.v1 import AppTest

from src.visualization.data_loader import DataLoader


def _script():
    from src.visualization.components.sidebar import render_sidebar

    render_sidebar()


@pytest.fixture
def dates_ready(monkeypatch):
    monkeypatch.setattr(DataLoader, "get_current_archive_date", staticmethod(lambda: None))
    monkeypatch.setattr(DataLoader, "get_current_data_date", staticmethod(lambda: None))
    monkeypatch.setattr(DataLoader, "get_available_date_options", staticmethod(lambda: []))


def _nav(app):
    return app.radio(key="page_nav")


def test_page_in_url_is_restored_and_portal_flag_kept(dates_ready) -> None:
    app = AppTest.from_function(_script)
    app.query_params["page"] = "高收益明细"
    app.query_params["portal"] = "1"
    app.run()

    assert not app.exception
    assert _nav(app).value == "高收益明细"
    assert app.query_params["portal"] == ["1"]
    assert not any("Risk Limit Monitoring System" in item.value for item in app.markdown)


def test_unknown_page_in_url_falls_back_to_first_page(dates_ready) -> None:
    app = AppTest.from_function(_script)
    app.query_params["page"] = "不存在的页面"
    app.run()

    assert _nav(app).value == "单一信用限额"
    assert app.query_params["page"] == ["单一信用限额"]


def test_click_updates_url_in_portal(dates_ready) -> None:
    app = AppTest.from_function(_script)
    app.query_params["portal"] = "1"
    app.run()
    _nav(app).set_value("地域类明细").run()
    assert app.query_params["page"] == ["地域类明细"]


def test_url_is_untouched_when_opened_directly(dates_ready) -> None:
    app = AppTest.from_function(_script).run()
    _nav(app).set_value("地域类明细").run()
    assert "page" not in app.query_params


def test_navigation_survives_database_failure(monkeypatch) -> None:
    def unavailable():
        raise ConnectionError("db down")

    monkeypatch.setattr(DataLoader, "get_current_archive_date", staticmethod(unavailable))
    app = AppTest.from_function(_script).run()

    assert not app.exception
    assert len(_nav(app).options) == 10
    assert any("暂时无法读取数据日期" in item.value for item in app.caption)
