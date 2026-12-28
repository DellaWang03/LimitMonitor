"""
页面5：高风险类明细 - 现代金融看板风格
"""
import streamlit as st
import plotly.express as px
from src.visualization.components.controls import (
    CHART_NORMAL,
    CHART_OVERLIMIT,
    CHART_SERIES,
    render_metric_card,
    render_page_header,
    render_vertical_space,
)
from src.visualization.components.tables import render_data_table
from src.visualization.display_builders import build_page5_high_risk_views


def _plain_status(table):
    """去掉状态文字前的表情符号；超限由文字和行底色共同表示。"""
    if table is None or table.empty or "状态" not in table.columns:
        return table
    return table.assign(状态=table["状态"].str.split().str[-1])


def _limit_text(limit):
    """限额缺失时明确提示，避免与真正的 0% 限额混淆。"""
    return "限额 未配置" if limit is None else f"限额 {limit:.2%}"


def render(filters: dict, data_loader):
    """渲染高风险类明细页面"""
    render_page_header("高风险类明细", "高风险省份及行业的集中度监控")
    
    with st.spinner("加载数据中..."):
        views = build_page5_high_risk_views(data_loader, filters)
    
    # 使用tabs分隔省份和行业
    tab1, tab2 = st.tabs(["高风险省份集中度", "高风险行业集中度"])
    
    # ==================== Tab1: 高风险省份 ====================
    with tab1:
        kpi = views["kpis"].get("tab1_province", {})
        province_summary = views["tables"].get("tab1_province_summary")
        province_summary = _plain_status(province_summary)
        if province_summary is not None and len(province_summary) > 0:
            
            # 核心KPI（3个关键指标）
            col1, col2, col3 = st.columns(3)
            
            with col1:
                concentration = float(kpi.get('concentration', 0))
                limit_text = _limit_text(kpi.get('limit'))
                render_metric_card("集中度", f"{concentration:.2%}", limit_text, "accent")
            
            with col2:
                total_position = float(kpi.get('total_position_wan', 0))
                render_metric_card("总持仓", f"{total_position:,.2f}", "万元", "violet")
            
            with col3:
                remaining = float(kpi.get('remaining_wan', 0))
                is_overlimit = remaining < 0
                render_metric_card(
                    "状态",
                    "超限" if is_overlimit else "正常",
                    f"剩余额度 {remaining:,.2f} 万元",
                    "danger" if is_overlimit else "success",
                )
            
            render_vertical_space(24)
            
            col_left, col_right = st.columns([1, 1])
            with col_left:
                st.markdown("### 省份明细")
                render_data_table(
                    province_summary,
                    highlight_column='是否超限',
                    height=450,
                    show_summary=True,
                    enable_export=True,
                    export_key="export_page5_province_summary",
                    highlight_rows=True,
                )
            with col_right:
                st.markdown("### 持仓分布")
                fig = px.pie(
                    province_summary.head(10),
                    values='PR后规模(万)',
                    names='省份',
                    title='Top10省份持仓分布',
                    hole=0.4,
                    color_discrete_sequence=CHART_SERIES,
                )
                fig.update_traces(textposition='inside', textinfo='percent+label')
                st.plotly_chart(fig, width='stretch')
        else:
            st.info("暂无省份集中度明细。请确认 Stage2 高风险省份相关数据已生成。")

    # ==================== Tab2: 高风险行业 ====================
    with tab2:
        kpi = views["kpis"].get("tab2_industry", {})
        industry_summary = views["tables"].get("tab2_industry_summary")
        industry_summary = _plain_status(industry_summary)
        if industry_summary is not None and len(industry_summary) > 0:
            
            # 核心KPI（3个关键指标）
            col1, col2, col3 = st.columns(3)
            
            with col1:
                concentration = float(kpi.get('concentration', 0))
                limit_text = _limit_text(kpi.get('limit'))
                render_metric_card("集中度", f"{concentration:.2%}", limit_text, "accent")
            
            with col2:
                total_position = float(kpi.get('total_position_wan', 0))
                render_metric_card("总持仓", f"{total_position:,.2f}", "万元", "violet")
            
            with col3:
                remaining = float(kpi.get('remaining_wan', 0))
                is_overlimit = remaining < 0
                render_metric_card(
                    "状态",
                    "超限" if is_overlimit else "正常",
                    f"剩余额度 {remaining:,.2f} 万元",
                    "danger" if is_overlimit else "success",
                )
            
            render_vertical_space(24)
            
            col_left, col_right = st.columns([1, 1])
            with col_left:
                st.markdown("### 行业明细")
                render_data_table(
                    industry_summary,
                    highlight_column='是否超限',
                    height=450,
                    show_summary=True,
                    enable_export=True,
                    export_key="export_page5_industry_summary",
                    highlight_rows=True,
                )
            with col_right:
                st.markdown("### 持仓分布")
                fig = px.bar(
                    industry_summary.head(10),
                    x='行业',
                    y='PR后规模(万)',
                    color='状态',
                    title='Top10行业持仓分布',
                    labels={'PR后规模(万)': 'PR后规模(万)', '行业': '行业'},
                    color_discrete_map={'正常': CHART_NORMAL, '超限': CHART_OVERLIMIT}
                )
                fig.update_layout(xaxis_tickangle=-45)
                st.plotly_chart(fig, width='stretch')
        else:
            st.info("暂无行业集中度明细。请确认 Stage2 高风险行业相关数据已生成。")
