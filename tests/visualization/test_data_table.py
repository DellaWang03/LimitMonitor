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


def test_total_label_follows_lead_column_but_not_in_export(rendered) -> None:
    result = rendered(
        _frame().assign(规模=[1.0, 2.0]),
        lead_columns=["资产代码"], add_total_row=True, total_columns=["规模"], highlight_rows=True,
    )
    shown = result["data"].data.iloc[-1]
    assert (shown["资产代码"], shown["日期"], shown["规模"]) == ("合计", "", 3.0)

    export = result["export"]
    exported = pd.read_excel(BytesIO(export() if callable(export) else export)).iloc[-1]
    assert exported["日期"] == "合计"


@pytest.mark.parametrize("dtype", ["object", "string", "str"])
def test_high_risk_status_text_survives_icon_removal(dtype) -> None:
    from src.visualization.pages.page5_high_risk import _plain_status

    table = pd.DataFrame({"状态": pd.Series(["⚠️ 超限", "✅ 正常"], dtype=dtype)})
    assert _plain_status(table)["状态"].tolist() == ["超限", "正常"]
