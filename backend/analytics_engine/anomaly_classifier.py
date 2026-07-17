"""
Card Sharing Anomaly Classifier (Backend Only)
Loads a pre-trained Random Forest Classifier to estimate card-sharing probability.
"""
import os
import joblib
import logging
import pandas as pd
import numpy as np

# Set up local logger
logger = logging.getLogger("DART.AnomalyClassifier")

# Static mappings for encoding categorical values consistently
STATION_MAP = {
    "kimara": 0,
    "kivukoni": 1,
    "ubungo": 2,
    "morocco": 3,
    "gerezani": 4,
    "unknown": 5
}

ROUTE_MAP = {
    "route 1 (kimara - kivukoni)": 0,
    "route 2 (kimara - gerezani)": 1,
    "route 3 (morocco - kivukoni)": 2,
    "unknown": 3
}

class CardSharingClassifier:
    MODEL_DIR = os.path.join(os.path.dirname(__file__), "weights")
    MODEL_PATH = os.path.join(MODEL_DIR, "card_sharing_rf.joblib")

    def __init__(self):
        self.model = None
        self._ensure_model_exists()
        self._load_model()

    def _ensure_model_exists(self):
        """Trains a baseline classifier and serializes it if not present on disk."""
        if os.path.exists(self.MODEL_PATH):
            return

        logger.info("Trained model weights not found. Generating baseline weights...")
        os.makedirs(self.MODEL_DIR, exist_ok=True)

        # Generate synthetic training data
        np.random.seed(42)
        n_samples = 500

        # Features
        time_gaps = np.random.exponential(scale=10, size=n_samples) # minutes
        hours = np.random.randint(0, 24, size=n_samples)
        days = np.random.randint(0, 7, size=n_samples)
        weekends = (days >= 5).astype(int)
        stations = np.random.randint(0, 6, size=n_samples)
        routes = np.random.randint(0, 4, size=n_samples)

        # Label: true suspicious behavior if time gap is short (<= 5)
        # Adding some noise to make the classifier learn patterns
        labels = []
        for i in range(n_samples):
            # Base probability is high for short intervals
            p = 0.85 if time_gaps[i] <= 5.0 else 0.05
            # Heavy peak hour correlation
            if 7 <= hours[i] <= 9 or 17 <= hours[i] <= 19:
                p += 0.1
            # Weekend reduction
            if weekends[i] == 1:
                p -= 0.05
            
            p = np.clip(p, 0.0, 1.0)
            labels.append(int(np.random.choice([0, 1], p=[1-p, p])))

        X = pd.DataFrame({
            "time_gap_minutes": time_gaps,
            "hour": hours,
            "day_of_week": days,
            "is_weekend": weekends,
            "station_encoded": stations,
            "route_encoded": routes
        })
        y = np.array(labels)

        try:
            from sklearn.ensemble import RandomForestClassifier
            model = RandomForestClassifier(n_estimators=50, max_depth=5, random_state=42)
            model.fit(X, y)
            joblib.dump(model, self.MODEL_PATH)
            logger.info(f"Successfully serialized baseline Random Forest model to: {self.MODEL_PATH}")
        except Exception as e:
            logger.error(f"Failed to train baseline Random Forest model: {e}")

    def _load_model(self):
        """Loads serialized model weights from disk."""
        try:
            if os.path.exists(self.MODEL_PATH):
                self.model = joblib.load(self.MODEL_PATH)
                logger.info("Successfully loaded Random Forest classifier.")
            else:
                logger.warning("No model weights file available. Inference will fall back to baseline heuristic.")
        except Exception as e:
            logger.error(f"Error loading model from {self.MODEL_PATH}: {e}")
            self.model = None

    def preprocess_record(self, time_gap_minutes: float, dt: pd.Timestamp, station: str, route: str) -> np.ndarray:
        """Converts raw features into model-compatible numerical array."""
        hour = dt.hour if not pd.isna(dt) else 12
        day_of_week = dt.dayofweek if not pd.isna(dt) else 0
        is_weekend = int(day_of_week >= 5)

        # Normalize/clean station and route names for mapping
        st_clean = str(station).strip().lower()
        rt_clean = str(route).strip().lower()

        station_encoded = STATION_MAP.get(st_clean, STATION_MAP["unknown"])
        route_encoded = ROUTE_MAP.get(rt_clean, ROUTE_MAP["unknown"])

        features = [
            time_gap_minutes,
            hour,
            day_of_week,
            is_weekend,
            station_encoded,
            route_encoded
        ]
        return np.array([features])

    def predict_probability(self, time_gap_minutes: float, dt: pd.Timestamp, station: str, route: str) -> float:
        """Predicts the probability (0.0 to 1.0) of card sharing for a transaction."""
        if self.model is None:
            # Baseline mathematical fallback if sklearn/weights fail
            if time_gap_minutes <= 0.0:
                return 0.0
            return float(np.clip(1.0 - (time_gap_minutes / 10.0), 0.0, 0.95))

        features = self.preprocess_record(time_gap_minutes, dt, station, route)
        try:
            # Get class 1 probability
            prob = self.model.predict_proba(features)[0][1]
            return float(prob)
        except Exception as e:
            logger.error(f"Error during classifier inference: {e}")
            # Heuristic fallback
            return float(np.clip(1.0 - (time_gap_minutes / 10.0), 0.0, 0.95))
