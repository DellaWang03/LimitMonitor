import pandas as pd
import pytest
from types import SimpleNamespace
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from src.common.financial_tool_pool import (
    _prepare_financial_tool_pool,
    load_financial_tool_pool,
)


def test_high_yield_rating_selects_across_varieties():
    source = pd.DataFrame([
        {"品种": "可转债", "金融工具自动评级": "A", "代码": "113001.SH"},
        {"品种": "可交换债", "金融工具自动评级": "高收益", "代码": "123001.SZ"},
        {"品种": "信用债", "金融工具自动评级": " 高收益 ", "代码": "250001.IB"},
        {"品种": "可转债", "金融工具自动评级": None, "代码": "113002.SH"},
    ])
    result = _prepare_financial_tool_pool(source)
    assert result["代码"].tolist() == ["123001", "250001"]
    assert list(result.columns) == ["代码", "简称"]


def test_variety_column_is_not_required():
    result = _prepare_financial_tool_pool(pd.DataFrame([
        {"金融工具自动评级": "高收益", "简称": "测试债"},
    ]))
    assert result["简称"].tolist() == ["测试债"]


def test_missing_rating_does_not_admit_all_rows():
    result = _prepare_financial_tool_pool(pd.DataFrame([
        {"品种": "可转债", "代码": "113001.SH"},
    ]))
    assert result.empty


@pytest.mark.parametrize("xml_fallback", [False, True])
def test_load_filters_rating_on_both_reader_paths(tmp_path, monkeypatch, xml_fallback):
    rows = [
        ["代码", "简称", "品种", "金融工具自动评级"],
        ["113001.SH", "普通转债", "可转债", "A"],
        ["123001.SZ", "高收益交债", "可交换债", "高收益"],
        ["250001.IB", "高收益信用债", "信用债", "高收益"],
        ["113002.SH", "未评级转债", "可转债", ""],
    ]
    source = pd.DataFrame(rows[1:], columns=rows[0])
    path = tmp_path / "tool_pool.xlsx"
    if xml_fallback:
        # Reproduce the production damaged-style fallback using actual sheet XML.
        ns = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
        strings = ET.Element("sst", xmlns=ns)
        worksheet = ET.Element("worksheet", xmlns=ns)
        sheet_data = ET.SubElement(worksheet, "sheetData")
        for row_number, values in enumerate(rows, start=1):
            row = ET.SubElement(sheet_data, "row", r=str(row_number))
            for column, value in zip("ABCD", values):
                index = len(strings)
                ET.SubElement(ET.SubElement(strings, "si"), "t").text = value
                cell = ET.SubElement(row, "c", r=f"{column}{row_number}", t="s")
                ET.SubElement(cell, "v").text = str(index)
        with ZipFile(path, "w") as archive:
            archive.writestr("xl/sharedStrings.xml", ET.tostring(strings))
            archive.writestr("xl/worksheets/sheet1.xml", ET.tostring(worksheet))

        def damaged_excel(*args, **kwargs):
            raise ValueError("damaged styles")

        monkeypatch.setattr(pd, "ExcelFile", damaged_excel)
    else:
        monkeypatch.setattr(pd, "ExcelFile", lambda _: SimpleNamespace(sheet_names=["底表"]))

        def read_excel(actual_path, sheet_name):
            assert actual_path == path
            assert sheet_name == "底表"
            return source.copy()

        monkeypatch.setattr(pd, "read_excel", read_excel)

    result = load_financial_tool_pool(path)
    assert result.to_dict("records") == [
        {"代码": "123001", "简称": "高收益交债"},
        {"代码": "250001", "简称": "高收益信用债"},
    ]
