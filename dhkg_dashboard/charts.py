"""Plotly chart helpers for the B2C intent dashboard."""

from __future__ import annotations

import plotly.express as px
import plotly.graph_objects as go
import pandas as pd


# Intent translation mapping to Vietnamese
INTENT_TRANSLATIONS = {
    "phone": "người dùng gửi số điện thoại",
    "expert": "người dùng muốn gặp chuyên gia",
    "buy": "người dùng muốn mua hàng",
    "maintenance": "người dùng muốn bảo dưỡng",
    "negative": "người dùng phản hồi tiêu cực",
    "normal": "tư vấn bình thường",
}


def translate_intent(intent: str) -> str:
    """Translate intent label to Vietnamese."""
    return INTENT_TRANSLATIONS.get(intent, intent)


class IntentCharts:
    """Create consistent Plotly visuals."""

    def intent_distribution(self, counts: pd.Series) -> go.Figure:
        if counts.empty:
            return self._empty_chart("Chưa có dữ liệu mục đích")
        # Translate intent labels to Vietnamese
        translated_names = counts.index.map(translate_intent)
        fig = px.pie(
            values=counts.values,
            names=translated_names,
            title="Phân bố mục đích tương tác",
            hole=0.35,
        )
        fig.update_traces(textposition="inside", textinfo="percent+label")
        return self._apply_theme(fig)

    def monthly_volume(self, monthly_df: pd.DataFrame) -> go.Figure:
        if monthly_df.empty:
            return self._empty_chart("Chưa có dữ liệu theo tháng")
        fig = px.bar(
            monthly_df,
            x="month",
            y="records",
            title="Số lượng tương tác mỗi tháng",
            text="records",
        )
        fig.update_traces(textposition='outside')
        fig.update_layout(
            yaxis_title="Tin nhắn",
            xaxis_title="Tháng",
            xaxis=dict(type="category"),
        )
        return self._apply_theme(fig)

    def daily_volume(self, daily_df: pd.DataFrame) -> go.Figure:
        if daily_df.empty:
            return self._empty_chart("Chưa có dữ liệu theo ngày")
        fig = px.area(
            daily_df,
            x="date_label" if "date_label" in daily_df.columns else "date",
            y="records",
            title="Số lượng tương tác mỗi ngày",
        )
        fig.update_traces(mode="lines+markers")
        fig.update_layout(
            yaxis_title="Tin nhắn",
            xaxis_title="Ngày",
            xaxis=dict(type="category"),
        )
        return self._apply_theme(fig)

    def platform_distribution(self, counts: pd.Series) -> go.Figure:
        if counts.empty:
            return self._empty_chart("Chưa có dữ liệu nền tảng")
        fig = px.pie(
            values=counts.values,
            names=counts.index,
            title="Phân bố nền tảng",
            hole=0.25,
        )
        fig.update_traces(textposition="inside", textinfo="percent+label")
        return self._apply_theme(fig)

    def response_time_trend(self, daily_df: pd.DataFrame) -> go.Figure:
        if daily_df.empty:
            return self._empty_chart("Chưa có dữ liệu thời gian phản hồi")
        fig = px.line(
            daily_df,
            x="date_label" if "date_label" in daily_df.columns else "date",
            y="avg_response_seconds",
            title="Thời gian phản hồi trung bình theo ngày (giây)",
            markers=True,
        )
        fig.update_layout(
            yaxis_title="Giây",
            xaxis_title="Ngày",
            xaxis=dict(type="category"),
        )
        return self._apply_theme(fig)

    def hourly_distribution(self, hourly_df: pd.DataFrame) -> go.Figure:
        if hourly_df.empty:
            return self._empty_chart("Chưa có dữ liệu theo giờ")
        fig = px.bar(
            hourly_df,
            x="hour",
            y="records",
            title="Phân bổ tin nhắn theo giờ trong ngày",
            labels={"hour": "Giờ", "records": "Số tin nhắn"},
        )
        fig.update_traces(textposition="outside")
        fig.update_layout(xaxis=dict(dtick=1))
        return self._apply_theme(fig)

    def rolling_trend(self, rolling_df: pd.DataFrame) -> go.Figure:
        if rolling_df.empty:
            return self._empty_chart("Chưa có dữ liệu theo ngày theo mục đích")
        # Translate intent labels to Vietnamese
        rolling_df = rolling_df.copy()
        rolling_df["intent_vn"] = rolling_df["intent"].map(translate_intent)
        fig = px.line(
            rolling_df,
            x="date",
            y="daily_count",
            color="intent_vn",
            title="Tổng lượt chat mỗi ngày theo từng mục đích",
        )
        fig.update_layout(
            yaxis_title="Lượt chat hàng ngày",
            xaxis_title="Ngày",
            legend_title="Mục đích",
            xaxis=dict(tickformat="%m/%d/%Y"),
            yaxis=dict(rangemode="tozero", range=[0, None]),
        )
        # Apply theme but preserve y-axis range settings
        fig = self._apply_theme(fig)
        # Re-apply y-axis range after theme (to ensure it's not overridden)
        fig.update_layout(yaxis=dict(
            rangemode="tozero",
            range=[0, None],
            color="#000000",
            title=dict(font=dict(color="#000000")),
            tickfont=dict(color="#000000"),
            linecolor="#000000",
            gridcolor="#CCCCCC",
        ))
        return fig

    def _empty_chart(self, title: str) -> go.Figure:
        fig = go.Figure()
        fig.update_layout(
            title=title,
            xaxis=dict(visible=False),
            yaxis=dict(visible=False),
            annotations=[
                dict(
                    text="Không có dữ liệu",
                    x=0.5,
                    y=0.5,
                    showarrow=False,
                    xref="paper",
                    yref="paper",
                )
            ],
        )
        return fig

    def _apply_theme(self, fig: go.Figure) -> go.Figure:
        fig.update_layout(
            paper_bgcolor="#FFFFFF",
            plot_bgcolor="#FFFFFF",
            font=dict(color="#000000"),
            legend=dict(font=dict(color="#000000")),
            title=dict(font=dict(color="#000000")),
            xaxis=dict(
                color="#000000",
                title=dict(font=dict(color="#000000")),
                tickfont=dict(color="#000000"),
                linecolor="#000000",
                gridcolor="#CCCCCC",
            ),
            yaxis=dict(
                color="#000000",
                title=dict(font=dict(color="#000000")),
                tickfont=dict(color="#000000"),
                linecolor="#000000",
                gridcolor="#CCCCCC",
            ),
        )
        return fig


__all__ = ["IntentCharts"]

