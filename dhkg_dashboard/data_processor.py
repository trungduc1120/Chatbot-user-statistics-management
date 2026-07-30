"""Data processing helpers for the B2C intent dashboard."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Tuple

import pandas as pd


@dataclass(frozen=True)
class DashboardStats:
    total_records: int
    unique_users: int
    total_days: int
    avg_per_day: float
    avg_response_seconds: float
    median_response_seconds: float
    first_day: pd.Timestamp
    last_day: pd.Timestamp


class InteractionDataProcessor:
    """Aggregate, filter, and summarize the interaction dataset."""

    def filter_by_date(
        self, df: pd.DataFrame, date_range: Tuple[pd.Timestamp, pd.Timestamp]
    ) -> pd.DataFrame:
        """Filter inclusive by calendar date on `time_received`."""
        start, end = date_range
        start_day = pd.Timestamp(start).normalize()
        end_day = pd.Timestamp(end).normalize() + pd.Timedelta(days=1)
        mask = (df["time_received"] >= start_day) & (df["time_received"] < end_day)
        return df.loc[mask].copy()

    def filter_by_dimensions(
        self,
        df: pd.DataFrame,
        intents: Tuple[str, ...] | None = None,
        platforms: Tuple[str, ...] | None = None,
    ) -> pd.DataFrame:
        filtered = df
        if intents:
            filtered = filtered[filtered["intent"].isin(intents)]
        if platforms:
            filtered = filtered[filtered["platform"].isin(platforms)]
        return filtered

    def compute_stats(
        self,
        df: pd.DataFrame,
        date_range: Tuple[pd.Timestamp, pd.Timestamp] | None = None,
    ) -> DashboardStats:
        """
        Compute high-level stats for the dashboard.

        avg_per_day is calculated over the total number of calendar days in the
        selected date range (including days with zero messages), not just the
        days that have data.
        """
        if df.empty:
            return DashboardStats(
                total_records=0,
                unique_users=0,
                total_days=0,
                avg_per_day=0.0,
                avg_response_seconds=0.0,
                median_response_seconds=0.0,
                first_day=pd.NaT,
                last_day=pd.NaT,
            )

        df = df.copy()
        df["date"] = df["time_received"].dt.floor("D")

        daily_counts = df.groupby("date").size()
        response_times = df["respond_time"].dropna()

        total_records = int(daily_counts.sum())
        unique_users = int(df["user_id"].nunique())

        # Determine the date range to use for averaging
        if date_range is not None:
            start, end = date_range
            start_day = pd.Timestamp(start).normalize()
            end_day = pd.Timestamp(end).normalize()
        else:
            start_day = pd.Timestamp(daily_counts.index.min()).normalize()
            end_day = pd.Timestamp(daily_counts.index.max()).normalize()

        # Total calendar days in the range, inclusive
        total_days = int((end_day - start_day).days) + 1
        avg_per_day = float(total_records) / total_days if total_days > 0 else 0.0

        return DashboardStats(
            total_records=total_records,
            unique_users=unique_users,
            total_days=total_days,
            avg_per_day=avg_per_day,
            avg_response_seconds=float(response_times.mean()) if not response_times.empty else 0.0,
            median_response_seconds=float(response_times.median()) if not response_times.empty else 0.0,
            first_day=start_day,
            last_day=end_day,
        )

    def intent_distribution(self, df: pd.DataFrame) -> pd.Series:
        return df["intent"].value_counts().sort_values(ascending=False)

    def platform_distribution(self, df: pd.DataFrame) -> pd.Series:
        return df["platform"].value_counts().sort_values(ascending=False)

    def monthly_counts(self, df: pd.DataFrame) -> pd.DataFrame:
        """Aggregate interaction counts by month using time_received."""
        if df.empty:
            return pd.DataFrame(columns=["month", "records"])

        counts = (
            df.set_index("time_received")
            .resample("ME")
            .size()
            .reset_index(name="records")
        )
        # Display month as MM/YYYY (e.g. 12/2025) instead of full month-end date
        counts["month"] = counts["time_received"].dt.strftime("%m/%Y")
        counts = counts.rename(columns={"time_received": "month_end"})
        return counts[["month", "month_end", "records"]]

    def daily_counts(self, df: pd.DataFrame) -> pd.DataFrame:
        if df.empty:
            return pd.DataFrame(columns=["date", "records"])

        counts = (
            df.groupby(df["time_received"].dt.floor("D"))
            .size()
            .reset_index(name="records")
            .rename(columns={"time_received": "date"})
            .sort_values("date")
        )
        counts["date_label"] = counts["date"].dt.strftime("%m/%d/%Y")
        return counts

    def rolling_intent(self, df: pd.DataFrame, date_range: tuple[pd.Timestamp, pd.Timestamp] | None = None, window: int = 7) -> pd.DataFrame:
        """
        Trả về tổng số lượt chat mỗi ngày cho từng mục đích.

        Thay vì tính trung bình trượt 7 ngày, hàm này đơn giản đếm số bản ghi
        theo (ngày, intent) để vẽ biểu đồ "tổng lượt chat mỗi ngày cho từng
        mục đích chat".
        
        Ensures all dates in the range and all intents are included, with 0 counts
        for missing combinations.
        """
        if df.empty:
            if date_range:
                start, end = date_range
                start_day = pd.Timestamp(start).normalize()
                end_day = pd.Timestamp(end).normalize()
                all_dates = pd.date_range(start=start_day, end=end_day, freq="D")
                return pd.DataFrame(columns=["date", "intent", "daily_count"])
            return pd.DataFrame(columns=["date", "intent", "daily_count"])

        df = df.copy()
        df["date"] = df["time_received"].dt.floor("D")

        # Get all unique intents
        all_intents = sorted(df["intent"].dropna().unique())
        
        # Get date range
        if date_range:
            start, end = date_range
            start_day = pd.Timestamp(start).normalize()
            end_day = pd.Timestamp(end).normalize()
        else:
            start_day = df["date"].min()
            end_day = df["date"].max()
        
        # Generate all dates in the range
        all_dates = pd.date_range(start=start_day, end=end_day, freq="D")
        
        # Count actual data
        counts = (
            df.groupby(["date", "intent"])
            .size()
            .reset_index(name="daily_count")
        )
        
        # Create complete cartesian product of dates × intents
        date_intent_combos = pd.MultiIndex.from_product(
            [all_dates, all_intents],
            names=["date", "intent"]
        ).to_frame(index=False)
        
        # Merge with actual counts, filling missing with 0
        result = date_intent_combos.merge(
            counts,
            on=["date", "intent"],
            how="left"
        ).fillna({"daily_count": 0})
        
        # Ensure daily_count is integer
        result["daily_count"] = result["daily_count"].astype(int)
        
        # Sort by date and intent
        result = result.sort_values(["date", "intent"]).reset_index(drop=True)
        
        return result

    def hourly_distribution(self, df: pd.DataFrame) -> pd.DataFrame:
        """Count messages by hour of day from time_received."""
        if df.empty:
            return pd.DataFrame(columns=["hour", "records"])

        counts = (
            df.groupby(df["time_received"].dt.hour)
            .size()
            .reindex(range(24), fill_value=0)
            .reset_index()
            .rename(columns={"index": "hour", 0: "records"})
        )
        counts.columns = ["hour", "records"]
        return counts

    def response_time_by_day(self, df: pd.DataFrame) -> pd.DataFrame:
        """Average response time per day (seconds)."""
        if df.empty or df["respond_time"].dropna().empty:
            return pd.DataFrame(columns=["date", "avg_response_seconds"])

        daily = (
            df.dropna(subset=["respond_time"])
            .groupby(df["time_received"].dt.floor("D"))["respond_time"]
            .mean()
            .reset_index(name="avg_response_seconds")
            .rename(columns={"time_received": "date"})
            .sort_values("date")
        )
        daily["date_label"] = daily["date"].dt.strftime("%m/%d/%Y")
        return daily

    def prepare_download(self, df: pd.DataFrame) -> pd.DataFrame:
        export_df = df.copy()
        export_df["time_received"] = export_df["time_received"].dt.strftime("%Y-%m-%d %H:%M:%S")
        export_df["time_answered"] = export_df["time_answered"].dt.strftime("%Y-%m-%d %H:%M:%S")
        return export_df


__all__ = ["InteractionDataProcessor", "DashboardStats"]

