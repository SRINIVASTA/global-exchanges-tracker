from datetime import date, datetime, timedelta, timezone
import streamlit as st
import pandas as pd
from src.data_engine import fetch_master_list, execute_live_ingestion
from src.pdf_generator import generate_pdf_report
from src.email_service import EnterpriseEmailService

st.set_page_config(
    page_title="Global Exchanges Market Performance Enterprise Workspace",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

if "df" not in st.session_state:
    st.session_state.df = fetch_master_list()

if "pipeline_executed" not in st.session_state:
    st.session_state.pipeline_executed = (
        "Last_Price" in st.session_state.df.columns
        and not st.session_state.df["Last_Price"].dropna().empty
    )

# ==========================================
# MAIN DATA PREPARATION
# ==========================================
df = st.session_state.df.copy()

if "Last_Price" in df.columns and "Prev_Close" in df.columns:
    df["Previous Close"] = df["Prev_Close"]
    df["Last Closing Price"] = df["Last_Price"]
    df["Price Difference"] = (df["Last Closing Price"] - df["Previous Close"]).round(2)
    df["% Difference"] = ((df["Price Difference"] / df["Previous Close"]) * 100).round(2)

# ==========================================
# SIDEBAR: PIPELINE & DATE CONTROLS
# ==========================================
with st.sidebar:
    st.header("⚙️ Pipeline Execution Control")
    if st.button("🚀 Execute Live Ingestion", type="primary", use_container_width=True):
        with st.spinner("Ingesting multi-exchange telemetry via yfinance..."):
            st.session_state.df = execute_live_ingestion(
                start_date=st.session_state.get("start_date"),
                end_date=st.session_state.get("end_date"),
            )
            st.session_state.pipeline_executed = True
        st.rerun()

    st.divider()
    st.subheader("📅 Date Horizon Filters")
    default_end = date.today()
    default_start = default_end - timedelta(days=5)
    start_date = st.date_input("Start Date", value=default_start, format="DD-MM-YYYY", key="start_date")
    end_date = st.date_input("End Date", value=default_end, format="DD-MM-YYYY", key="end_date")

    st.divider()
    st.subheader("📧 Document Delivery Terminal")
    pdf_columns = st.multiselect(
        "PDF Columns to Export",
        options=[
            "Ticker Symbol",
            "Company / Scrip Name",
            "Enddate Close Price",
            "Price Change",
            "up/down",
        ],
        default=[
            "Ticker Symbol",
            "Company / Scrip Name",
            "Enddate Close Price",
            "Price Change",
            "up/down",
        ],
    )
    pdf_slot = st.empty()
    email_slot = st.empty()
# ==========================================
# MAIN DESKTOP WORKSPACE
# ==========================================
st.title("📊 Global Exchanges Market Performance Enterprise Workspace")
st.caption("Automated ingestion pipeline mapping tracking deltas across India (BSE/NSE), USA, China, Singapore & global exchanges with interactive absolute price variance analysis dashboards.")

if not st.session_state.pipeline_executed:
    st.warning("⚠️ **Hub Pipeline Standby:** Displaying structural index & constituent registry. Live metrics will map below after running execution pipeline.")

tab_ledger, tab_analytics = st.tabs(["📋 Master Ledger Workspace", "📈 Cross-Sectional Analytics"])

with tab_ledger:
    # Cascaded Registry Filters: Country -> Exchange -> Index -> Scrip -> Ticker
    has_scrip_col = "Scrip / Constituent Name" in df.columns
    cols_ui = st.columns(5 if has_scrip_col else 4)

    with cols_ui[0]:
        selected_countries = st.multiselect(
            "Country",
            options=df["Country"].dropna().unique().tolist(),
            default=[],
        )
    with cols_ui[1]:
        exchange_pool = df[df["Country"].isin(selected_countries)] if selected_countries else df
        selected_exchanges = st.multiselect(
            "Exchange",
            options=exchange_pool["Exchange"].dropna().unique().tolist(),
            default=[],
        )
    with cols_ui[2]:
        index_pool = exchange_pool[exchange_pool["Exchange"].isin(selected_exchanges)] if selected_exchanges else exchange_pool
        selected_indices = st.multiselect(
            "Index / Benchmark Name",
            options=index_pool["Index / Benchmark Name"].dropna().unique().tolist(),
            default=[],
        )

    scrip_pool = index_pool[index_pool["Index / Benchmark Name"].isin(selected_indices)] if selected_indices else index_pool
    selected_scrips = []

    if has_scrip_col:
        with cols_ui[3]:
            selected_scrips = st.multiselect(
                "Scrip / Constituent Name",
                options=scrip_pool["Scrip / Constituent Name"].dropna().unique().tolist(),
                default=[],
            )
        ticker_pool = scrip_pool[scrip_pool["Scrip / Constituent Name"].isin(selected_scrips)] if selected_scrips else scrip_pool
        ticker_col_slot = cols_ui[4]
    else:
        ticker_pool = scrip_pool
        ticker_col_slot = cols_ui[3]

    with ticker_col_slot:
        selected_tickers = st.multiselect(
            "yfinance Ticker",
            options=ticker_pool["yfinance Ticker"].dropna().unique().tolist(),
            default=[],
        )

    # ==========================================
    # CLOSE PRICE RANGE FILTER (E.G., 100 TO 1000)
    # ==========================================
    has_price_col = "Last Closing Price" in df.columns and not df["Last Closing Price"].dropna().empty
    p_col1, p_col2, p_col3, p_col4 = st.columns([1.2, 1.0, 1.0, 1.3])
    with p_col1:
        enable_price_filter = st.checkbox(
            "💰 Filter by Close Price Range",
            value=False,
            disabled=not has_price_col,
            help="Execute live ingestion first to filter scrips by closing price.",
        )
    with p_col2:
        min_price = st.number_input(
            "Min Close Price",
            min_value=0.0,
            value=100.0,
            step=50.0,
            disabled=not (has_price_col and enable_price_filter),
        )
    with p_col3:
        max_price = st.number_input(
            "Max Close Price",
            min_value=0.0,
            value=1000.0,
            step=50.0,
            disabled=not (has_price_col and enable_price_filter),
        )
    with p_col4:
        keep_benchmark_index = st.checkbox(
            "Keep Parent Index Row",
            value=False,
            disabled=not (has_price_col and enable_price_filter and has_scrip_col),
        )

    filtered_df = df.copy()
    if selected_countries:
        filtered_df = filtered_df[filtered_df["Country"].isin(selected_countries)]
    if selected_exchanges:
        filtered_df = filtered_df[filtered_df["Exchange"].isin(selected_exchanges)]
    if selected_indices:
        filtered_df = filtered_df[filtered_df["Index / Benchmark Name"].isin(selected_indices)]
    if has_scrip_col and selected_scrips:
        filtered_df = filtered_df[filtered_df["Scrip / Constituent Name"].isin(selected_scrips)]
    if selected_tickers:
        filtered_df = filtered_df[filtered_df["yfinance Ticker"].isin(selected_tickers)]

    # Deduplicate overlapping scrips across indices unless exactly 1 index is selected
    if has_scrip_col and len(selected_indices) != 1:
        is_index_row = filtered_df["Scrip / Constituent Name"].str.endswith("(Index)", na=False)
        filtered_df = pd.concat([
            filtered_df[is_index_row],
            filtered_df[~is_index_row].drop_duplicates(subset=["Exchange", "yfinance Ticker"]),
        ]).sort_index()

    # Apply Close Price Range Filter
    if has_price_col and enable_price_filter:
        low_p, high_p = min(min_price, max_price), max(min_price, max_price)
        prices = pd.to_numeric(filtered_df["Last Closing Price"], errors="coerce")
        price_mask = prices.notna() & (prices >= low_p) & (prices <= high_p)
        if keep_benchmark_index and has_scrip_col:
            idx_mask = filtered_df["Scrip / Constituent Name"].str.endswith("(Index)", na=False)
            filtered_df = filtered_df[price_mask | idx_mask]
        else:
            filtered_df = filtered_df[price_mask]

    # ==========================================
    # LIVE COUNT SUMMARY (INDICES + SCRIPS = TOTAL)
    # ==========================================
    if has_scrip_col:
        index_count = int(filtered_df["Scrip / Constituent Name"].str.endswith("(Index)", na=False).sum())
        scrip_count = len(filtered_df) - index_count
    else:
        index_count = len(filtered_df)
        scrip_count = 0

    total_count = len(filtered_df)
    breakdown_label = (
        f"{index_count} Index + {scrip_count} Scrips = {total_count}"
        if index_count == 1
        else f"{index_count} Indices + {scrip_count} Scrips = {total_count}"
    )

    has_live_prices = "% Difference" in filtered_df.columns and not filtered_df["% Difference"].dropna().empty

    if has_live_prices:
        missing_count = int(filtered_df["% Difference"].isna().sum())
        k1, k2, k3, k4, k5 = st.columns([1.7, 0.9, 0.9, 1.0, 1.3])
        k1.metric("Selection Breakdown", breakdown_label)
        k2.metric("Advancing (🟢)", int((filtered_df["% Difference"] > 0).sum()))
        k3.metric("Declining (🔴)", int((filtered_df["% Difference"] < 0).sum()))
        k4.metric("Missing / N/A (⚠️)", missing_count)
        last_sync = (
            str(filtered_df["Updated_At"].dropna().iloc[0])
            if "Updated_At" in filtered_df.columns and not filtered_df["Updated_At"].dropna().empty
            else "N/A"
        )
        k5.metric("Last Sync Timestamp", last_sync)

        if missing_count > 0:
            if st.checkbox(f"⚠️ Show only {missing_count} Missing / N/A ticker(s)", value=False):
                filtered_df = filtered_df[filtered_df["% Difference"].isna()]
    else:
        k1, k2, k3 = st.columns([1.6, 1, 1])
        k1.metric("Selection Breakdown", breakdown_label)
        k2.metric("Indices", index_count)
        k3.metric("Scrips", scrip_count)

    base_cols = [
        c for c in ["Country", "Exchange", "Index / Benchmark Name", "Scrip / Constituent Name", "yfinance Ticker"]
        if c in filtered_df.columns
    ]
    calc_cols = [
        c for c in ["Previous Close", "Last Closing Price", "Price Difference", "% Difference", "Day_High", "Day_Low", "Market_Date", "Updated_At"]
        if c in filtered_df.columns
    ]
    display_df = filtered_df[base_cols + calc_cols]

    def color_variance(val):
        if pd.isna(val):
            return ""
        color = "#16a34a" if val > 0 else ("#dc2626" if val < 0 else "gray")
        return f"color: {color}; font-weight: bold;"

    styled_df = display_df.style
    if "Price Difference" in display_df.columns and "% Difference" in display_df.columns:
        styled_df = styled_df.map(color_variance, subset=["Price Difference", "% Difference"])

    st.dataframe(styled_df, use_container_width=True, hide_index=True, height=560)
# ==========================================
# POPULATE SIDEBAR PDF DOWNLOAD & EMAIL DISPATCH (FILTERED DATA ONLY)
# ==========================================
if selected_indices:
    active_label = ", ".join(selected_indices)
elif selected_exchanges:
    active_label = ", ".join(selected_exchanges)
elif selected_countries:
    active_label = ", ".join(selected_countries)
else:
    active_label = "Global Exchanges"

if has_price_col and enable_price_filter:
    low_p, high_p = min(min_price, max_price), max(min_price, max_price)
    active_label = f"{active_label} (Price {low_p:g}-{high_p:g})"

pdf_title = f"Filtered {active_label} Market Performance Ledger"
filtered_pdf_path = generate_pdf_report(
    filtered_df,
    report_title=pdf_title,
    summary_text=f"Selection Summary: {breakdown_label}",
    selected_cols=pdf_columns,
)

with open(filtered_pdf_path, "rb") as f:
    filtered_pdf_bytes = f.read()

safe_prefix = (
    active_label.replace(", ", "_")
    .replace(" ", "_")
    .replace("/", "_")
    .replace("(", "")
    .replace(")", "")
)
ist_stamp = datetime.now(timezone(timedelta(hours=5, minutes=30))).strftime("%Y%m%d_%H%M_IST")
dynamic_pdf_name = f"{safe_prefix}_Filtered_Performance_{ist_stamp}.pdf"

pdf_slot.download_button(
    label=f"📥 Download Filtered PDF ({len(filtered_df)} rows)",
    data=filtered_pdf_bytes,
    file_name=dynamic_pdf_name,
    mime="application/pdf",
    use_container_width=True,
)

if email_slot.button("📤 Dispatch Filtered PDF via Email", use_container_width=True):
    try:
        gmail_cfg = dict(st.secrets["gmail"]) if "gmail" in st.secrets else dict(st.secrets)
        sender_email = str(gmail_cfg.get("username", "")).strip()
        app_password = str(gmail_cfg.get("app_password", "")).strip()
        raw_to = gmail_cfg.get("to_email", "")

        if isinstance(raw_to, list):
            recipient_string = ", ".join(str(r).strip() for r in raw_to if str(r).strip())
        else:
            recipient_string = str(raw_to).strip()

        if not sender_email or not app_password or not recipient_string:
            st.sidebar.error("Missing SMTP credentials (username, app_password, or to_email) in secrets.")
        else:
            with st.spinner("Dispatching PDF report via secure SMTP relay..."):
                sent_count = EnterpriseEmailService.send_report(
                    recipient_string=recipient_string,
                    attachment_path=str(filtered_pdf_path),
                    sender_email=sender_email,
                    app_password=app_password,
                    subject=f"Automated Executive Briefing: {active_label} Market Matrix",
                )
            st.sidebar.success(f"Dispatched filtered PDF report to {sent_count} recipient(s).")
    except Exception as e:
        st.sidebar.error(f"SMTP Error: {e}")

with tab_analytics:
    if "% Difference" not in filtered_df.columns or filtered_df["% Difference"].dropna().empty:
        st.info("Run **🚀 Execute Live Ingestion** from the sidebar to unlock Cross-Sectional Analytics charts.")
    else:
        chart_df = filtered_df.dropna(subset=["% Difference"]).sort_values("% Difference", ascending=False)
        label_col = "Scrip / Constituent Name" if has_scrip_col else "Index / Benchmark Name"
        st.subheader("Percentage Variance (%) Across Filtered Instruments")
        st.bar_chart(chart_df.set_index(label_col)["% Difference"], use_container_width=True)

        st.subheader("Country-Level Average Performance (%)")
        country_perf = chart_df.groupby("Country", as_index=True)["% Difference"].mean().sort_values(ascending=False)
        st.bar_chart(country_perf, use_container_width=True)
