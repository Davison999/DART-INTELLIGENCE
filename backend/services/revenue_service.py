"""
Revenue Analytics Service
"""
import pandas as pd
from datetime import datetime, timedelta
from backend.services.passenger_service import PassengerService
from config.constants import BASE_FARE

class RevenueService:
    @staticmethod
    def get_revenue_summary(
        start_date: datetime.date, 
        end_date: datetime.date,
        station: str = "All Stations",
        route: str = "All Routes",
        card_type: str = "All Card Types",
        passenger_category: str = "All Categories",
        travel_period: str = "All Periods"
    ) -> pd.DataFrame:
        """
        Calculates daily revenue dynamically linked to passenger counts.
        Uses BASE_FARE from config.constants.
        Groups revenue dynamically by travel_date.
        """
        filtered = PassengerService._filter_active_dataset(
            start_date=start_date,
            end_date=end_date,
            station=station,
            route=route,
            card_type=card_type,
            passenger_category=passenger_category,
            travel_period=travel_period
        )
        if filtered.empty:
            return pd.DataFrame(columns=["date", "fare_revenue", "smart_card_topups"])

        # Determine fare amount
        if "fare_amount" in filtered.columns:
            fare_vals = pd.to_numeric(filtered["fare_amount"], errors="coerce").fillna(BASE_FARE)
        else:
            fare_vals = BASE_FARE

        filtered = filtered.copy()
        filtered["fare_revenue"] = filtered["passenger_count"] * fare_vals
        filtered["smart_card_topups"] = filtered["fare_revenue"] * filtered["card_share"]

        # Group dynamically by travel_date
        grouped = filtered.groupby("travel_date").agg({
            "fare_revenue": "sum",
            "smart_card_topups": "sum"
        }).reset_index()

        # Rename for compatibility
        grouped = grouped.rename(columns={"travel_date": "date"})

        # Sort chronologically by date
        grouped["date_parsed"] = pd.to_datetime(grouped["date"]).dt.date
        grouped = grouped.sort_values("date_parsed").drop(columns=["date_parsed"])
        
        return grouped

