"""
页面7：高收益明细 - 现代金融看板风格
"""
import streamlit as st
from src.visualization.components.controls import (
    render_metric_card,
    render_page_header,
    render_vertical_space,
)
from src.visualization.components.tables import render_data_table
from src.visualization.display_builders import build_page7_high_yield_views


def _filter_by_keyword(df, keyword: str, columns: list[str]):
    if df is None or not keyword:
        return df
    mask = False
    for col in columns:
        if col in df.columns:
            mask = mask | df[col].astype(str).str.contains(keyword, na=False, case=False)
    if isinstance(mask, bool):
        return df
    return df[mask]


def render(filters: dict, data_loader):
    """渲染高收益明细页面"""
    render_page_header("高收益明细", "年度高收益债券投资本金规模监控")
    render_vertical_space(8)
    
    with st.spinner("加载数据中..."):
        views = build_page7_high_yield_views(data_loader, filters)
    
    # KPI卡片区域
    kpi = views["kpis"].get("main", {})
    total_capital = float(kpi.get("total_capital_wan", 0))
    limit = float(kpi.get("annual_limit_wan", 0))
    remaining = float(kpi.get("remaining_wan", 0))
    usage_rate = float(kpi.get("usage_rate", 0)) * 100
    annual_overlimit = str(kpi.get("annual_overlimit", "否"))
    if limit <= 0:
        st.info("未配置年度高收益限额或限额为 0，顶部概览卡片暂不展示。明细与汇总仍可按实际数据展示。")

    if limit > 0:
        thresholds = data_loader.load_alert_thresholds()
        _warn = thresholds['warning'] * 100
        _over = thresholds['overlimit'] * 100
        is_overlimit = annual_overlimit == "是"
        
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            render_metric_card("全价成本", f"{total_capital/10000:,.2f}", "亿元", "accent")
        
        with col2:
            render_metric_card("限额", f"{limit/10000:,.0f}", "亿元", "neutral")
        
        with col3:
            render_metric_card("剩余额度", f"{remaining/10000:,.2f}", "亿元", "danger" if is_overlimit else "success")
        
        with col4:
            usage_tone = "success" if usage_rate < _warn else ("warning" if usage_rate < _over else "danger")
            render_metric_card("使用率", f"{usage_rate:.1f}%", '正常' if usage_rate < _warn else ('警戒' if usage_rate < _over else '超限'), usage_tone)
    
    render_vertical_space(24)
    
    # 标签页
    tab1, tab2 = st.tabs(["持仓明细", "持仓汇总分析"])
    
    with tab1:
        tab1_df = views["tables"].get("tab1_capital_detail")
        if tab1_df is not None and len(tab1_df) > 0:
            search_keyword = st.text_input(
                "搜索",
                placeholder="输入账户或资产名称...",
                key="high_yield_search",
                label_visibility="collapsed"
            )
            tab1_df = _filter_by_keyword(tab1_df, search_keyword, ["账户", "资产名称"])
            if len(tab1_df) > 0:
                render_data_table(
                    tab1_df,
                    highlight_column="是否超限",
                    height=450,
                    show_summary=True,
                    enable_export=True,
                    export_key="export_page7_high_yield_capital",
                )
            else:
                st.info("当前搜索条件下暂无持仓明细。")
        else:
            st.info("暂无持仓明细。请确认 Stage2 高收益投资本金数据已生成。")

    with tab2:
        summary_search = st.text_input(
            "搜索",
            placeholder="输入代码、资产名称或债务主体...",
            key="high_yield_summary_search",
            label_visibility="collapsed"
        )
        asset_summary = views["tables"].get("tab2_asset_summary")
        issuer_summary = views["tables"].get("tab2_issuer_summary")
        filtered_asset_summary = _filter_by_keyword(
            asset_summary,
            summary_search,
            ["代码", "资产名称", "债务主体"],
        )
        filtered_issuer_summary = issuer_summary
        if summary_search and issuer_summary is not None and len(issuer_summary) > 0:
            matched_subjects = []
            if (
                filtered_asset_summary is not None
                and len(filtered_asset_summary) > 0
                and "债务主体" in filtered_asset_summary.columns
            ):
                matched_subjects = filtered_asset_summary["债务主体"].dropna().astype(str).unique().tolist()
            if matched_subjects and "债务主体" in issuer_summary.columns:
                filtered_issuer_summary = issuer_summary[
                    issuer_summary["债务主体"].astype(str).isin(matched_subjects)
                ]
            else:
                filtered_issuer_summary = _filter_by_keyword(
                    issuer_summary,
                    summary_search,
                    ["债务主体"],
                )

        col_left, col_right = st.columns([1, 1])
        
        with col_left:
            st.markdown("#### 按资产名称汇总")
            if asset_summary is not None and len(asset_summary) > 0:
                if filtered_asset_summary is not None and len(filtered_asset_summary) > 0:
                    render_data_table(
                        filtered_asset_summary,
                        highlight_column="是否超限",
                        height=350,
                        show_summary=True,
                        enable_export=True,
                        export_key="export_page7_high_yield_asset",
                        lead_columns=['代码', '资产名称', '是否超限', '限额(万)', 'PR后规模(万)', '剩余投资额度(万)'],
                        pinned_columns=('代码',),
                        highlight_rows=True,
                    )
                else:
                    st.info("当前搜索条件下暂无按资产汇总数据。")
            else:
                st.info("暂无按资产汇总数据。")

        with col_right:
            st.markdown("#### 按债务主体汇总")
            if issuer_summary is not None and len(issuer_summary) > 0:
                if filtered_issuer_summary is not None and len(filtered_issuer_summary) > 0:
                    render_data_table(
                        filtered_issuer_summary,
                        highlight_column="是否超限",
                        height=350,
                        show_summary=True,
                        enable_export=True,
                        export_key="export_page7_high_yield_issuer",
                        lead_columns=['债务主体', '是否超限', '限额(万)', 'PR后规模(万)', '剩余投资额度(万)'],
                        pinned_columns=('债务主体',),
                        highlight_rows=True,
                    )
                else:
                    st.info("当前搜索条件下暂无按债务主体汇总数据。")
            else:
                st.info("暂无按债务主体汇总数据。")
