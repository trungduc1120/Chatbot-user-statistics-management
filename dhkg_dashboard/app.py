"""Streamlit dashboard for analyzing interaction intents."""

from __future__ import annotations

import time
import locale
from datetime import datetime, timezone, timedelta
from pathlib import Path

import pandas as pd
import streamlit as st

from charts import IntentCharts
from data_loader import InteractionDataLoader
from data_processor import InteractionDataProcessor
from streamlit_autorefresh import st_autorefresh


st.set_page_config(
    page_title="Đại học Kiên Giang Dashboard",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="collapsed",
)



try:
    locale.setlocale(locale.LC_TIME, "vi_VN.UTF-8")
except locale.Error:
    try:
        locale.setlocale(locale.LC_TIME, "vi_VN")
    except locale.Error:
        pass

loader = InteractionDataLoader()
processor = InteractionDataProcessor()
charts = IntentCharts()


def load_css() -> None:
    """Load custom CSS from external file."""
    css_path = Path(__file__).parent / "styles" / "custom.css"
    if css_path.exists():
        with open(css_path, encoding="utf-8") as f:
            st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)


@st.cache_data(ttl=30, show_spinner="Đang tải dữ liệu mới...")  # ttl=60 giây
def load_data():
    print("Đang load dữ liệu mới")
    data = loader.load_and_process()
    gmt7 = timezone(timedelta(hours=7))
    st.session_state.last_data_load_time = datetime.now(gmt7)
    return data


def refresh_data() -> None:
    """Manually refresh data without resetting the Streamlit session."""
    load_data.clear()
    st.rerun()


def sidebar_controls() -> tuple[pd.DataFrame, pd.Timestamp, pd.Timestamp, tuple, tuple, bool]:
    """Return data, start, end, intents, platforms, and apply_clicked flag."""
    st.sidebar.title("📁 Cấu hình dữ liệu")

    try:
        load_data.clear()
        df = load_data()
        # Initialize timestamp on first load if not set (GMT+7)
        if "last_data_load_time" not in st.session_state:
            gmt7 = timezone(timedelta(hours=7))
            st.session_state.last_data_load_time = datetime.now(gmt7)
        st.sidebar.success(f"Đã tải {len(df):,} bản ghi")
    except Exception as exc:
        st.sidebar.error(f"Lỗi khi tải dữ liệu từ API: {exc}")
        df = pd.DataFrame(
            columns=[
                "time_received",
                "intent",
                "user_id",
                "day",
                "platform",
                "respond_time",
            ]
        )

    if df.empty or df["time_received"].dropna().empty:
        today = pd.Timestamp.today().normalize()
        return df, today, today, (), (), False

    min_day = df["time_received"].min().date()
    max_day = df["time_received"].max().date()

    # Initialize session state for filter values
    if "filter_start_date" not in st.session_state:
        st.session_state.filter_start_date = min_day
    if "filter_end_date" not in st.session_state:
        st.session_state.filter_end_date = max_day
    if "filter_intents" not in st.session_state:
        st.session_state.filter_intents = []
    if "filter_platforms" not in st.session_state:
        st.session_state.filter_platforms = []

    # Date range input - handle single date selection gracefully
    date_input = st.sidebar.date_input(
        "Khoảng ngày",
        value=(st.session_state.filter_start_date, st.session_state.filter_end_date),
        min_value=min_day,
        max_value=max_day,
    )

    # Handle date_input return value (can be single date or tuple)
    # When user is selecting a date range, Streamlit may return:
    # - A tuple of 2 dates when both are selected
    # - A single date when only one is selected (during selection)
    if isinstance(date_input, tuple):
        if len(date_input) == 2:
            start_date, end_date = date_input
        elif len(date_input) == 1:
            # Only one date in tuple (edge case)
            start_date = date_input[0]
            end_date = st.session_state.filter_end_date
        else:
            # Empty tuple (shouldn't happen, but handle it)
            start_date = st.session_state.filter_start_date
            end_date = st.session_state.filter_end_date
    else:
        # Single date returned (user clicked one date, still selecting range)
        # Keep the existing end_date until both dates are selected
        start_date = date_input
        end_date = st.session_state.filter_end_date
        # If the selected date is after the current end_date, use it as end_date
        if start_date > st.session_state.filter_end_date:
            end_date = start_date
            start_date = st.session_state.filter_start_date

    # Update session state with current selections (before apply)
    st.session_state.filter_start_date = start_date
    st.session_state.filter_end_date = end_date

    # Intent filter
    intent_options = sorted(df["intent"].dropna().unique())
    selected_intents = st.sidebar.multiselect(
        "Lọc theo mục đích",
        options=intent_options,
        default=st.session_state.filter_intents,
    )
    st.session_state.filter_intents = selected_intents

    # Platform filter
    platform_options = sorted(df["platform"].dropna().unique())
    selected_platforms = st.sidebar.multiselect(
        "Lọc theo nền tảng",
        options=platform_options,
        default=st.session_state.filter_platforms,
    )
    st.session_state.filter_platforms = selected_platforms

    # Manual data refresh button
    # if st.sidebar.button("🔄 Làm mới dữ liệu từ API"):
    #     refresh_data()

    # Apply button
    apply_clicked = st.sidebar.button("🔄 Áp dụng bộ lọc", type="primary", use_container_width=True)

    if apply_clicked:
        st.sidebar.success("Đã áp dụng bộ lọc!")
    else:
        st.sidebar.caption("Nhấn 'Áp dụng bộ lọc' để cập nhật biểu đồ.")

    # Return current filter values (will be used only if apply_clicked is True)
    return (
        df,
        pd.Timestamp(st.session_state.filter_start_date),
        pd.Timestamp(st.session_state.filter_end_date),
        tuple(st.session_state.filter_intents),
        tuple(st.session_state.filter_platforms),
        apply_clicked,
    )


def main() -> None:
    load_css()

    # load_data.clear()

    st_autorefresh(interval=60_000, key="data_refresh")

    st.title(" Dashboard Thống kê người dùng Chatbot Đại học Kiên Giang")
    st.markdown(
        "Theo dõi tương tác khách hàng sử dụng chatbot Đại học Kiên Giang"
    )
    
    # Display last update time (GMT+7)
    if "last_data_load_time" in st.session_state:
        # Ensure timezone is GMT+7
        gmt7 = timezone(timedelta(hours=7))
        if st.session_state.last_data_load_time.tzinfo is None:
            # If no timezone, assume it's already GMT+7 and add timezone info
            last_time = st.session_state.last_data_load_time.replace(tzinfo=gmt7)
        else:
            # Convert to GMT+7 if it has a different timezone
            last_time = st.session_state.last_data_load_time.astimezone(gmt7)
        last_update_str = last_time.strftime("%d/%m/%Y %H:%M:%S")
        st.caption(f"🕒 Cập nhật dữ liệu lần cuối: {last_update_str} (GMT+7)")

    data, start, end, intents, platforms, apply_clicked = sidebar_controls()
    if data.empty:
        st.info("Không có dữ liệu hợp lệ. Vui lòng kiểm tra kết nối API.")
        return

    # Initialize session state for displayed data
    # On first load or when apply is clicked, update the displayed data
    try:
        del st.session_state['displayed_data']
    except:
        pass
    if "displayed_data" not in st.session_state:
        # First load: apply filters immediately
        filtered = processor.filter_by_date(data, (start, end))
        filtered = processor.filter_by_dimensions(filtered, intents=intents, platforms=platforms)
        st.session_state.displayed_data = filtered
        st.session_state.displayed_start = start
        st.session_state.displayed_end = end
        st.session_state.displayed_intents = intents
        st.session_state.displayed_platforms = platforms
    elif apply_clicked:
        # Apply button clicked: update with new filters
        filtered = processor.filter_by_date(data, (start, end))
        filtered = processor.filter_by_dimensions(filtered, intents=intents, platforms=platforms)
        st.session_state.displayed_data = filtered
        st.session_state.displayed_start = start
        st.session_state.displayed_end = end
        st.session_state.displayed_intents = intents
        st.session_state.displayed_platforms = platforms
    else:
        # Use previously applied filters (don't update until apply is clicked)
        filtered = st.session_state.displayed_data
        start = st.session_state.displayed_start
        end = st.session_state.displayed_end
        intents = st.session_state.displayed_intents
        platforms = st.session_state.displayed_platforms
    stats = processor.compute_stats(filtered, date_range=(start, end))
    intent_counts = processor.intent_distribution(filtered)
    platform_counts = processor.platform_distribution(filtered)
    monthly_df = processor.monthly_counts(filtered)
    rolling_df = processor.rolling_intent(filtered, date_range=(start, end))
    hourly_df = processor.hourly_distribution(filtered)
    response_daily = processor.response_time_by_day(filtered)

    st.subheader("📊 Thống kê tổng quan")
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Tổng số tin nhắn", f"{stats.total_records:,}")
    col2.metric("Số lượng user", f"{stats.unique_users:,}")
    col3.metric("Trung bình tin nhắn /ngày", f"{stats.avg_per_day:.1f} tin nhắn")
    col4.metric("Thời gian phản hồi (TB)", f"{stats.avg_response_seconds:.1f} s")

    if stats.total_records == 0:
        st.warning("Không có bản ghi trong khoảng thời gian đã chọn.")
        return

    st.caption(
        f"Dữ liệu từ {stats.first_day.strftime('%d/%m/%Y')} tới {stats.last_day.strftime('%d/%m/%Y')}."
    )

    st.divider()
    st.subheader("🔎 Phân bổ mục đích & nền tảng")

    chart_col1, chart_col2, chart_col3 = st.columns(3)
    with chart_col1:
        st.plotly_chart(charts.intent_distribution(intent_counts), use_container_width=True)
    with chart_col2:
        st.plotly_chart(charts.monthly_volume(monthly_df), use_container_width=True)
    with chart_col3:
        st.plotly_chart(charts.platform_distribution(platform_counts), use_container_width=True)

    st.divider()
    st.subheader("📈 Xu hướng hàng ngày & phản hồi")
    trend_col1, trend_col2 = st.columns(2)
    with trend_col1:
        st.plotly_chart(charts.rolling_trend(rolling_df), use_container_width=True)
        st.caption("Đường xu hướng hiển thị trung bình trượt mỗi ngày cho từng mục đích chat.")
    with trend_col2:
        st.plotly_chart(charts.response_time_trend(response_daily), use_container_width=True)
        st.caption("Thời gian phản hồi trung bình (giây) theo ngày.")

    st.divider()
    st.subheader("⏰ Phân bổ theo giờ trong ngày")
    st.plotly_chart(charts.hourly_distribution(hourly_df), use_container_width=True)



if __name__ == "__main__":
    main()

