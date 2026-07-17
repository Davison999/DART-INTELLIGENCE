from __future__ import annotations

import logging
from datetime import datetime, timedelta
import pandas as pd
import numpy as np

from config.settings import DEFAULT_REUSE_WINDOW_MINUTES
from backend.analytics_engine.anomaly_classifier import CardSharingClassifier

# Set up local logger
logger = logging.getLogger("DART.OperationalDetectionService")

class OperationalDetectionService:
    """Backend-only operational detection for suspicious Smart Card reuse."""

    @staticmethod
    def get_reuse_window() -> int:
        """Fetches the configurable smart card reuse window in minutes."""
        try:
            import streamlit as st
            if "app_settings" in st.session_state:
                return int(st.session_state["app_settings"].get("smart_card_reuse_window", DEFAULT_REUSE_WINDOW_MINUTES))
        except Exception:
            pass
        return DEFAULT_REUSE_WINDOW_MINUTES

    @staticmethod
    def detect_suspicious_reuse(df: pd.DataFrame, reuse_window_minutes: int | None = None) -> dict:
        if reuse_window_minutes is None:
            reuse_window_minutes = OperationalDetectionService.get_reuse_window()

        if df is None or df.empty or "card_id" not in df.columns or "passenger_id" not in df.columns:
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

        working_df = df.copy()
        if "travel_date" in working_df.columns and "travel_time" in working_df.columns:
            working_df["datetime"] = pd.to_datetime(
                working_df["travel_date"].astype(str) + " " + working_df["travel_time"].astype(str),
                errors="coerce",
            )
        else:
            working_df["datetime"] = pd.to_datetime(working_df.get("date"), errors="coerce")

        working_df = working_df.dropna(subset=["datetime"]).copy()
        # Sort by card_id and datetime to ensure sequential scans are contiguous
        working_df = working_df.sort_values(["card_id", "datetime"]).reset_index(drop=True)

        if "card_type" in working_df.columns:
            working_df = working_df[working_df["card_type"].astype(str).str.lower().str.contains("smart")].copy()

        # Instantiate Random Forest Classifier
        classifier = CardSharingClassifier()

        alerts = []
        if not working_df.empty:
            # Convert columns to lists for maximum execution speed
            card_ids = working_df["card_id"].astype(str).tolist()
            datetimes = working_df["datetime"].tolist()
            passenger_ids = working_df["passenger_id"].astype(str).tolist()
            passenger_categories = working_df["passenger_category"].astype(str).tolist() if "passenger_category" in working_df.columns else ["Adult"] * len(working_df)
            stations = working_df["station"].astype(str).tolist() if "station" in working_df.columns else ["Unknown"] * len(working_df)
            routes = working_df["route"].astype(str).tolist() if "route" in working_df.columns else ["Unknown"] * len(working_df)
            transaction_ids = working_df["transaction_id"].astype(str).tolist() if "transaction_id" in working_df.columns else [""] * len(working_df)

            n = len(working_df)
            
            # The search window covers the maximum time range to detect card-sharing groups (3, 5, 8, 10 passengers)
            search_window = max(float(reuse_window_minutes), 180.0)

            for i in range(n - 1):
                card_id = card_ids[i]
                curr_dt = datetimes[i]
                
                for j in range(i + 1, n):
                    if card_ids[j] != card_id:
                        # Different card, stop searching for this card_id
                        break
                        
                    gap_seconds = (datetimes[j] - curr_dt).total_seconds()
                    gap_minutes = gap_seconds / 60.0
                    
                    if gap_minutes > search_window:
                        # Gaps are sorted chronologically, so subsequent gaps will be larger
                        break
                        
                    # 1. Rules evaluation
                    violates_rule = gap_minutes <= reuse_window_minutes
                    different_passenger = passenger_ids[i] != passenger_ids[j]
                    different_category = passenger_categories[i] != passenger_categories[j]
                    different_station = stations[i] != stations[j]
                    different_route = routes[i] != routes[j]
                    
                    # Impossible travel time: different station or route within 15 minutes
                    impossible_station = different_station and (gap_minutes < 15.0)
                    impossible_route = different_route and (gap_minutes < 15.0)
                    
                    # 2. Predict ML Probability
                    prob = classifier.predict_probability(
                        time_gap_minutes=gap_minutes,
                        dt=datetimes[j],
                        station=stations[j],
                        route=routes[j]
                    )
                    
                    # Risk Assessment
                    if prob >= 0.9:
                        pred_label = "High Risk"
                        conf_level = "Very High"
                    elif prob >= 0.7:
                        pred_label = "Probable Non-Cardholder"
                        conf_level = "High"
                    elif prob >= 0.5:
                        pred_label = "Possible Card Sharing"
                        conf_level = "Medium"
                    else:
                        pred_label = "Normal Usage"
                        conf_level = "Low"
                        
                    ml_violated = prob >= 0.5
                    
                    # suspicious criteria combination
                    is_suspicious = (
                        violates_rule or
                        different_passenger or
                        different_category or
                        impossible_station or
                        impossible_route or
                        ml_violated
                    )
                    
                    if is_suspicious:
                        station_name = stations[j]
                        violation_desc = "critical time reuse violation" if violates_rule else "suspicious pattern match"
                        if pred_label == "High Risk":
                            rec_action = f"High Risk: Dispatch patrol to {station_name} immediately for passenger inspection due to {violation_desc}."
                        elif pred_label == "Probable Non-Cardholder":
                            rec_action = f"Probable Sharing: Verify card ownership at {station_name} gates for this {violation_desc}."
                        elif pred_label == "Possible Card Sharing":
                            rec_action = f"Possible Sharing: Monitor tap logs at {station_name} for further {violation_desc}."
                        else:
                            rec_action = f"Normal Activity: Standard log review at {station_name}."

                        # Format time interval string
                        m = int(gap_seconds // 60)
                        s = int(gap_seconds % 60)
                        interval_str = f"{m} min {s} sec" if m > 0 else f"{s} sec"

                        alerts.append({
                            "transaction_id": transaction_ids[j],
                            "card_id": card_id,
                            "passenger_id": passenger_ids[j] if passenger_ids[j] else (passenger_ids[i] if passenger_ids[i] else f"PA-{card_id[-4:]}"),
                            "station": stations[j],
                            "route": routes[j],
                            "first_seen": curr_dt,
                            "second_seen": datetimes[j],
                            "time_gap_minutes": gap_minutes,
                            "time_interval": interval_str,
                            "prediction": pred_label,
                            "confidence": conf_level,
                            "recommended_action": rec_action,
                            "status": "Pending Review",
                            "notes": "",
                            "needs_review": True,
                            "probability": float(prob)
                        })

        alerts_df = pd.DataFrame(alerts)
        if not alerts_df.empty:
            alerts_df = alerts_df.sort_values(["first_seen", "card_id"]).reset_index(drop=True)

        # Audit Trail System Logging
        logger.info(f"Passenger dataset processed. Random Forest predictions completed. {len(alerts_df)} suspected card-sharing cases detected.")

        # Recalculate normal_transactions independently by counting non-flagged transactions
        flagged_txn_ids = set()
        for alert in alerts:
            if "transaction_id" in alert and alert["transaction_id"]:
                flagged_txn_ids.add(alert["transaction_id"])

        if not working_df.empty and "transaction_id" in working_df.columns:
            normal_transactions = int((~working_df["transaction_id"].isin(flagged_txn_ids)).sum())
        else:
            normal_transactions = int(len(working_df) - len(alerts_df))

        summary = {
            "suspicious_cases": int(len(alerts_df)),
            "review_required": int(len(alerts_df)),
            "normal_transactions": normal_transactions,
            "affected_stations": sorted({row["station"] for _, row in alerts_df.iterrows()}) if not alerts_df.empty else [],
            "recommended_actions": [
                "Escalate repeated Smart Card activity for review.",
                "Confirm cardholder identity at the affected station.",
            ],
        }
        return {"summary": summary, "alerts": alerts_df}

    @staticmethod
    def get_operational_alerts(df: pd.DataFrame) -> dict:
        return OperationalDetectionService.detect_suspicious_reuse(df)
