"""
页面4：专业担保明细 - 现代金融看板风格
"""
import pandas as pd
import streamlit as st
from src.visualization.components.controls import (
    render_metric_card,
    render_page_header,
    render_vertical_space,
)
from src.visualization.components.tables import render_data_table
from src.visualization.display_builders import build_page4_guarantee_views


def render(filters: dict, data_loader):
    """渲染专业担保明细页面"""
    render_page_header("专业担保明细", "授信担保公司的规模限额与持仓监控")
    render_vertical_space(8)
    
    with st.spinner("加载数据中..."):
        views = build_page4_guarantee_views(data_loader)

    df = views.get("tables", {}).get("main", pd.DataFrame())
    kpi = views.get("kpis", {}).get("main", {})
    
    total_companies = int(kpi.get("total_companies", 0))
    total_position = float(kpi.get("total_position_wan", 0))
    total_limit = float(kpi.get("total_limit_wan", 0))
    usage_rate = float(kpi.get("usage_rate", 0)) * 100
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        render_metric_card("担保公司", f"{total_companies}", "家", "accent")
    
    with col2:
        render_metric_card("总担保持仓", f"{total_position/10000:,.2f}", "亿元", "violet")
    
    with col3:
        render_metric_card("总限额", f"{total_limit/10000:,.2f}", "亿元", "neutral")
    
    with col4:
        thresholds = data_loader.load_alert_thresholds()
        _warn = thresholds['warning'] * 100
        _over = thresholds['overlimit'] * 100
        usage_tone = "success" if usage_rate < _warn else ("warning" if usage_rate < _over else "danger")
        render_metric_card("使用率", f"{usage_rate:.1f}%", '正常' if usage_rate < _warn else ('警戒' if usage_rate < _over else '超限'), usage_tone)
    
    render_vertical_space(24)
    
    # 搜索框
    search_keyword = st.text_input(
        "搜索", 
        placeholder="输入担保公司名称...",
        key="guarantee_search",
        label_visibility="collapsed"
    )
    
    # 显示列
    display_columns = [
        '日期', '业务分类', '授信担保公司名称', '单一担保公司规模限额',
        '单一担保人总持仓_PR', '单一担保公司规模剩余额度(万)',
        '单一担保人是否超限'
    ]
    
    display_columns = [col for col in display_columns if col in df.columns]
    display_df = df[display_columns]
    
    # 应用搜索筛选
    if search_keyword and '授信担保公司名称' in display_df.columns:
        display_df = display_df[
            display_df['授信担保公司名称'].astype(str).str.contains(search_keyword, na=False, case=False)
        ]
    
    render_vertical_space(8)
    
    # 渲染表格
    render_data_table(
        display_df,
        highlight_column='单一担保人是否超限',
        height=500,
        show_summary=True,
        enable_export=True,
        export_key="export_page4_guarantee",
        lead_columns=['授信担保公司名称', '单一担保人是否超限', '单一担保公司规模限额', '单一担保人总持仓_PR', '单一担保公司规模剩余额度(万)'],
        pinned_columns=('授信担保公司名称',),
        highlight_rows=True,
    )
