"""Data loading utilities for the B2C intent dashboard."""

from __future__ import annotations

import os
from datetime import date
from typing import Final

import pandas as pd
import requests


INTENT_CATEGORIES: Final = [
    "Tiêu cực",
    "Gửi số điện thoại",
    "Muốn gặp CSKH",
    "Muốn mua hàng",
    "Hỏi tư vấn bình thường",  # Fallback category for unknown intents
]

# Raw intent values coming from API mapped to dashboard categories.
# Any value not in this mapping (or INTENT_CATEGORIES) will fall back to "Hỏi tư vấn bình thường".
RAW_INTENT_MAP: Final = {
    # Observed from logs: "buy" is the raw key for purchase intent.
    "buy": "Muốn mua hàng",
    "negative": "Tiêu cực",
    "cskh": "Muốn gặp CSKH",
    "phone": "Gửi số điện thoại",
    # "other" deliberately left unmapped so it goes to the generic "Hỏi tư vấn bình thường" bucket.
}


class InteractionDataLoader:
    """Load and sanitize interaction data from API."""

    API_BASE_URL: Final = "https://admin.visedu.vn:18000/api/logs/raw"
    API_TIMEOUT: Final = 30  # seconds

    def __init__(self, school: str | None = None) -> None:
        """Initialize the data loader."""
        self.school = school or os.getenv("DHKG_SCHOOL", "vnkgu")

    def _calculate_one_year_range(self) -> tuple[date, date]:
        """
        Calculate date range exactly 1 year ago from today.
        
        Handles leap years correctly. If today is Feb 29 and previous year
        is not a leap year, uses Feb 28.
        
        Returns:
            Tuple of (start_date, end_date) as date objects
        """
        end_date = date.today()
        
        # Calculate start date: exactly 1 year ago
        # Handle leap year edge case: if today is Feb 29 and previous year is not leap year
        if end_date.month == 2 and end_date.day == 29:
            try:
                start_date = end_date.replace(year=end_date.year - 1)
            except ValueError:
                # Previous year is not a leap year, use Feb 28
                start_date = end_date.replace(year=end_date.year - 1, day=28)
        else:
            start_date = end_date.replace(year=end_date.year - 1)
        
        return (start_date, end_date)

    def _build_api_url(self, start_date_str: str, end_date_str: str, page: int, limit: int) -> str:
        return f"{self.API_BASE_URL}?start_date={start_date_str}&end_date={end_date_str}&page={page}&limit={limit}&school={self.school}"

    def load_from_api(self) -> pd.DataFrame:
        """
        Load data from API with automatic 1-year date range and pagination.
        
        Returns:
            DataFrame with all records from the API
        """
        start_date, end_date = self._calculate_one_year_range()
        start_date_str = start_date.strftime("%Y-%m-%d")
        end_date_str = end_date.strftime("%Y-%m-%d")
        
        all_records = []
        page = 1
        limit = 100000
        
        while True:
            try:
                url = self._build_api_url(start_date_str, end_date_str, page, limit)
                
                # Make API request
                response = requests.get(url, timeout=self.API_TIMEOUT)
                response.raise_for_status()  # Raise exception for HTTP errors
                
                # Parse JSON response
                json_data = response.json()
                
                # Validate response structure
                if not isinstance(json_data, dict) or "data" not in json_data:
                    raise ValueError("Invalid API response: missing 'data' field")
                
                data_records = json_data["data"]
                
                # If no more records, break
                if not data_records or len(data_records) == 0:
                    break
                
                # Add records to collection
                all_records.extend(data_records)
                
                # If we got fewer records than the limit, we've reached the last page
                if len(data_records) < limit:
                    break
                
                # Move to next page
                page += 1
                
            except requests.exceptions.RequestException as e:
                raise ConnectionError(f"Failed to fetch data from API: {e}") from e
            except (KeyError, ValueError) as e:
                raise ValueError(f"Invalid API response format: {e}") from e
        
        # Convert to DataFrame
        if not all_records:
            return pd.DataFrame(columns=[
                "user_id", "question", "answer", "time_received", 
                "time_answered", "respond_time", "platform", "intent"
            ])
        
        df = pd.DataFrame(all_records)
        
        # Map question_intent to intent and drop answer_intent
        if "question_intent" in df.columns:
            df = df.rename(columns={"question_intent": "intent"})
        elif "intent" not in df.columns:
            raise ValueError("API response missing 'question_intent' or 'intent' field")
        
        # Drop answer_intent if present
        if "answer_intent" in df.columns:
            df = df.drop(columns=["answer_intent"])
        
        # Rename response_time to respond_time if needed (for consistency with existing code)
        if "response_time" in df.columns and "respond_time" not in df.columns:
            df = df.rename(columns={"response_time": "respond_time"})
        
        return df

    def process_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Parse datetimes, normalize intent labels, and add helper columns.

        Supports both the new schema and legacy CSVs that only had date/intents.
        """
        processed = df.copy()

        # Normalize intent label casing/spacing
        processed["intent"] = processed["intent"].astype(str).apply(self._normalize_intent)

        # Parse datetimes; support multiple formats:
        #   - MM/DD/YYYY HH:MM        (seconds implicitly :00)
        #   - YYYY/MM/DD HH:MM:SS
        original_time_received = processed["time_received"].astype(str).copy()
        processed["time_received"] = self._parse_datetime_series(processed["time_received"])

        if "time_answered" in processed.columns:
            processed["time_answered"] = self._parse_datetime_series(processed["time_answered"])
        else:
            processed["time_answered"] = pd.NaT

        # Backfill legacy-only date strings (dd/mm/YYYY) when parse failed
        legacy_mask = processed["time_received"].isna() & original_time_received.notna()
        if legacy_mask.any():
            processed.loc[legacy_mask, "time_received"] = pd.to_datetime(
                original_time_received[legacy_mask],
                errors="coerce",
                format="%d/%m/%Y",
            )

        # Derive day/hour for filtering and charts
        processed["day"] = processed["time_received"].dt.date
        processed["hour"] = processed["time_received"].dt.hour

        # Respond time: use provided or compute if possible
        if "respond_time" in processed.columns:
            processed["respond_time"] = pd.to_numeric(processed["respond_time"], errors="coerce")
        else:
            processed["respond_time"] = pd.NA
        computed_mask = processed["respond_time"].isna() & processed["time_answered"].notna()
        if computed_mask.any():
            processed.loc[computed_mask, "respond_time"] = (
                processed.loc[computed_mask, "time_answered"] - processed.loc[computed_mask, "time_received"]
            ).dt.total_seconds()

        # Ensure optional text columns exist for downstream use
        for text_col in ("question", "answer", "platform"):
            if text_col not in processed.columns:
                processed[text_col] = ""
        processed["platform"] = processed["platform"].fillna("Unknown")

        return processed

    def load_and_process(self) -> pd.DataFrame:
        """End-to-end helper to load and process data from API."""
        return self.process_data(self.load_from_api())

    def _normalize_intent(self, label: str) -> str:
        """
        Keep intent labels consistent with the expected categories.
        
        If the intent doesn't match any known category, it is mapped to "Hỏi tư vấn bình thường".
        """
        # Handle NaN/null/empty values
        if label is None or (isinstance(label, float) and pd.isna(label)):
            return "Hỏi tư vấn bình thường"
        
        label_str = str(label).strip()
        label_key = label_str.lower()
        
        # Handle empty string or "nan" string representation
        if not label_str or label_key == "nan":
            return "Hỏi tư vấn bình thường"
        
        # Map known raw API keys to Vietnamese categories first
        mapped_from_raw = RAW_INTENT_MAP.get(label_key)
        if mapped_from_raw:
            return mapped_from_raw
        
        # Exact match
        exact_match = label_str in INTENT_CATEGORIES
        if exact_match:
            return label_str
        
        # Case-insensitive match (handles casing/spacing variations)
        matched_intent = None
        for intent in INTENT_CATEGORIES:
            if label_str.lower() == intent.lower():
                matched_intent = intent
                break
        if matched_intent:
            return matched_intent
        
        # Unknown intent - map to "Hỏi tư vấn bình thường"
        return "Hỏi tư vấn bình thường"

    def _parse_datetime_series(self, series: pd.Series) -> pd.Series:
        """
        Try multiple datetime formats on a string series.

        Supported formats:
        - MM/DD/YYYY HH:MM        -> interpreted as HH:MM:00
        - YYYY-MM-DD HH:MM:SS
        - YYYY-MM-DD HH:MM        -> interpreted as HH:MM:00
        """
        as_str = series.astype(str)

        # First try MM/DD/YYYY HH:MM
        parsed = pd.to_datetime(
            as_str,
            errors="coerce",
            format="%m/%d/%Y %H:%M",
        )

        # Then fill remaining NaT with YYYY-MM-DD HH:MM:SS
        remaining_mask = parsed.isna() & as_str.notna()
        if remaining_mask.any():
            parsed_secondary = pd.to_datetime(
                as_str[remaining_mask],
                errors="coerce",
                format="%Y-%m-%d %H:%M:%S",
            )
            parsed.loc[remaining_mask] = parsed_secondary

        # Finally, handle YYYY-MM-DD HH:MM (no seconds)
        remaining_mask = parsed.isna() & as_str.notna()
        if remaining_mask.any():
            parsed_tertiary = pd.to_datetime(
                as_str[remaining_mask],
                errors="coerce",
                format="%Y-%m-%d %H:%M",
            )
            parsed.loc[remaining_mask] = parsed_tertiary

        return parsed


__all__ = ["InteractionDataLoader", "INTENT_CATEGORIES"]

