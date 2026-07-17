import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from backend.services.passenger_service import PassengerService

class ForecastService:
    @staticmethod
    def forecast_passenger_demand(
        days_ahead: int = 7, 
        station: str = "All Stations",
        route: str = "All Routes"
    ) -> pd.DataFrame:
        """
        Calculates projected daily boardings dynamically based on active filters.
        Projections are derived from historical flows in the imported dataset.
        """
        active_bounds = PassengerService.get_active_date_bounds()
        if not active_bounds:
            return pd.DataFrame(columns=["date", "projected_passengers"])

        max_date = active_bounds[1]
        start_date = max_date + timedelta(days=1)
        dates = [start_date + timedelta(days=x) for x in range(days_ahead)]

        # Get historical active dataset and filter it
        active_df = PassengerService._prepare_active_dataset(PassengerService._get_active_dataset())
        if active_df.empty:
            return pd.DataFrame(columns=["date", "projected_passengers"])

        df = active_df.copy()
        if station != "All Stations" and "station" in df.columns:
            df = df[df["station"] == station]
        if route != "All Routes" and "route" in df.columns:
            df = df[df["route"] == route]

        if df.empty:
            return pd.DataFrame({
                "date": dates,
                "projected_passengers": [0] * days_ahead
            })

        # Calculate daily boarding totals by grouping transactions by travel date
        daily_totals = df.groupby("date_only")["passenger_count"].sum()
        overall_avg = daily_totals.mean() if not daily_totals.empty else 0

        # Calculate weekday averages
        daily_df = daily_totals.reset_index()
        daily_df["weekday"] = pd.to_datetime(daily_df["date_only"]).dt.weekday
        weekday_avgs = daily_df.groupby("weekday")["passenger_count"].mean()

        # If a weekday has no data, default it to overall average
        for w in range(7):
            if w not in weekday_avgs:
                weekday_avgs[w] = overall_avg

        predictions = []
        for i, dt in enumerate(dates):
            w = dt.weekday()
            w_avg = weekday_avgs[w]
            projected_val = int(w_avg * (0.97 + (i * 0.02) % 0.08))
            predictions.append(projected_val)

        return pd.DataFrame({
            "date": dates,
            "projected_passengers": predictions
        })

    @staticmethod
    def evaluate_future_demand(
        station: str = "All Stations",
        route: str = "All Routes",
        start_date = None,
        end_date = None
    ) -> dict:
        """
        Analyzes passenger transaction data statistics to classify the demand level.
        Uses only imported transaction history.
        """
        active_df = PassengerService._prepare_active_dataset(PassengerService._get_active_dataset())
        if active_df.empty:
            return {
                "expected_demand_avg": 0,
                "demand_level": "LOW",
                "recommendation": "Import transit dataset to enable demand analysis."
            }

        # Overall average for this specific station/route across all dates
        df_sub_all_dates = active_df.copy()
        if station != "All Stations" and "station" in df_sub_all_dates.columns:
            df_sub_all_dates = df_sub_all_dates[df_sub_all_dates["station"] == station]
        if route != "All Routes" and "route" in df_sub_all_dates.columns:
            df_sub_all_dates = df_sub_all_dates[df_sub_all_dates["route"] == route]

        if not df_sub_all_dates.empty:
            all_dates_totals = df_sub_all_dates.groupby("date_only")["passenger_count"].sum()
            baseline_mean = all_dates_totals.mean() if not all_dates_totals.empty else 1.0
        else:
            baseline_mean = 1.0

        # Selected period average for this specific station/route
        df_selected_period = df_sub_all_dates.copy()
        if start_date is not None:
            df_selected_period = df_selected_period[df_selected_period["date_only"] >= start_date]
        if end_date is not None:
            df_selected_period = df_selected_period[df_selected_period["date_only"] <= end_date]

        if not df_selected_period.empty:
            selected_totals = df_selected_period.groupby("date_only")["passenger_count"].sum()
            current_mean = selected_totals.mean() if not selected_totals.empty else 0.0
        else:
            current_mean = 0.0

        ratio = (current_mean / baseline_mean) if baseline_mean > 0 else 1.0
        if ratio > 1.03:
            demand_level = "HIGH"
            recommendation = "Passenger demand was high during the selected reporting period based on the analyzed passenger transaction data."
        elif ratio < 0.97:
            demand_level = "LOW"
            recommendation = "Passenger demand was low during the selected reporting period based on the analyzed passenger transaction data."
        else:
            demand_level = "MEDIUM"
            recommendation = "Passenger demand was moderate during the selected reporting period based on the analyzed passenger transaction data."

        return {
            "expected_demand_avg": int(current_mean),
            "demand_level": demand_level,
            "recommendation": recommendation
        }
