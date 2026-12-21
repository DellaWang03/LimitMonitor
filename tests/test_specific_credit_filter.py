from __future__ import annotations

import pandas as pd
import pandas.testing as pdt
import pytest

from src.risk_core.stage1_limits import Stage1LimitEngine


BUSINESS_DATE = pd.Timestamp("2026-12-18")


def _position(code, amount, **overrides):
    return {
        "日期": BUSINESS_DATE,
        "资产代码": code,
        "资产名称": f"测试债券{code}",
        "内部证券账户名称": "普通账户",
        "债务主体": f"测试主体{code}",
        "债务主体wind代码": f"ISSUER_{code}",
        "库存数量(万)_PR": amount,
        **overrides,
    }


def _detail(dimension, code, position, limit):
    prefix = f"特定{dimension}"
    return pd.DataFrame([{
        "日期": BUSINESS_DATE,
        "业务分类": "自营业务",
        "资产代码": code,
        "指标名称": f"测试{dimension}限额",
        f"{prefix}限额指标值": limit,
        f"{prefix}总持仓": position,
        f"{prefix}限额剩余额度": limit - position,
        f"{prefix}限额是否超限": "是" if position > limit else "否",
    }])


@pytest.mark.parametrize("issuer_state", ["missing", "empty", "unmatched", "matched"])
@pytest.mark.parametrize("controller_state", ["missing", "empty", "unmatched", "matched"])
def test_specific_credit_retains_either_dimension_without_other_matches(
    issuer_state, controller_state
):
    positions = pd.DataFrame([
        _position("A", 40.0),
        _position("A", 60.0),
        _position("B", 70.0),
        _position("C", 10.0),
        _position("A", 7.0, 内部证券账户名称="做市交易部做市业务"),
        _position("A", 9.0, 日期=BUSINESS_DATE + pd.Timedelta(days=1)),
    ], index=[10, 20, 30, 40, 50, 60])
    cache = {"债券持仓明细表_信用债_合并风险限额相关": positions}
    for dimension, state, code, amount, limit in [
        ("主体", issuer_state, "A", 100.0, 150.0),
        ("实控人", controller_state, "B", 70.0, 60.0),
    ]:
        if state == "missing":
            continue
        detail = _detail(dimension, code if state == "matched" else "OTHER", amount, limit)
        cache[f"限额明细_特定{dimension}"] = detail.iloc[:0] if state == "empty" else detail

    before = {name: frame.copy(deep=True) for name, frame in cache.items()}
    result = Stage1LimitEngine(cache, 0.16).calculate_limit_detail_1_1()

    expected = {}
    if issuer_state == "matched":
        expected["A"] = 100.0
    if controller_state == "matched":
        expected["B"] = 70.0
    assert len(result) == len(expected)
    assert result.set_index("资产代码")["库存数量(万)_PR"].to_dict() == expected
    assert result["日期"].eq(BUSINESS_DATE).all()
    assert result["业务分类"].eq("自营业务").all()
    for dimension, code, limit, remaining, flag in [
        ("主体", "A", 150.0, 50.0, "否"),
        ("实控人", "B", 60.0, -10.0, "是"),
    ]:
        if code not in expected:
            continue
        row = result.set_index("资产代码").loc[code]
        assert row[f"特定{dimension}限额指标值"] == limit
        assert row[f"特定{dimension}限额剩余额度"] == remaining
        assert row[f"特定{dimension}限额是否超限"] == flag
        assert row["是否超限"] == flag
    for name in cache:
        pdt.assert_frame_equal(cache[name], before[name])


@pytest.mark.parametrize("issuer_limit", [80.0, 150.0])
@pytest.mark.parametrize("controller_limit", [90.0, 200.0])
def test_specific_credit_checks_both_applicable_limits_independently(
    issuer_limit, controller_limit
):
    cache = {
        "债券持仓明细表_信用债_合并风险限额相关": pd.DataFrame([_position("A", 100.0)]),
        "限额明细_特定主体": _detail("主体", "A", 100.0, issuer_limit),
        "限额明细_特定实控人": _detail("实控人", "A", 100.0, controller_limit),
    }
    result = Stage1LimitEngine(cache, 0.16).calculate_limit_detail_1_1()

    assert len(result) == 1
    row = result.iloc[0]
    for dimension, limit in [("主体", issuer_limit), ("实控人", controller_limit)]:
        assert row[f"特定{dimension}限额指标值"] == limit
        assert row[f"特定{dimension}限额剩余额度"] == limit - 100.0
        assert row[f"特定{dimension}限额是否超限"] == ("是" if limit < 100.0 else "否")
    assert row["是否超限"] == ("是" if min(issuer_limit, controller_limit) < 100.0 else "否")
