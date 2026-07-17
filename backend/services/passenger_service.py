"""
Passenger Analytics Service
"""
import pandas as pd
from datetime import datetime, timedelta

from backend.services.operational_detection_service import OperationalDetectionService
from config.constants import SYSTEM_CAPACITY_THRESHOLD


class PassengerService:
    @staticmethod
    def _get_active_dataset() -> pd.DataFrame:
        try:
            import streamlit as st
            active_df = st.session_state.get("active_passenger_df")
        except Exception:
            active_df = None
        if isinstance(active_df, pd.DataFrame) and not active_df.empty:
            return active_df.copy()
        
        # Fallback to persistent storage
        try:
            from backend.services.dataset_service import DatasetService
            active_df = DatasetService.get_active_df()
            if isinstance(active_df, pd.DataFrame) and not active_df.empty:
                try:
                    import streamlit as st
                    st.session_state["active_passenger_df"] = active_df
                    st.session_state["data_imported"] = True
                except Exception:
                    pass
                return active_df.copy()
        except Exception:
            pass
        return pd.DataFrame()

    @staticmethod
    def _prepare_active_dataset(active_df: pd.DataFrame) -> pd.DataFrame:
        if active_df.empty:
            return pd.DataFrame()

        df = active_df.copy()
        
        # Normalize columns based on synonyms
        column_synonyms = {
            "route": ["route", "route_name", "line", "corridor", "route_id"],
            "station": ["station", "station_name", "terminal", "bus_station", "boarding_station"],
            "passenger_count": ["passenger_count", "passengers", "volume", "count"],
            "transaction_id": ["transaction_id", "trans_id", "id", "ticket_id"],
            "travel_date": ["travel_date", "date", "date_only", "day"],
            "travel_time": ["travel_time", "time", "hour_minute"],
            "card_type": ["card_type", "ticket_type", "payment_method", "card_share_type"],
            "passenger_category": ["passenger_category", "category", "demographic", "passenger_type"],
            "fare_amount": ["fare_amount", "fare", "amount", "price"]
        }
        
        rename_map = {}
        for target, synonyms in column_synonyms.items():
            if target not in df.columns:
                for syn in synonyms:
                    if syn in df.columns:
                        rename_map[syn] = target
                        break
        if rename_map:
            df = df.rename(columns=rename_map)

        # Fallback if passenger_count is missing but transaction_id is present
        if "passenger_count" not in df.columns and "transaction_id" in df.columns:
            df["passenger_count"] = 1

        # Check for mandatory fields: travel_date and passenger_count
        if "travel_date" not in df.columns or "passenger_count" not in df.columns:
            return pd.DataFrame()

        df["date_only"] = pd.to_datetime(df["travel_date"], errors="coerce").dt.date
        df["passenger_count"] = pd.to_numeric(df["passenger_count"], errors="coerce").fillna(0)

        if "card_share" in df.columns:
            df["card_share"] = pd.to_numeric(df["card_share"], errors="coerce").fillna(1.0)
            df.loc[df["card_share"] > 1, "card_share"] = df.loc[df["card_share"] > 1, "card_share"] / 100.0
        elif "card_type" in df.columns:
            card_text = df["card_type"].astype(str).str.strip().str.lower()
            df["card_share"] = card_text.apply(
                lambda value: 1.0 if "smart" in value or "card" in value and "single" not in value else 0.0
            )
        else:
            df["card_share"] = 1.0

        if "fare_amount" in df.columns:
            df["fare_amount"] = pd.to_numeric(df["fare_amount"], errors="coerce").fillna(0)

        return df.dropna(subset=["date_only"])

    @staticmethod
    def _filter_active_dataset(
        start_date=None,
        end_date=None,
        station: str = "All Stations",
        route: str = "All Routes",
        card_type: str = "All Card Types",
        passenger_category: str = "All Categories",
        travel_period: str = "All Periods"
    ) -> pd.DataFrame:
        df = PassengerService._prepare_active_dataset(PassengerService._get_active_dataset())
        if df.empty:
            return pd.DataFrame()

        # 1. Date filter
        mask = pd.Series(True, index=df.index)
        if start_date is not None:
            mask &= (df["date_only"] >= start_date)
        if end_date is not None:
            mask &= (df["date_only"] <= end_date)
            
        # 2. Station filter
        if station != "All Stations" and "station" in df.columns:
            mask &= (df["station"] == station)
            
        # 3. Route filter
        if route != "All Routes" and "route" in df.columns:
            mask &= (df["route"] == route)
            
        # 4. Card type filter
        if card_type != "All Card Types" and "card_type" in df.columns:
            mask &= (df["card_type"] == card_type)
            
        # 5. Passenger category filter
        if passenger_category != "All Categories" and "passenger_category" in df.columns:
            mask &= (df["passenger_category"] == passenger_category)
            
        # 6. Travel period filter
        if travel_period != "All Periods" and "travel_time" in df.columns:
            # Parse hour
            df["hour"] = pd.to_datetime(df["travel_time"].astype(str), format="%H:%M", errors="coerce").dt.hour
            null_hours = df["hour"].isnull()
            if null_hours.any():
                df.loc[null_hours, "hour"] = pd.to_datetime(df.loc[null_hours, "travel_time"].astype(str), format="%H:%M:%S", errors="coerce").dt.hour
            
            null_hours = df["hour"].isnull()
            if null_hours.any():
                df.loc[null_hours, "hour"] = pd.to_datetime(df.loc[null_hours, "travel_time"].astype(str), errors="coerce").dt.hour
                
            if travel_period == "Morning Peak":
                mask &= df["hour"].between(7, 9)
            elif travel_period == "Mid-Day":
                mask &= df["hour"].between(10, 16)
            elif travel_period == "Evening Peak":
                mask &= df["hour"].between(17, 19)
            elif travel_period == "Night Peak":
                mask &= (df["hour"] < 7) | (df["hour"] > 19)
                
        return df[mask].copy()

    @staticmethod
    def get_active_date_bounds():
        df = PassengerService._prepare_active_dataset(PassengerService._get_active_dataset())
        if df.empty:
            return None
        return df["date_only"].min(), df["date_only"].max()

    @staticmethod
    def get_operational_detection(active_df: pd.DataFrame | None = None) -> dict:
        source_df = active_df if isinstance(active_df, pd.DataFrame) else PassengerService._get_active_dataset()
        prepared_df = PassengerService._prepare_active_dataset(source_df)
        if prepared_df.empty:
            return {
                "summary": {
                    "suspicious_cases": 0,
                    "review_required": 0,
                    "normal_transactions": 0,
                    "affected_stations": [],
                    "recommended_actions": [],
                },
                "alerts": pd.DataFrame(columns=[
                    "transaction_id",
                    "card_id",
                    "passenger_id",
                    "station",
                    "route",
                    "first_seen",
                    "second_seen",
                    "time_gap_minutes",
                    "time_interval",
                    "prediction",
                    "confidence",
                    "recommended_action",
                    "status",
                    "notes",
                    "needs_review"
                ]),
            }

        if "card_id" not in prepared_df.columns or "passenger_id" not in prepared_df.columns:
            return {
                "summary": {
                    "suspicious_cases": 0,
                    "review_required": 0,
                    "normal_transactions": 0,
                    "affected_stations": [],
                    "recommended_actions": [],
                },
                "alerts": pd.DataFrame(columns=[
                    "transaction_id",
                    "card_id",
                    "passenger_id",
                    "station",
                    "route",
                    "first_seen",
                    "second_seen",
                    "time_gap_minutes",
                    "time_interval",
                    "prediction",
                    "confidence",
                    "recommended_action",
                    "status",
                    "notes",
                    "needs_review"
                ]),
            }

        return OperationalDetectionService.detect_suspicious_reuse(prepared_df)

    @staticmethod
    def get_passenger_flow(
        start_date, 
        end_date, 
        station: str = "All Stations",
        route: str = "All Routes",
        card_type: str = "All Card Types",
        passenger_category: str = "All Categories",
        travel_period: str = "All Periods"
    ) -> pd.DataFrame:
        """
        Retrieves aggregated daily passenger volumes based on date and operational filters.
        """
        days = (end_date - start_date).days + 1
        date_list = [start_date + timedelta(days=x) for x in range(days)]
        
        filtered = PassengerService._filter_active_dataset(
            start_date=start_date,
            end_date=end_date,
            station=station,
            route=route,
            card_type=card_type,
            passenger_category=passenger_category,
            travel_period=travel_period
        )
        
        # Create complete base list of dates
        base_df = pd.DataFrame({"date": date_list})
        
        if not filtered.empty:
            # Apply card type filtering directly to values if filtered by type
            if card_type == "Smart Card":
                filtered["card_share_weighted"] = 1.0
            elif card_type == "Single-Ride QR":
                filtered["card_share_weighted"] = 0.0
            else:
                filtered["card_share_weighted"] = filtered["card_share"]
                
            # Group by date and count transactions / sum passenger_count as fallback
            if "transaction_id" in filtered.columns:
                daily_agg = filtered.groupby("date_only").agg({
                    "transaction_id": "count",
                    "card_share_weighted": "sum"
                }).reset_index()
                daily_agg = daily_agg.rename(columns={"transaction_id": "passenger_count"})
            else:
                daily_agg = filtered.groupby("date_only").agg({
                    "passenger_count": "sum",
                    "card_share_weighted": "sum"
                }).reset_index()
                
            # Merge base dates with actual values
            merged = pd.merge(base_df, daily_agg, left_on="date", right_on="date_only", how="left").fillna(0)
            
            passenger_counts = []
            card_shares = []
            capacity_ratios = []
            
            for idx, row in merged.iterrows():
                val = int(row["passenger_count"])
                passenger_counts.append(val)
                
                # Smart card shares
                if card_type == "Smart Card":
                    card_shares.append(1.0)
                elif card_type == "Single-Ride QR":
                    card_shares.append(0.0)
                else:
                    weighted_sum = row["card_share_weighted"]
                    card_shares.append(weighted_sum / val if val > 0 else 1.0)
                    
                # Capacity utilization
                capacity_ratios.append(min(0.98, val / float(SYSTEM_CAPACITY_THRESHOLD)) if val > 0 else 0.0)
        else:
            passenger_counts = [0] * len(date_list)
            capacity_ratios = [0.0] * len(date_list)
            card_shares = [1.0 if card_type == "Smart Card" else (0.0 if card_type == "Single-Ride QR" else 1.0)] * len(date_list)
            
        return pd.DataFrame({
            "date": date_list,
            "passenger_count": passenger_counts,
            "capacity_utilization": capacity_ratios,
            "card_share": card_shares
        })

    @staticmethod
    def get_peak_hours(
        station: str = "All Stations", 
        route: str = "All Routes", 
        passenger_category: str = "All Categories", 
        travel_period: str = "All Periods"
    ) -> pd.DataFrame:
        """
        Retrieves hourly average traffic counts based on filters.
        """
        hours = list(range(24))
        filtered = PassengerService._filter_active_dataset(
            station=station,
            route=route,
            passenger_category=passenger_category,
            travel_period=travel_period
        )
        if filtered.empty:
            return pd.DataFrame({
                "hour": hours,
                "average_passengers": [0] * 24
            })
            
        # Parse hour if not already present
        if "hour" not in filtered.columns:
            filtered["hour"] = pd.to_datetime(filtered["travel_time"].astype(str), format="%H:%M", errors="coerce").dt.hour
            null_hours = filtered["hour"].isnull()
            if null_hours.any():
                filtered.loc[null_hours, "hour"] = pd.to_datetime(filtered.loc[null_hours, "travel_time"].astype(str), format="%H:%M:%S", errors="coerce").dt.hour
            
            null_hours = filtered["hour"].isnull()
            if null_hours.any():
                filtered.loc[null_hours, "hour"] = pd.to_datetime(filtered.loc[null_hours, "travel_time"].astype(str), errors="coerce").dt.hour

        filtered = filtered.dropna(subset=["hour"])
        
        if "transaction_id" in filtered.columns:
            hourly_grouped = filtered.groupby("hour")["transaction_id"].count().to_dict()
        else:
            hourly_grouped = filtered.groupby("hour")["passenger_count"].sum().to_dict()
            
        counts = [int(hourly_grouped.get(h, 0)) for h in hours]
        
        return pd.DataFrame({
            "hour": hours,
            "average_passengers": counts
        })

    @staticmethod
    def get_route_utilization(
        station: str = "All Stations", 
        route: str = "All Routes",
        passenger_category: str = "All Categories", 
        travel_period: str = "All Periods"
    ) -> pd.DataFrame:
        """
        Retrieves passenger splits across DART operational routes.
        """
        filtered = PassengerService._filter_active_dataset(
            station=station,
            route=route,
            passenger_category=passenger_category,
            travel_period=travel_period
        )
        if filtered.empty:
            return pd.DataFrame({
                "route": ["Route 1 (Kimara - Kivukoni)", "Route 2 (Kimara - Gerezani)", "Route 3 (Morocco - Kivukoni)"],
                "passenger_count": [0, 0, 0]
            })
            
        if "transaction_id" in filtered.columns:
            route_grouped = filtered.groupby("route")["transaction_id"].count().reset_index()
            route_grouped = route_grouped.rename(columns={"transaction_id": "passenger_count"})
        else:
            route_grouped = filtered.groupby("route")["passenger_count"].sum().reset_index()
            
        return route_grouped.sort_values("passenger_count", ascending=False)

    @staticmethod
    def get_category_distribution(
        start_date, 
        end_date, 
        station: str = "All Stations",
        route: str = "All Routes",
        card_type: str = "All Card Types",
        passenger_category: str = "All Categories",
        travel_period: str = "All Periods"
    ) -> pd.DataFrame:
        """
        Returns dynamic passenger category distribution. Only outputs categories that exist.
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
        if filtered.empty or "passenger_category" not in filtered.columns:
            return pd.DataFrame(columns=["category", "count"])
            
        if "transaction_id" in filtered.columns:
            cat_grouped = filtered.groupby("passenger_category")["transaction_id"].count().reset_index()
            cat_grouped = cat_grouped.rename(columns={"passenger_category": "category", "transaction_id": "count"})
        else:
            cat_grouped = filtered.groupby("passenger_category")["passenger_count"].sum().reset_index()
            cat_grouped = cat_grouped.rename(columns={"passenger_category": "category", "passenger_count": "count"})
            
        cat_grouped["count"] = cat_grouped["count"].astype(int)
        return cat_grouped.sort_values("count", ascending=False)

    @staticmethod
    def get_weekly_distribution(
        start_date, 
        end_date, 
        station: str = "All Stations",
        route: str = "All Routes",
        card_type: str = "All Card Types",
        passenger_category: str = "All Categories",
        travel_period: str = "All Periods"
    ) -> pd.DataFrame:
        """
        Aggregates boardings by day of week.
        """
        df = PassengerService.get_passenger_flow(
            start_date=start_date,
            end_date=end_date,
            station=station,
            route=route,
            card_type=card_type,
            passenger_category=passenger_category,
            travel_period=travel_period
        )
        day_names = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
        counts = [0] * 7
        for _, row in df.iterrows():
            day_idx = row["date"].weekday()
            counts[day_idx] += row["passenger_count"]
            
        return pd.DataFrame({
            "day": day_names,
            "passenger_count": counts
        })

    @staticmethod
    def get_travel_periods(
        start_date, 
        end_date, 
        station: str = "All Stations",
        route: str = "All Routes",
        card_type: str = "All Card Types",
        passenger_category: str = "All Categories",
        travel_period: str = "All Periods"
    ) -> pd.DataFrame:
        """
        Aggregates boardings by standard travel periods.
        """
        periods = ["Morning Peak", "Mid-Day", "Evening Peak", "Night Peak"]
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
            return pd.DataFrame({
                "period": periods,
                "passenger_count": [0] * 4
            })
            
        # Classify hour if not already present
        if "hour" not in filtered.columns:
            filtered["hour"] = pd.to_datetime(filtered["travel_time"].astype(str), format="%H:%M", errors="coerce").dt.hour
            null_hours = filtered["hour"].isnull()
            if null_hours.any():
                filtered.loc[null_hours, "hour"] = pd.to_datetime(filtered.loc[null_hours, "travel_time"].astype(str), format="%H:%M:%S", errors="coerce").dt.hour
            
            null_hours = filtered["hour"].isnull()
            if null_hours.any():
                filtered.loc[null_hours, "hour"] = pd.to_datetime(filtered.loc[null_hours, "travel_time"].astype(str), errors="coerce").dt.hour
                
        filtered = filtered.dropna(subset=["hour"])
        
        def classify_period(h):
            if 7 <= h <= 9: return "Morning Peak"
            elif 10 <= h <= 16: return "Mid-Day"
            elif 17 <= h <= 19: return "Evening Peak"
            else: return "Night Peak"
            
        filtered["period"] = filtered["hour"].apply(classify_period)
        
        if "transaction_id" in filtered.columns:
            period_grouped = filtered.groupby("period")["transaction_id"].count().to_dict()
        else:
            period_grouped = filtered.groupby("period")["passenger_count"].sum().to_dict()
            
        counts = [int(period_grouped.get(p, 0)) for p in periods]
        
        # If travel_period is specified, set others to 0
        if travel_period in periods:
            idx = periods.index(travel_period)
            target_val = counts[idx]
            counts = [0] * 4
            counts[idx] = target_val
            
        return pd.DataFrame({
            "period": periods,
            "passenger_count": counts
        })

    @staticmethod
    def get_station_activity_levels(
        start_date, 
        end_date,
        route: str = "All Routes",
        card_type: str = "All Card Types",
        passenger_category: str = "All Categories",
        travel_period: str = "All Periods"
    ) -> dict:
        """
        Computes the daily average passenger boardings and color codes for each station node.
        Colors: Red (>75% of max), Yellow (35%-75% of max), Green (<35% of max).
        """
        active_df = PassengerService._prepare_active_dataset(PassengerService._get_active_dataset())
        if active_df.empty or "station" not in active_df.columns:
            return {}
            
        # Discover station names dynamically from the active dataset
        stations = sorted(active_df["station"].dropna().unique().tolist())
        
        station_averages = {}
        for s in stations:
            df = PassengerService.get_passenger_flow(
                start_date, end_date, s, route, card_type, passenger_category, travel_period
            )
            daily_avg = df["passenger_count"].mean() if not df.empty else 0
            station_averages[s] = daily_avg
            
        max_avg = max(station_averages.values()) if station_averages and max(station_averages.values()) > 0 else 1.0
        
        levels = {}
        for s, daily_avg in station_averages.items():
            ratio = daily_avg / max_avg
            if ratio > 0.75:
                color = "#EF4444" # Red
                label = "High"
            elif ratio > 0.35:
                color = "#F59E0B" # Yellow
                label = "Moderate"
            else:
                color = "#10B981" # Green
                label = "Low"
                
            levels[s] = {
                "daily_avg": int(daily_avg),
                "color": color,
                "label": label
            }
        return levels
