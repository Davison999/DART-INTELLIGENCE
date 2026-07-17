"""
Analytics Engine Model Definitions
"""
from typing import Dict, Any

class ModelDefinitions:
    """
    Centralized dictionary of model hyper-parameters and feature groups.
    Ensures analytics pipelines behave consistently across environments.
    """
    
    # Passenger Demand Forecast Configurations
    PASSENGER_DEMAND_FORECAST: Dict[str, Any] = {
        "model_type": "RandomForestRegressor",
        "parameters": {
            "n_estimators": 100,
            "max_depth": 10,
            "min_samples_split": 5,
            "random_state": 42
        },
        "features": [
            "day_of_week",
            "month",
            "is_weekend",
            "historical_average_7d",
            "weather_precipitation"
        ],
        "target": "passenger_count"
    }

    # Revenue Projection Model Configurations
    REVENUE_TREND: Dict[str, Any] = {
        "model_type": "LinearRegression",
        "parameters": {
            "fit_intercept": True
        },
        "features": [
            "projected_passengers",
            "average_fare_rate",
            "holiday_index"
        ],
        "target": "fare_revenue"
    }
