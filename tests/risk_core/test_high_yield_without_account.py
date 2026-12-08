import pandas as pd
import pytest

from src.risk_core.high_yield_capital_sources import select_accounting_high_yield_capital_rows
from src.risk_core.position_context import build_credit_risk_context
from src.risk_core.stage1_aggregates import filter_non_high_yield_credit_rows
from src.risk_core.stage1_limits import Stage1LimitEngine
from src.visualization.bond_quota_query import (
    _filter_non_high_yield_credit_rows,
    _has_high_yield_indicator_rows,
)


@pytest.mark.parametrize("account", ["普通账户", "自营高收益账户"])
def test_two_sources_determine_context_and_credit_exclusions(credit_row, account):
    positions = pd.DataFrame([
        credit_row(资产代码=code, 主证券代码=code, 资产名称=code,
                   主证券名称=code, 内部证券账户名称=account)
        for code in ["ORD.IB", "PEN.IB", "TOOL.IB"]
    ])
    penetration = pd.DataFrame([{"债券代码": "PEN.IB", "类型": "高收益"}])
    pool = pd.DataFrame([{"代码": "TOOL"}])
    frames = {
        "债券持仓明细表_信用债": positions,
        "穿透高收益债券": penetration,
        "金融工具池设置": pool,
    }
    context = build_credit_risk_context(frames)
    assert context.set_index("资产代码")["是否属于高收益"].to_dict() == {
        "ORD.IB": "否", "PEN.IB": "是", "TOOL.IB": "是",
    }
    engine = Stage1LimitEngine(frames, regulatory_concentration_limit=0.16)
    for remaining in (
        filter_non_high_yield_credit_rows(positions, penetration, pool),
        engine._filter_non_high_yield_rows(positions),
        _filter_non_high_yield_credit_rows(context),
    ):
        assert remaining["资产代码"].tolist() == ["ORD.IB"]
    assert not _has_high_yield_indicator_rows(context[context["资产代码"] == "ORD.IB"])
    assert _has_high_yield_indicator_rows(context[context["资产代码"] == "TOOL.IB"])


@pytest.mark.parametrize("account", ["普通账户", "高收益账户"])
def test_accounting_capital_requires_tool_pool_even_in_high_yield_account(account):
    positions = pd.DataFrame([
        {"日期": pd.Timestamp("2026-07-10"), "账户": account, "简称": name,
         "代码": code, "持仓面额(元)": 10000.0, "全价成本(元)": 11000.0}
        for code, name in [("ORD.IB", "普通债"), ("TOOL", "工具池债")]
    ])
    result = select_accounting_high_yield_capital_rows(
        positions, pd.DataFrame([{"代码": "TOOL"}]),
    )
    assert result["代码"].tolist() == ["TOOL"]
    assert result["全价成本(元)"].sum() == 11000.0
    assert select_accounting_high_yield_capital_rows(positions, pd.DataFrame()).empty


def test_account_name_does_not_override_missing_penetration_config(credit_row):
    context = build_credit_risk_context({
        "债券持仓明细表_信用债": pd.DataFrame([
            credit_row(内部证券账户名称="高收益账户"),
        ]),
    })
    assert context["是否属于高收益"].tolist() == ["否"]


def test_merged_flag_fallback_is_independent_of_account_name(credit_row):
    merged = pd.DataFrame([
        credit_row(内部证券账户名称="高收益账户", 是否属于高收益="是"),
    ])
    engine = Stage1LimitEngine(
        {"债券持仓明细表_信用债_合并风险限额相关": merged},
        regulatory_concentration_limit=0.16,
    )
    original = pd.DataFrame([credit_row(内部证券账户名称="普通账户")])
    assert engine._filter_non_high_yield_rows(original).empty


@pytest.mark.parametrize("account", ["普通账户", "高收益账户"])
def test_capital_preserves_missing_name_behavior(account):
    positions = pd.DataFrame([{
        "日期": pd.Timestamp("2026-07-10"), "账户": account,
        "简称": None, "代码": "TOOL", "持仓面额(元)": 10000.0,
        "全价成本(元)": 11000.0,
    }])
    assert select_accounting_high_yield_capital_rows(
        positions, pd.DataFrame([{"代码": "TOOL"}]),
    ).empty
