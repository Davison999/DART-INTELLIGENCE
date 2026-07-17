"""
Station Metrics Service
"""
import pandas as pd
from backend.services.passenger_service import PassengerService

class StationService:
    @staticmethod
    def get_station_directory() -> pd.DataFrame:
        """
        Retrieves complete metadata list of all active Dar es Salaam BRT stations.
        """
        return pd.DataFrame([
            {"station_id": 201, "name": "Kimara", "line": "Blue Line", "zone": 1, "status": "Active"},
            {"station_id": 202, "name": "Kivukoni", "line": "Blue Line", "zone": 1, "status": "Active"},
            {"station_id": 203, "name": "Ubungo", "line": "Red Line", "zone": 2, "status": "Active"},
            {"station_id": 204, "name": "Morocco", "line": "Gold Express", "zone": 3, "status": "Active"},
            {"station_id": 205, "name": "Gerezani", "line": "Red Line", "zone": 1, "status": "Active"}
        ])

    @staticmethod
    def get_busy_stations(
        limit: int = 5,
        start_date=None,
        end_date=None,
        station: str = "All Stations",
        route: str = "All Routes",
        card_type: str = "All Card Types",
        passenger_category: str = "All Categories",
        travel_period: str = "All Periods"
    ) -> pd.DataFrame:
        """
        Retrieves station sorting based on passenger density metrics.
        """
        filtered_df = PassengerService._filter_active_dataset(
            start_date=start_date,
            end_date=end_date,
            station=station,
            route=route,
            card_type=card_type,
            passenger_category=passenger_category,
            travel_period=travel_period
        )
        if not filtered_df.empty and "station" in filtered_df.columns:
            if "transaction_id" in filtered_df.columns:
                station_df = filtered_df.groupby("station")["transaction_id"].count().reset_index()
                station_df = station_df.rename(columns={"transaction_id": "total_boardings"})
            else:
                station_df = filtered_df.groupby("station")["passenger_count"].sum().reset_index()
                station_df = station_df.rename(columns={"passenger_count": "total_boardings"})
                
            station_df["total_boardings"] = station_df["total_boardings"].astype(int)
            max_value = station_df["total_boardings"].max() if not station_df.empty else 0
            
            def classify_station(val):
                if not max_value or val == 0:
                    return "Low"
                ratio = val / max_value
                if ratio >= 0.90:
                    return "Critical"
                elif ratio >= 0.65:
                    return "High"
                elif ratio >= 0.35:
                    return "Moderate"
                else:
                    return "Low"
                    
            station_df["status"] = station_df["total_boardings"].apply(classify_station)
            return station_df.sort_values("total_boardings", ascending=False).head(limit)

        # No active dataset or empty: return empty DataFrame
        return pd.DataFrame(columns=["station", "total_boardings", "status"])
