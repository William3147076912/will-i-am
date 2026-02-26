import re
from dataclasses import dataclass
from typing import Dict, Optional

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(page_title="\u5546\u54c1\u94fe\u63a5\u6570\u636e\u9a7e\u9a76\u8231", page_icon=":bar_chart:", layout="wide")

# Internal canonical column names
DATE = "date"
TOTAL_SALES = "total_sales"
AD_ORDERS = "ad_orders"
ORGANIC_ORDERS = "organic_orders"
AD_CLICKS = "ad_clicks"
AD_CONV = "ad_conversion"
ORGANIC_CLICKS = "organic_clicks"
PAGE_VIEWS = "page_views"
ORDERS = "orders"
PAGE_CONV = "page_conversion"

COLUMN_ALIASES = {
    DATE: ["date", "day", "\u65e5\u671f"],
    TOTAL_SALES: ["total_sales", "sales", "\u603b\u9500\u91cf", "\u9500\u91cf", "\u603b\u9500\u552e"],
    AD_ORDERS: ["ad_orders", "\u5e7f\u544a\u5355", "\u5e7f\u544a\u8ba2\u5355"],
    ORGANIC_ORDERS: ["organic_orders", "\u81ea\u7136\u5355", "\u81ea\u7136\u8ba2\u5355"],
    AD_CLICKS: ["ad_clicks", "\u5e7f\u544a\u70b9\u51fb\u91cf", "\u5e7f\u544a\u70b9\u51fb"],
    AD_CONV: ["ad_conversion", "\u5e7f\u544a\u603b\u8f6c\u5316", "\u5e7f\u544a\u8f6c\u5316"],
    ORGANIC_CLICKS: ["organic_clicks", "\u81ea\u7136\u70b9\u51fb\u91cf", "\u81ea\u7136\u70b9\u51fb"],
    PAGE_VIEWS: ["page_views", "views", "\u9875\u9762\u6d4f\u89c8\u91cf", "\u6d4f\u89c8\u91cf"],
    ORDERS: ["orders", "\u8ba2\u5355\u91cf", "\u8ba2\u5355"],
    PAGE_CONV: ["page_conversion", "conversion", "\u9875\u9762\u8f6c\u5316\u7387", "\u8f6c\u5316\u7387"],
}

LABELS = {
    DATE: "\u65e5\u671f",
    TOTAL_SALES: "\u603b\u9500\u91cf",
    AD_ORDERS: "\u5e7f\u544a\u5355",
    ORGANIC_ORDERS: "\u81ea\u7136\u5355",
    AD_CLICKS: "\u5e7f\u544a\u70b9\u51fb\u91cf",
    AD_CONV: "\u5e7f\u544a\u603b\u8f6c\u5316",
    ORGANIC_CLICKS: "\u81ea\u7136\u70b9\u51fb\u91cf",
    PAGE_VIEWS: "\u9875\u9762\u6d4f\u89c8\u91cf",
    ORDERS: "\u8ba2\u5355\u91cf",
    PAGE_CONV: "\u9875\u9762\u8f6c\u5316\u7387",
}


@dataclass
class SheetMetrics:
    name: str
    rows: int
    start_date: Optional[pd.Timestamp]
    end_date: Optional[pd.Timestamp]
    total_orders: float
    total_sales: float
    avg_page_conv: float


def to_zh_date(value: Optional[pd.Timestamp]) -> str:
    if value is None or pd.isna(value):
        return "-"
    return value.strftime("%m.%d")


def apply_chinese_axis(fig: go.Figure) -> None:
    fig.update_xaxes(tickformat="%m.%d", hoverformat="%m.%d")


def apply_chinese_legend(fig: go.Figure) -> None:
    for trace in fig.data:
        if trace.name in LABELS:
            trace.name = LABELS[trace.name]
        elif "trendline" in str(trace.name).lower() or "ols" in str(trace.name).lower():
            trace.name = "\u8d8b\u52bf\u7ebf"
        if hasattr(trace, "legendgroup") and trace.legendgroup in LABELS:
            trace.legendgroup = LABELS[trace.legendgroup]
    fig.update_layout(legend_title_text="\u56fe\u4f8b")


def inject_style() -> None:
    st.markdown(
        """
        <style>
        :root {
            --bg: radial-gradient(circle at 20% 20%, #eef6ff 0%, #f7fbff 32%, #f5f7ff 60%, #f8fcff 100%);
            --card: rgba(255,255,255,.86);
            --border: rgba(25,45,86,.09);
            --text: #152238;
            --muted: #55627A;
        }
        [data-testid="stAppViewContainer"] { background: var(--bg); }
        .block-container { max-width: 1450px; padding-top: 1.2rem; padding-bottom: 2rem; }
        .hero {
            padding: 20px 24px;
            border-radius: 18px;
            background: linear-gradient(110deg, rgba(0,114,255,.88), rgba(0,198,255,.78));
            color: #fff;
            box-shadow: 0 12px 30px rgba(0,87,189,.20);
            margin-bottom: 14px;
        }
        .hero h1 { margin: 0; font-size: 1.55rem; font-weight: 800; }
        .hero p { margin: 8px 0 0; opacity: .92; font-size: .95rem; }
        .kpi {
            border: 1px solid var(--border);
            background: var(--card);
            border-radius: 16px;
            padding: 14px;
            box-shadow: 0 8px 25px rgba(11,26,53,.08);
            transition: transform .22s ease, box-shadow .22s ease;
            animation: fadeUp .45s ease both;
        }
        .kpi:hover { transform: translateY(-2px); box-shadow: 0 14px 28px rgba(11,26,53,.14); }
        .kpi .label { color: var(--muted); font-size: .85rem; }
        .kpi .value { color: var(--text); font-size: 1.45rem; font-weight: 800; margin-top: 6px; }
        .kpi .delta { color: #2274ee; font-size: .83rem; margin-top: 4px; }
        .section-title { margin: 6px 0 8px; color: #1f355e; font-size: 1rem; font-weight: 700; }
        div[data-testid="stPlotlyChart"], div[data-testid="stDataFrame"] { animation: fadeUp .45s ease both; }
        div[data-testid="stRadio"] label,
        div[data-testid="stRadio"] span,
        div[data-testid="stRadio"] p,
        .stRadio label,
        .stRadio span,
        .stRadio p,
        div[data-baseweb="radio"] label,
        div[data-baseweb="radio"] span,
        div[data-baseweb="radio"] p,
        div[role="radiogroup"] label,
        div[role="radiogroup"] span,
        div[role="radiogroup"] p,
        div[data-testid="stSelectbox"] label,
        div[data-testid="stSelectbox"] span,
        div[data-testid="stSelectbox"] p,
        div[data-testid="stMultiSelect"] label,
        div[data-testid="stMultiSelect"] span,
        div[data-testid="stMultiSelect"] p,
        div[data-testid="stSlider"] label,
        div[data-testid="stSlider"] span,
        div[data-testid="stSlider"] p,
        div[data-testid="stCheckbox"] label,
        div[data-testid="stCheckbox"] span,
        div[data-testid="stCheckbox"] p {
            color: #152238 !important;
        }
        @keyframes fadeUp {
            from { opacity: 0; transform: translateY(8px); }
            to { opacity: 1; transform: translateY(0); }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def norm_col(col: str) -> str:
    return re.sub(r"\s+", "", str(col)).strip().lower()


def map_columns(df: pd.DataFrame) -> pd.DataFrame:
    normalized = {norm_col(c): c for c in df.columns}
    rename_map = {}
    for target, aliases in COLUMN_ALIASES.items():
        for alias in aliases:
            key = norm_col(alias)
            if key in normalized:
                rename_map[normalized[key]] = target
                break
    return df.rename(columns=rename_map)


def extract_number(value, pct: bool = False) -> float:
    if pd.isna(value):
        return np.nan

    s = str(value).strip()
    if not s:
        return np.nan

    matches = re.findall(r"-?\d+(?:\.\d+)?", s.replace(",", ""))
    if not matches:
        return np.nan

    num = float(matches[0])
    if pct:
        return num / 100 if num > 1 else num
    return num


def clean_sheet(df: pd.DataFrame) -> pd.DataFrame:
    df = map_columns(df.copy())

    if DATE in df.columns:
        df[DATE] = pd.to_datetime(df[DATE], errors="coerce")

    numeric_cols = [TOTAL_SALES, AD_ORDERS, ORGANIC_ORDERS, AD_CLICKS, ORGANIC_CLICKS, PAGE_VIEWS, ORDERS]
    for col in numeric_cols:
        if col in df.columns:
            df[col] = df[col].apply(extract_number)

    pct_cols = [AD_CONV, PAGE_CONV]
    for col in pct_cols:
        if col in df.columns:
            df[col] = df[col].apply(lambda x: extract_number(x, pct=True))

    if ORDERS not in df.columns and TOTAL_SALES in df.columns:
        df[ORDERS] = df[TOTAL_SALES]

    if DATE in df.columns:
        df = df.sort_values(DATE)

    return df


@st.cache_data(show_spinner=False)
def load_excel(source) -> Dict[str, pd.DataFrame]:
    xls = pd.ExcelFile(source)
    return {sheet: clean_sheet(xls.parse(sheet)) for sheet in xls.sheet_names}


def metric_card(label: str, value: str, delta: str = "") -> None:
    st.markdown(
        f"""
        <div class="kpi">
            <div class="label">{label}</div>
            <div class="value">{value}</div>
            <div class="delta">{delta}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def sheet_summary(name: str, df: pd.DataFrame) -> SheetMetrics:
    date_min = df[DATE].min() if DATE in df.columns else None
    date_max = df[DATE].max() if DATE in df.columns else None
    total_orders = float(df[ORDERS].sum()) if ORDERS in df.columns else 0.0
    total_sales = float(df[TOTAL_SALES].sum()) if TOTAL_SALES in df.columns else 0.0
    avg_page_conv = float(df[PAGE_CONV].mean()) if PAGE_CONV in df.columns else np.nan
    return SheetMetrics(name, len(df), date_min, date_max, total_orders, total_sales, avg_page_conv)


def render_overview(data: Dict[str, pd.DataFrame]) -> None:
    st.markdown('<div class="section-title">\u591a\u94fe\u63a5\u603b\u89c8</div>', unsafe_allow_html=True)
    summary = [sheet_summary(name, df) for name, df in data.items()]

    total_links = len(summary)
    total_orders_all = sum(x.total_orders for x in summary)
    avg_conv_all = np.nanmean([x.avg_page_conv for x in summary]) if summary else np.nan
    tip = (
        f"\u76ee\u524d\u5171 {total_links} \u4e2a\u94fe\u63a5\uff0c\u7d2f\u8ba1\u8ba2\u5355 {total_orders_all:.0f}\u3002"
        f"\u5e73\u5747\u9875\u9762\u8f6c\u5316\u7387 {avg_conv_all * 100:.2f}%\u3002"
        if pd.notna(avg_conv_all)
        else f"\u76ee\u524d\u5171 {total_links} \u4e2a\u94fe\u63a5\uff0c\u7d2f\u8ba1\u8ba2\u5355 {total_orders_all:.0f}\u3002"
    )
    st.info(tip)

    table = pd.DataFrame(
        {
            "\u94fe\u63a5\u6807\u8bc6": [x.name for x in summary],
            "\u8bb0\u5f55\u6570": [x.rows for x in summary],
            "\u603b\u8ba2\u5355": [int(np.rint(x.total_orders)) for x in summary],
            "\u603b\u9500\u91cf": [int(np.rint(x.total_sales)) for x in summary],
            "\u5e73\u5747\u9875\u9762\u8f6c\u5316\u7387(%)": [round(x.avg_page_conv * 100, 2) if pd.notna(x.avg_page_conv) else np.nan for x in summary],
            "\u8d77\u59cb\u65e5\u671f": [to_zh_date(x.start_date) for x in summary],
            "\u7ed3\u675f\u65e5\u671f": [to_zh_date(x.end_date) for x in summary],
        }
    )
    st.dataframe(table, use_container_width=True, hide_index=True)

    maybe_unmapped = table[
        (table["\u8bb0\u5f55\u6570"] > 0)
        & (table["\u603b\u8ba2\u5355"] == 0)
        & (table["\u603b\u9500\u91cf"] == 0)
    ]["\u94fe\u63a5\u6807\u8bc6"].tolist()
    if maybe_unmapped:
        links = "\u3001".join(str(x) for x in maybe_unmapped)
        st.warning(
            f"\u4ee5\u4e0b\u94fe\u63a5\u672a\u8bc6\u522b\u5230\u201c\u603b\u8ba2\u5355/\u603b\u9500\u91cf\u201d\uff08\u6216\u503c\u4e3a0\uff09\uff1a{links}\u3002"
            "\u53ef\u80fd\u662f\u8868\u5934\u547d\u540d\u4e0d\u4e00\u81f4\uff0c\u53ef\u628a\u5b57\u6bb5\u540d\u8c03\u6574\u4e3a\uff1a\u603b\u9500\u91cf\u3001\u8ba2\u5355\u91cf\u3002"
        )

    ctrl1, ctrl2 = st.columns([1.2, 2.2])
    with ctrl1:
        compare_mode = st.radio(
            "\u5bf9\u6bd4\u6a21\u5f0f",
            options=["\u539f\u503c", "\u5f52\u4e00\u5316(0-100)"],
            horizontal=True,
            help="\u539f\u503c\u770b\u5b9e\u9645\u5927\u5c0f\uff1b\u5f52\u4e00\u5316\u770b\u589e\u957f\u5f3a\u5f31\u3002",
        )
    with ctrl2:
        metric_options = ["\u603b\u8ba2\u5355", "\u603b\u9500\u91cf", "\u5e73\u5747\u9875\u9762\u8f6c\u5316\u7387(%)"]
        selected_metrics = st.multiselect(
            "\u5bf9\u6bd4\u6307\u6807",
            options=metric_options,
            default=["\u603b\u8ba2\u5355", "\u603b\u9500\u91cf"],
        )

    if not selected_metrics:
        st.info("\u8bf7\u81f3\u5c11\u9009\u62e9\u4e00\u4e2a\u5bf9\u6bd4\u6307\u6807\u3002")
        return

    comp_df = table[["\u94fe\u63a5\u6807\u8bc6", *selected_metrics]].copy()
    integer_metric_cols = ["\u603b\u8ba2\u5355", "\u603b\u9500\u91cf"]
    for col in selected_metrics:
        comp_df[col] = pd.to_numeric(comp_df[col], errors="coerce").fillna(0)

    if compare_mode == "\u5f52\u4e00\u5316(0-100)":
        for col in selected_metrics:
            max_v = float(comp_df[col].max())
            comp_df[col] = 0 if max_v == 0 else (comp_df[col] / max_v * 100)
    else:
        for col in integer_metric_cols:
            if col in comp_df.columns:
                comp_df[col] = np.rint(comp_df[col]).astype(int)

    for col in selected_metrics:
        comp_df[f"{col}\u6392\u540d"] = comp_df[col].rank(ascending=False, method="min").astype(int)

    sort_by = selected_metrics[0] if selected_metrics else "\u603b\u8ba2\u5355"
    comp_df = comp_df.sort_values(sort_by, ascending=False).reset_index(drop=True)

    st.markdown('<div class="section-title">\u94fe\u63a5\u6a2a\u5411\u5bf9\u6bd4\u77e9\u9635</div>', unsafe_allow_html=True)
    if compare_mode == "\u5f52\u4e00\u5316(0-100)":
        st.caption("\u5df2\u5f00\u542f\u5f52\u4e00\u5316\uff1a\u5404\u6307\u6807\u4e2d\u6700\u9ad8\u503c=100\uff0c\u5176\u4f59\u94fe\u63a5\u6309\u6bd4\u4f8b\u6298\u7b97\uff0c\u4fbf\u4e8e\u6a2a\u5411\u5bf9\u6bd4\u3002")
    else:
        st.caption("\u5f53\u524d\u4e3a\u539f\u503c\u5bf9\u6bd4\uff0c\u53cd\u6620\u771f\u5b9e\u89c4\u6a21\u5dee\u5f02\u3002")

    metric_cols = selected_metrics
    rank_cols = [f"{col}\u6392\u540d" for col in selected_metrics]
    style_cols = metric_cols + rank_cols

    if compare_mode == "\u5f52\u4e00\u5316(0-100)":
        styler = comp_df.style.format({c: "{:.1f}" for c in metric_cols}).bar(
            subset=metric_cols, color="#7ab8ff"
        ).format({c: "{:.0f}" for c in rank_cols})
    else:
        raw_metric_format = {
            c: ("{:.0f}" if c in integer_metric_cols else "{:.2f}") for c in metric_cols
        }
        styler = comp_df.style.format(raw_metric_format).bar(
            subset=metric_cols, color="#5cc8ff"
        ).format({c: "{:.0f}" for c in rank_cols})

    st.dataframe(styler, use_container_width=True, hide_index=True)


def render_detail(name: str, df: pd.DataFrame) -> None:
    st.markdown(f'<div class="section-title">\u94fe\u63a5\u8be6\u60c5: {name}</div>', unsafe_allow_html=True)
    st.caption("\u5feb\u901f\u770b\u6cd5\uff1a\u5148\u770b\u300c\u603b\u8ba2\u5355/\u8f6c\u5316\u7387\u300d\uff0c\u518d\u770b\u300c\u8d8b\u52bf\u56fe\u300d\uff0c\u6700\u540e\u7528\u300c\u6f0f\u6597\u56fe\u300d\u5b9a\u4f4d\u6d41\u5931\u73af\u8282\u3002")

    c1, c2, c3, c4 = st.columns(4)
    total_orders = float(df[ORDERS].sum()) if ORDERS in df.columns else 0.0
    total_views = float(df[PAGE_VIEWS].sum()) if PAGE_VIEWS in df.columns else 0.0
    avg_page_conv = float(df[PAGE_CONV].mean()) if PAGE_CONV in df.columns else np.nan
    avg_ad_conv = float(df[AD_CONV].mean()) if AD_CONV in df.columns else np.nan

    with c1:
        metric_card("\u603b\u8ba2\u5355", f"{total_orders:.0f}", f"\u8bb0\u5f55\u6570: {len(df)}")
    with c2:
        metric_card("\u603b\u6d4f\u89c8\u91cf", f"{total_views:.0f}", "\u9875\u9762\u6d41\u91cf")
    with c3:
        metric_card("\u5e73\u5747\u9875\u9762\u8f6c\u5316\u7387", f"{avg_page_conv * 100:.2f}%" if pd.notna(avg_page_conv) else "-", "\u8f6c\u5316\u6548\u7387")
    with c4:
        metric_card("\u5e73\u5747\u5e7f\u544a\u8f6c\u5316", f"{avg_ad_conv * 100:.2f}%" if pd.notna(avg_ad_conv) else "-", "\u5e7f\u544a\u8d28\u91cf")

    if DATE in df.columns:
        options = [c for c in [TOTAL_SALES, ORDERS, AD_CLICKS, ORGANIC_CLICKS, PAGE_VIEWS, AD_ORDERS, ORGANIC_ORDERS] if c in df.columns]
        opt_col1, opt_col2, opt_col3 = st.columns([2.2, 1.2, 1.2])
        with opt_col1:
            selected = st.multiselect(
                "\u8d8b\u52bf\u6307\u6807",
                options=options,
                default=[c for c in [TOTAL_SALES, ORDERS, PAGE_VIEWS] if c in options],
                format_func=lambda x: LABELS.get(x, x),
            )
        with opt_col2:
            show_ma = st.checkbox("\u663e\u793a7\u65e5\u5747\u7ebf(\u8f85\u52a9\u7ebf)", value=True)
        with opt_col3:
            show_avg_line = st.checkbox("\u663e\u793a\u5747\u503c\u7ebf", value=True)

        if selected:
            plot_df = df[[DATE, *selected]].copy()
            display_cols = []
            for col in selected:
                cn_name = LABELS.get(col, col)
                plot_df[cn_name] = plot_df[col]
                display_cols.append(cn_name)

            ma_cols = []
            if show_ma:
                for cn_name in display_cols:
                    ma_col = f"{cn_name}(7\u65e5\u5747\u7ebf)"
                    plot_df[ma_col] = plot_df[cn_name].rolling(7, min_periods=1).mean()
                    ma_cols.append(ma_col)

            y_cols = display_cols + ma_cols
            fig = px.line(
                plot_df,
                x=DATE,
                y=y_cols,
                markers=True,
                title="\u65f6\u95f4\u8d8b\u52bf",
                labels={
                    DATE: "\u65e5\u671f",
                    "value": "\u6570\u503c",
                    "variable": "\u6307\u6807",
                },
                color_discrete_sequence=["#0072ff", "#00c6ff", "#2cc28f", "#ff8c42", "#5d5fef", "#22a6b3", "#ff595e"],
            )
            for trace in fig.data:
                if "(7\u65e5\u5747\u7ebf)" in str(trace.name):
                    trace.line.dash = "dash"
                    trace.opacity = 0.8

            if show_avg_line and display_cols:
                ref_col = display_cols[0]
                ref_avg = float(plot_df[ref_col].mean())
                fig.add_hline(
                    y=ref_avg,
                    line_dash="dot",
                    line_color="#ff8c42",
                    annotation_text=f"{ref_col}\u5747\u503c {ref_avg:.1f}",
                    annotation_position="top right",
                )
            apply_chinese_axis(fig)
            apply_chinese_legend(fig)
            fig.update_layout(
                height=400,
                margin=dict(l=10, r=10, t=60, b=20),
                legend_title_text="\u56fe\u4f8b",
                hovermode="x unified",
                transition=dict(duration=420, easing="cubic-in-out"),
            )
            fig.update_yaxes(showgrid=True, gridcolor="rgba(180,190,210,.25)")
            st.plotly_chart(fig, use_container_width=True)

    a, b = st.columns(2)

    with a:
        if all(c in df.columns for c in [AD_ORDERS, ORGANIC_ORDERS]) and DATE in df.columns:
            mix_df = df[[DATE, AD_ORDERS, ORGANIC_ORDERS]].copy()
            mix_df["\u603b\u8ba2\u5355(\u5f53\u65e5)"] = mix_df[AD_ORDERS] + mix_df[ORGANIC_ORDERS]
            fig = px.bar(
                mix_df,
                x=DATE,
                y=[AD_ORDERS, ORGANIC_ORDERS],
                barmode="stack",
                title="\u5e7f\u544a/\u81ea\u7136\u8ba2\u5355\u7ed3\u6784",
                labels={DATE: "\u65e5\u671f", AD_ORDERS: "\u5e7f\u544a\u5355", ORGANIC_ORDERS: "\u81ea\u7136\u5355"},
                color_discrete_sequence=["#0072ff", "#2cc28f"],
            )
            mix_avg = float(mix_df["\u603b\u8ba2\u5355(\u5f53\u65e5)"].mean())
            fig.add_hline(
                y=mix_avg,
                line_dash="dot",
                line_color="#ff8c42",
                annotation_text=f"\u65e5\u5747\u603b\u8ba2\u5355 {mix_avg:.1f}",
                annotation_position="top right",
            )
            apply_chinese_axis(fig)
            apply_chinese_legend(fig)
            fig.update_layout(
                height=360,
                margin=dict(l=10, r=10, t=60, b=20),
                legend_title_text="\u56fe\u4f8b",
                hovermode="x unified",
                transition=dict(duration=420, easing="cubic-in-out"),
            )
            fig.update_yaxes(showgrid=True, gridcolor="rgba(180,190,210,.25)")
            st.plotly_chart(fig, use_container_width=True)

    with b:
        conv_cols = [c for c in [AD_CONV, PAGE_CONV] if c in df.columns]
        if conv_cols and DATE in df.columns:
            conv_df = df[[DATE, *conv_cols]].copy()
            for col in conv_cols:
                conv_df[col] = conv_df[col] * 100
            fig = px.line(
                conv_df,
                x=DATE,
                y=conv_cols,
                markers=True,
                title="\u8f6c\u5316\u7387\u8d8b\u52bf(%)",
                labels={
                    DATE: "\u65e5\u671f",
                    AD_CONV: "\u5e7f\u544a\u603b\u8f6c\u5316",
                    PAGE_CONV: "\u9875\u9762\u8f6c\u5316\u7387",
                    "value": "\u8f6c\u5316\u7387(%)",
                    "variable": "\u6307\u6807",
                },
                color_discrete_sequence=["#5d5fef", "#ff6f61"],
            )
            ref_col = PAGE_CONV if PAGE_CONV in conv_cols else conv_cols[0]
            ref_avg = float(conv_df[ref_col].mean())
            fig.add_hline(
                y=ref_avg,
                line_dash="dot",
                line_color="#ff8c42",
                annotation_text=f"{LABELS.get(ref_col, ref_col)}\u5747\u503c {ref_avg:.2f}%",
                annotation_position="top right",
            )
            apply_chinese_axis(fig)
            apply_chinese_legend(fig)
            fig.update_layout(
                height=360,
                margin=dict(l=10, r=10, t=60, b=20),
                legend_title_text="\u56fe\u4f8b",
                hovermode="x unified",
                transition=dict(duration=420, easing="cubic-in-out"),
            )
            fig.update_yaxes(showgrid=True, gridcolor="rgba(180,190,210,.25)")
            st.plotly_chart(fig, use_container_width=True)

    c, d = st.columns(2)

    with c:
        if all(col in df.columns for col in [AD_CLICKS, ORDERS]):
            fig = px.scatter(
                df,
                x=AD_CLICKS,
                y=ORDERS,
                trendline="ols",
                title="\u5e7f\u544a\u70b9\u51fb\u91cf vs \u8ba2\u5355\u91cf",
                labels={AD_CLICKS: "\u5e7f\u544a\u70b9\u51fb\u91cf", ORDERS: "\u8ba2\u5355\u91cf"},
                color_discrete_sequence=["#0072ff"],
            )
            x_avg = float(df[AD_CLICKS].mean())
            y_avg = float(df[ORDERS].mean())
            fig.add_vline(
                x=x_avg,
                line_dash="dot",
                line_color="#ff8c42",
                annotation_text=f"\u70b9\u51fb\u5747\u503c {x_avg:.1f}",
                annotation_position="top left",
            )
            fig.add_hline(
                y=y_avg,
                line_dash="dot",
                line_color="#22c58a",
                annotation_text=f"\u8ba2\u5355\u5747\u503c {y_avg:.1f}",
                annotation_position="top right",
            )
            apply_chinese_legend(fig)
            fig.update_layout(
                height=360,
                margin=dict(l=10, r=10, t=60, b=20),
                transition=dict(duration=420, easing="cubic-in-out"),
            )
            fig.update_xaxes(showgrid=True, gridcolor="rgba(180,190,210,.25)")
            fig.update_yaxes(showgrid=True, gridcolor="rgba(180,190,210,.25)")
            st.plotly_chart(fig, use_container_width=True)

    with d:
        stages, values = [], []
        if AD_CLICKS in df.columns:
            stages.append("\u5e7f\u544a\u70b9\u51fb")
            values.append(float(df[AD_CLICKS].sum()))
        if PAGE_VIEWS in df.columns:
            stages.append("\u9875\u9762\u6d4f\u89c8")
            values.append(float(df[PAGE_VIEWS].sum()))
        if ORDERS in df.columns:
            stages.append("\u8ba2\u5355")
            values.append(float(df[ORDERS].sum()))
        if len(stages) >= 2:
            fig = go.Figure(go.Funnel(y=stages, x=values, textinfo="value+percent initial"))
            fig.update_layout(
                title="\u8f6c\u5316\u6f0f\u6597",
                height=360,
                margin=dict(l=10, r=10, t=60, b=20),
                transition=dict(duration=420, easing="cubic-in-out"),
            )
            st.plotly_chart(fig, use_container_width=True)

    with st.expander("\u67e5\u770b\u539f\u59cb\u660e\u7ec6\u6570\u636e"):
        renamed = df.rename(columns={k: LABELS[k] for k in df.columns if k in LABELS})
        if DATE in df.columns:
            renamed["\u65e5\u671f"] = pd.to_datetime(renamed["\u65e5\u671f"], errors="coerce").dt.strftime("%m.%d")
        st.dataframe(renamed, use_container_width=True, hide_index=True)


def main() -> None:
    inject_style()

    st.markdown(
        """
        <div class="hero">
            <h1>\u5546\u54c1\u94fe\u63a5\u6570\u636e\u76d1\u6d4b\u9a7e\u9a76\u8231</h1>
            <p>\u652f\u6301\u591a Sheet Excel \u81ea\u52a8\u89e3\u6790\uff0c\u6bcf\u4e2a Sheet \u89c6\u4e3a\u4e00\u4e2a\u5546\u54c1\u94fe\u63a5\uff0c\u63d0\u4f9b\u603b\u89c8\u5bf9\u6bd4\u4e0e\u5355\u94fe\u63a5\u6df1\u5ea6\u5206\u6790\u3002</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    with st.sidebar:
        st.subheader("\u6570\u636e\u6e90")
        uploaded = st.file_uploader("\u4e0a\u4f20 Excel \u6587\u4ef6", type=["xlsx", "xls"])
        local_path = st.text_input("\u6216\u8f93\u5165\u672c\u5730\u6587\u4ef6\u8def\u5f84", value="")
        st.markdown("---")
        st.markdown("**\u4f7f\u7528\u6307\u5357\uff08\u5c0f\u767d\u7248\uff09**")
        st.caption("1. \u5148\u770b\u603b\u89c8\u8868\uff1a\u54ea\u4e2a\u94fe\u63a5\u8ba2\u5355\u6700\u9ad8\u3002")
        st.caption("2. \u518d\u9009\u94fe\u63a5\uff1a\u770b\u65f6\u95f4\u8d8b\u52bf\u662f\u5426\u4e0a\u5347\u3002")
        st.caption("3. \u6700\u540e\u770b\u6f0f\u6597\uff1a\u627e\u51fa\u6d41\u5931\u6700\u591a\u7684\u73af\u8282\u3002")

    source = uploaded if uploaded is not None else (local_path.strip() if local_path.strip() else None)
    if source is None:
        st.info("\u8bf7\u5148\u5728\u5de6\u4fa7\u4e0a\u4f20 Excel\uff0c\u6216\u586b\u5165\u672c\u5730\u6587\u4ef6\u8def\u5f84\u3002")
        return

    try:
        data = load_excel(source)
    except Exception as exc:
        st.error(f"\u8bfb\u53d6 Excel \u5931\u8d25: {exc}")
        return

    if not data:
        st.warning("Excel \u4e2d\u6ca1\u6709\u53ef\u8bfb\u53d6\u7684\u6570\u636e\u3002")
        return

    sheet_names = list(data.keys())
    if "selected_sheet" not in st.session_state or st.session_state.selected_sheet not in sheet_names:
        st.session_state.selected_sheet = sheet_names[0]

    with st.sidebar:
        st.markdown("---")
        st.subheader("\u94fe\u63a5\u65f6\u95f4\u7ebf\uff08\u8ddf\u968f\u9875\u9762\uff09")

        current_idx = sheet_names.index(st.session_state.selected_sheet)
        prev_col, next_col = st.columns(2)
        with prev_col:
            prev_clicked = st.button("\u4e0a\u4e00\u4e2a", use_container_width=True, disabled=current_idx == 0)
        with next_col:
            next_clicked = st.button("\u4e0b\u4e00\u4e2a", use_container_width=True, disabled=current_idx == len(sheet_names) - 1)

        if prev_clicked and current_idx > 0:
            current_idx -= 1
            st.session_state.selected_sheet = sheet_names[current_idx]
        if next_clicked and current_idx < len(sheet_names) - 1:
            current_idx += 1
            st.session_state.selected_sheet = sheet_names[current_idx]

        timeline_pos = st.slider(
            "\u65f6\u95f4\u7ebf\u4f4d\u7f6e",
            min_value=1,
            max_value=len(sheet_names),
            value=sheet_names.index(st.session_state.selected_sheet) + 1,
        )
        st.session_state.selected_sheet = sheet_names[timeline_pos - 1]

        quick_switch = st.selectbox(
            "\u5feb\u901f\u5207\u6362\u94fe\u63a5",
            options=sheet_names,
            index=timeline_pos - 1,
        )
        st.session_state.selected_sheet = quick_switch
        st.caption(
            f"\u5f53\u524d\u94fe\u63a5\uff1a{st.session_state.selected_sheet} "
            f"({sheet_names.index(st.session_state.selected_sheet) + 1}/{len(sheet_names)})"
        )

    render_overview(data)

    st.markdown("---")
    render_detail(st.session_state.selected_sheet, data[st.session_state.selected_sheet])


if __name__ == "__main__":
    main()
