"""
页面9：全量债券监管集中度
"""
import streamlit as st
import pandas as pd
from src.visualization.components.controls import (
    render_metric_card,
    render_page_header,
    render_vertical_space,
)
from src.visualization.components.tables import render_data_table
from src.visualization.display_builders import project_page9_full_regulatory_main_table


def _render_kpi_cards(df: pd.DataFrame):
    total_count = len(df)
    calculable_count = len(df[df['是否可计算'] == '是']) if '是否可计算' in df.columns else 0
    overlimit_count = len(df[df['监管集中度是否超限'] == '是']) if '监管集中度是否超限' in df.columns else 0
    total_position = df['单债总持仓_PR'].sum() if '单债总持仓_PR' in df.columns else 0
    overlimit_rate = (overlimit_count / total_count * 100) if total_count > 0 else 0

    col1, col2, col3, col4 = st.columns(4)

    with col1:
        render_metric_card("总监控对象数", f"{total_count:,}", "个", "accent")

    with col2:
        render_metric_card("可计算对象", f"{calculable_count:,}", "个", "neutral")

    with col3:
        overlimit_sub = "无超限" if overlimit_count == 0 else f"超限率 {overlimit_rate:.1f}%"
        render_metric_card("监管超限对象", f"{overlimit_count:,}", f"{overlimit_sub}", "success" if overlimit_count == 0 else "danger")

    with col4:
        render_metric_card("总持仓", f"{total_position/10000:,.1f}", "亿元", "violet")


def _apply_local_filters(df: pd.DataFrame) -> pd.DataFrame:
    col1, col2, col3, col4 = st.columns(4)

    bond_types = ['全部']
    if '债券分类2' in df.columns:
        bond_types += sorted(df['债券分类2'].dropna().astype(str).unique().tolist())

    with col1:
        selected_bond_type = st.selectbox(
            "债券分类",
            bond_types,
            index=0,
            key="page9_bond_type"
        )

    with col2:
        selected_calculable = st.selectbox(
            "是否可计算",
            ["全部", "是", "否"],
            index=0,
            key="page9_calculable"
        )

    with col3:
        selected_overlimit = st.selectbox(
            "监管超限",
            ["全部", "是", "否"],
            index=0,
            key="page9_overlimit"
        )

    with col4:
        search_keyword = st.text_input(
            "关键词搜索",
            placeholder="输入代码、名称或主体",
            key="page9_search"
        )

    filtered_df = df.copy()

    if selected_bond_type != '全部' and '债券分类2' in filtered_df.columns:
        filtered_df = filtered_df[filtered_df['债券分类2'] == selected_bond_type]

    if selected_calculable != '全部' and '是否可计算' in filtered_df.columns:
        filtered_df = filtered_df[filtered_df['是否可计算'] == selected_calculable]

    if selected_overlimit != '全部' and '监管集中度是否超限' in filtered_df.columns:
        filtered_df = filtered_df[filtered_df['监管集中度是否超限'] == selected_overlimit]

    if search_keyword:
        keyword = search_keyword.lower()
        mask = False
        search_columns = ['代码', 'ISIN码', '资产代码', '资产名称', '债务主体']
        for col in search_columns:
            if col in filtered_df.columns:
                mask = mask | filtered_df[col].astype(str).str.lower().str.contains(keyword, na=False)
        if not isinstance(mask, bool):
            filtered_df = filtered_df[mask]

    return filtered_df


def render(filters: dict, data_loader):
    render_page_header("全量债券监管集中度", "基于全量债券口径的单债监管集中度监控，缺少归并主键或债券余额的债券将保留展示并标记不可计算")

    df = data_loader.load_stage1_full_regulatory_concentration()
    filtered_df = _apply_local_filters(df)

    _render_kpi_cards(filtered_df)
    render_vertical_space(24)

    display_df = project_page9_full_regulatory_main_table(filtered_df)

    render_data_table(
        display_df,
        highlight_column='监管集中度是否超限',
        height=560,
        show_summary=True,
        enable_export=True,
        export_key="export_page9_full_regulatory",
        add_total_row=True,
        total_columns=['单债总持仓_PR']
    )
