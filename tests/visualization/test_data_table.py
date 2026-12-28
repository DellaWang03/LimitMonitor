"""数据表：比例显示、关键列前移、导出列顺序。"""
from __future__ import annotations

from io import BytesIO

import pandas as pd
import pytest

from src.visualization.components import tables


@pytest.fixture
def rendered(monkeypatch):
    captured = {}
    monkeypatch.setattr(
        tables.st, "dataframe", lambda data, **kwargs: captured.update(data=data, **kwargs)
    )
    monkeypatch.setattr(
        tables.st, "download_button", lambda **kwargs: captured.update(export=kwargs["data"])
    )

    def render(df, **kwargs):
        tables.render_data_table(df, **kwargs)
        return captured

    return render


def _frame() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "日期": ["2026-12-24", "2026-12-24"],
            "资产代码": ["A", "B"],
            "集中度": [0.05, 1.05],
            "是否超限": ["否", "是"],
        }
    )


def test_ratio_above_one_is_shown_as_percentage(rendered) -> None:
    assert rendered(_frame())["data"]["集中度"].tolist() == pytest.approx([5.0, 105.0])


def test_lead_columns_only_affect_display(rendered) -> None:
    result = rendered(_frame(), lead_columns=["资产代码", "是否超限", "不存在的列"])

    assert result["column_order"] == ["资产代码", "是否超限", "日期", "集中度"]
    export = result["export"]
    content = export() if callable(export) else export
    assert list(pd.read_excel(BytesIO(content)).columns) == list(_frame().columns)


def test_only_overlimit_rows_are_highlighted(rendered) -> None:
    html = rendered(_frame(), highlight_rows=True)["data"].to_html()
    assert html.count("background-color: #fef2f2") == 1
    assert "row1_col0" in html and "#T_" in html


def test_large_table_skips_row_highlight(rendered, monkeypatch) -> None:
    monkeypatch.setattr(tables, "MAX_HIGHLIGHT_CELLS", 4)
    assert isinstance(rendered(_frame(), highlight_rows=True)["data"], pd.DataFrame)
