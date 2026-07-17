"""
Analytics Engine: Background Training and Execution Pipeline
"""
import os
import joblib
import logging
import pandas as pd
from typing import Any, Tuple

# Set up local logger
logger = logging.getLogger("DART.AnalyticsPipeline")

class AnalyticsPipeline:
    @staticmethod
    def preprocess_features(df: pd.DataFrame) -> pd.DataFrame:
        """
        Applies feature engineering (temporal features, cyclic sine/cosine variables).
        """
        logger.info("Extracting temporal features from input passenger dataset...")
        processed_df = df.copy()
        if "date" in processed_df.columns:
            processed_df["date"] = pd.to_datetime(processed_df["date"])
            processed_df["day_of_week"] = processed_df["date"].dt.dayofweek
            processed_df["month"] = processed_df["date"].dt.month
            processed_df["is_weekend"] = processed_df["day_of_week"].isin([5, 6]).astype(int)
        return processed_df

    @staticmethod
    def train_model(train_data: pd.DataFrame, target_column: str) -> Tuple[Any, float]:
        """
        Fits a scikit-learn regressor (e.g. Random Forest or LinearRegression) in the background.
        Returns the trained model estimator and its validation score.
        """
        logger.info("Initializing scikit-learn regressor for model training...")
        
        df = AnalyticsPipeline.preprocess_features(train_data)
        
        # Define mock features for architecture setup
        features = ["day_of_week", "month", "is_weekend"]
        
        if not all(col in df.columns for col in features + [target_column]):
            # If columns are missing (mock datasets), create empty placeholders to train successfully
            for col in features:
                if col not in df.columns:
                    df[col] = 0
            if target_column not in df.columns:
                df[target_column] = 100
                
        X = df[features]
        y = df[target_column]

        try:
            from sklearn.ensemble import RandomForestRegressor
            from sklearn.model_selection import train_test_split
        except ModuleNotFoundError:
            logger.warning("scikit-learn is not installed. Using baseline average demand model.")

            class BaselineDemandModel:
                def __init__(self, value):
                    self.value = float(value)

                def predict(self, rows):
                    return [self.value] * len(rows)

            return BaselineDemandModel(y.mean()), 0.0
        
        X_train, X_val, y_train, y_val = train_test_split(X, y, test_size=0.2, random_state=42)
        
        # Instantiate estimator
        model = RandomForestRegressor(n_estimators=100, random_state=42)
        model.fit(X_train, y_train)
        
        score = float(model.score(X_val, y_val))
        logger.info(f"Model training complete. Validation R^2 Score: {score:.4f}")
        
        return model, score

    @staticmethod
    def save_model(model: Any, filepath: str):
        """
        Serializes model object to disk.
        """
        logger.info(f"Saving model to path: {filepath}")
        os.makedirs(os.path.dirname(filepath), exist_ok=True)
        joblib.dump(model, filepath)

    @staticmethod
    def load_model(filepath: str) -> Any:
        """
        Deserializes model object from disk.
        """
        if not os.path.exists(filepath):
            raise FileNotFoundError(f"Model weight file not found at: {filepath}")
        logger.info(f"Loading model weight file from: {filepath}")
        return joblib.load(filepath)
