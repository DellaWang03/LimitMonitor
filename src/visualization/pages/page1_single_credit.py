"""
页面1：单一信用限额 - 现代金融看板风格
"""
import streamlit as st
import pandas as pd
from src.visualization.components.controls import (
    apply_dimension_filter,
    inject_compact_controls_css,
    render_kpi_cards,
    render_page_header,
    render_vertical_space,
)
from src.visualization.components.tables import render_data_table
from src.visualization.display_builders import build_page1_single_credit_views

if hasattr(st, "fragment"):
    _fragment = st.fragment
else:
    def _fragment(func):
        return func


_PAGE1_SHARED_KEY = "page1_current_dimension_overlimit_shared"


def _lead_columns(dimension_column: str, limit: str, used: str, remaining: str, subject: str = "") -> list[str]:
    """先看是哪只券、是否超限、离限额多远，再看账户和主体等明细。"""
    return [col for col in (
        '代码', '资产名称', subject, dimension_column, limit, used, remaining, 'PR后规模(万)',
    ) if col]


def _apply_six_dimension_display(df: pd.DataFrame) -> pd.DataFrame:
    """单一信用限额页：直接使用1_2表中的5维综合是否超限字段，与Excel版本保持一致。"""
    return df

@_fragment
def _render_tab1_single_bond_fragment(base_df: pd.DataFrame, unresolved_groups: int):
    filtered_df = apply_dimension_filter(
        base_df,
        '单一债券是否超限',
        'page1_tab1_current_dimension_overlimit',
        _PAGE1_SHARED_KEY,
    )

    if unresolved_groups:
        st.warning(f"有 {unresolved_groups} 组记录因关键字段不一致，已保留原明细未合并。")
    
    render_kpi_cards(filtered_df, '单一债券是否超限', 'PR后规模(万)')
    
    render_vertical_space(16)
    
    display_columns = [
        '日期', '代码', '资产名称', '内部证券账户名称',
        '债务主体', '库存数量(万)_PR', '单一债券规模限额适用类别',
        '单一债券规模限额指标值',
        '单一债券总持仓_PR', '单一债券规模剩余额度(万)',
        '单一债券是否超限', '是否超限'
    ]
    
    display_columns = [col for col in display_columns if col in filtered_df.columns]
    display_df = filtered_df[display_columns].copy()
    if '库存数量(万)_PR' in display_df.columns and 'PR后规模(万)' not in display_df.columns:
        display_df = display_df.rename(columns={'库存数量(万)_PR': 'PR后规模(万)'})
    
    render_data_table(
        display_df,
        title=None,
        highlight_column='单一债券是否超限',
        height=450,
        show_summary=True,
        enable_export=True,
        export_key="export_page1_tab1_single_bond",
        add_total_row=True,
        total_columns=['PR后规模(万)'],
        lead_columns=_lead_columns(
            '单一债券是否超限', '单一债券规模限额指标值',
            '单一债券总持仓_PR', '单一债券规模剩余额度(万)',
        ),
        pinned_columns=('代码', '资产名称'),
        highlight_rows=True,
    )


@_fragment
def _render_dimension_fragment(
    base_df: pd.DataFrame,
    unresolved_groups: int,
    dimension_column: str,
    filter_key: str,
    display_columns: list[str],
    export_key: str,
    lead_columns: list[str],
):
    filtered_df = apply_dimension_filter(
        base_df, dimension_column, filter_key, _PAGE1_SHARED_KEY
    )

    if unresolved_groups:
        st.warning(f"有 {unresolved_groups} 组记录因关键字段不一致，已保留原明细未合并。")

    render_kpi_cards(filtered_df, dimension_column, 'PR后规模(万)')
    render_vertical_space(16)

    visible_columns = [col for col in display_columns if col in filtered_df.columns]
    display_df = filtered_df[visible_columns].copy()
    if '库存数量(万)_PR' in display_df.columns and 'PR后规模(万)' not in display_df.columns:
        display_df = display_df.rename(columns={'库存数量(万)_PR': 'PR后规模(万)'})

    render_data_table(
        display_df,
        highlight_column=dimension_column,
        height=450,
        export_key=export_key,
        add_total_row=True,
        total_columns=['PR后规模(万)'],
        lead_columns=lead_columns,
        pinned_columns=('代码', '资产名称'),
        highlight_rows=True,
    )


def render(filters: dict, data_loader):
    """
    渲染单一信用限额页面
    
    Args:
        filters: 筛选条件字典
        data_loader: 数据加载器实例
    """
    render_page_header("单一信用限额", "单一债券、主体、实控人及担保人的规模限额监控")
    inject_compact_controls_css("_page1_compact_controls_css_injected")

    views = build_page1_single_credit_views(data_loader, filters)
    tables = views.get("tables", {})
    meta = views.get("meta", {})
    unresolved_groups = int(meta.get("unresolved_groups", 0))
    pre_filter_rows = int(meta.get("pre_filter_row_count", 0))

    tab1_base = tables.get("tab1_single_bond", pd.DataFrame())
    if "是否超限" not in tab1_base.columns:
        st.error("单一信用限额页数据加载失败或缺少必要字段，请先重新生成 Stage1 数据后再查看。")
        return

    if tab1_base.empty:
        if pre_filter_rows > 0:
            st.info("当前筛选条件下暂无数据，可尝试放宽顶部筛选条件。")
        else:
            st.warning("暂无单一信用限额数据，请先重新生成 Stage1 数据后再查看。")

    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "债券规模",
        "债券集中度",
        "主体规模",
        "实控人规模",
        "担保人规模",
    ])

    # Tab1: 单一债券规模限额
    with tab1:
        _render_tab1_single_bond_fragment(
            _apply_six_dimension_display(tab1_base.copy()),
            unresolved_groups,
        )
    
    # Tab2: 单一债券集中度（分账户）
    with tab2:
        filtered_df = _apply_six_dimension_display(
            tables.get("tab2_concentration", pd.DataFrame()).copy()
        )
        display_columns = [
            '日期', '代码', '资产名称', '内部证券账户名称',
            '债务主体', 'PR后规模(万)', '单一债券集中度限额适用类别',
            '单一债券集中度限额指标值',
            '单一债券集中度', '单一债券集中度剩余额度(万)',
            '单一债券集中度是否超限', '是否超限'
        ]
        _render_dimension_fragment(
            filtered_df,
            unresolved_groups,
            '单一债券集中度是否超限',
            'page1_tab2_current_dimension_overlimit',
            display_columns,
            "export_page1_tab2_concentration",
            _lead_columns(
                '单一债券集中度是否超限', '单一债券集中度限额指标值',
                '单一债券集中度', '单一债券集中度剩余额度(万)',
            ),
        )
    
    # Tab3: 主体规模限额
    with tab3:
        filtered_df = _apply_six_dimension_display(
            tables.get("tab3_entity", pd.DataFrame()).copy()
        )
        display_columns = [
            '日期', '代码', '资产名称', '内部证券账户名称',
            '债务主体', 'PR后规模(万)', '单一主体限额适用类别',
            '单一主体规模限额指标值',
            '单一主体总持仓_PR', '单一主体规模剩余额度(万)',
            '单一主体是否超限', '是否超限'
        ]
        _render_dimension_fragment(
            filtered_df,
            unresolved_groups,
            '单一主体是否超限',
            'page1_tab3_current_dimension_overlimit',
            display_columns,
            "export_page1_tab3_entity",
            _lead_columns(
                '单一主体是否超限', '单一主体规模限额指标值',
                '单一主体总持仓_PR', '单一主体规模剩余额度(万)', subject='债务主体',
            ),
        )
    
    # Tab4: 实控人规模限额
    with tab4:
        filtered_df = _apply_six_dimension_display(
            tables.get("tab4_controller", pd.DataFrame()).copy()
        )
        display_columns = [
            '日期', '代码', '资产名称', '内部证券账户名称',
            '债务主体', '实际控制人名称_修正', 'PR后规模(万)',
            '单一实控人限额适用类别',
            '单一实控人规模限额指标值', '单一实控人总持仓_PR',
            '单一实控人规模剩余额度(万)', '单一实控人是否超限', '是否超限'
        ]
        _render_dimension_fragment(
            filtered_df,
            unresolved_groups,
            '单一实控人是否超限',
            'page1_tab4_current_dimension_overlimit',
            display_columns,
            "export_page1_tab4_controller",
            _lead_columns(
                '单一实控人是否超限', '单一实控人规模限额指标值',
                '单一实控人总持仓_PR', '单一实控人规模剩余额度(万)', subject='实际控制人名称_修正',
            ),
        )
    
    # Tab5: 担保人规模限额
    with tab5:
        filtered_df = _apply_six_dimension_display(
            tables.get("tab5_guarantor", pd.DataFrame()).copy()
        )
        display_columns = [
            '日期', '代码', '资产名称', '内部证券账户名称',
            '债务主体', '担保人', 'PR后规模(万)',
            '单一担保公司规模限额', '单一担保人总持仓_PR',
            '单一担保公司规模剩余额度(万)', '单一担保人是否超限', '是否超限'
        ]
        _render_dimension_fragment(
            filtered_df,
            unresolved_groups,
            '单一担保人是否超限',
            'page1_tab5_current_dimension_overlimit',
            display_columns,
            "export_page1_tab5_guarantor",
            _lead_columns(
                '单一担保人是否超限', '单一担保公司规模限额',
                '单一担保人总持仓_PR', '单一担保公司规模剩余额度(万)', subject='担保人',
            ),
        )
