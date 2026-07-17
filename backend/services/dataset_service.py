"""
Persistent Dataset Service for DART Intelligence
"""
import os
import json
import datetime
from pathlib import Path
import pandas as pd
import streamlit as st

WORKSPACE_ROOT = Path(__file__).resolve().parent.parent.parent
DATASETS_DIR = WORKSPACE_ROOT / "data" / "datasets"
REGISTRY_FILE = DATASETS_DIR / "registry.json"

class DatasetService:
    @staticmethod
    def _ensure_dir():
        """
        Guarantees that the local persistent data directory exists.
        """
        DATASETS_DIR.mkdir(parents=True, exist_ok=True)

    @staticmethod
    def _load_registry() -> list:
        """
        Loads the datasets registry file. Returns an empty list if it doesn't exist or is corrupted.
        """
        DatasetService._ensure_dir()
        if not REGISTRY_FILE.exists():
            return []
        try:
            with open(REGISTRY_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return []

    @staticmethod
    def _save_registry(data: list):
        """
        Saves the registry data to the registry.json file.
        """
        DatasetService._ensure_dir()
        try:
            with open(REGISTRY_FILE, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=4)
        except Exception as e:
            import logging
            logging.getLogger("DART.DatasetService").error(f"Failed to save dataset registry: {e}")

    @staticmethod
    def generate_dataset_id(registry_data: list) -> str:
        """
        Generates an enterprise dataset ID format: DS20260709_001
        """
        today_str = datetime.datetime.now().strftime("%Y%m%d")
        prefix = f"DS{today_str}_"
        nums = []
        for item in registry_data:
            ds_id = item.get("id", "")
            if ds_id.startswith(prefix):
                try:
                    num_part = ds_id[len(prefix):]
                    nums.append(int(num_part))
                except ValueError:
                    pass
        next_num = max(nums) + 1 if nums else 1
        return f"{prefix}{next_num:03d}"

    @staticmethod
    def list_datasets() -> list:
        """
        Returns all registered datasets.
        """
        return DatasetService._load_registry()

    @staticmethod
    def get_active_dataset_metadata() -> dict:
        """
        Retrieves metadata of the currently active dataset.
        """
        registry = DatasetService._load_registry()
        for item in registry:
            if item.get("status") == "Active":
                return item
        return None

    @staticmethod
    def get_active_df() -> pd.DataFrame:
        """
        Reads the CSV file of the currently active dataset.
        """
        active_meta = DatasetService.get_active_dataset_metadata()
        if not active_meta:
            return pd.DataFrame()
        return DatasetService.get_dataset_df(active_meta["id"])

    @staticmethod
    def get_dataset_df(dataset_id: str) -> pd.DataFrame:
        """
        Reads the CSV file of a specific dataset ID.
        """
        csv_path = DATASETS_DIR / f"{dataset_id}.csv"
        if not csv_path.exists():
            return pd.DataFrame()
        try:
            return pd.read_csv(csv_path)
        except Exception:
            return pd.DataFrame()

    @staticmethod
    def activate_dataset(dataset_id: str):
        """
        Switches the active dataset metadata status and updates session state variables.
        """
        registry = DatasetService._load_registry()
        found = False
        for item in registry:
            if item.get("id") == dataset_id:
                item["status"] = "Active"
                found = True
            else:
                item["status"] = "Archived"
        
        if found:
            DatasetService._save_registry(registry)
            # Load and populate session state
            df = DatasetService.get_dataset_df(dataset_id)
            if not df.empty:
                st.session_state["active_passenger_df"] = df
                st.session_state["data_imported"] = True
                date_col = "travel_date" if "travel_date" in df.columns else "date" if "date" in df.columns else None
                if date_col:
                    imported_dates = pd.to_datetime(df[date_col], errors="coerce").dropna().dt.date
                    if not imported_dates.empty:
                        st.session_state["db_date_range"] = (imported_dates.min(), imported_dates.max())
                
                alerts_path = DATASETS_DIR / f"{dataset_id}_alerts.csv"
                from backend.services.passenger_service import PassengerService
                if not alerts_path.exists():
                    try:
                        detection_res = PassengerService.get_operational_detection(df)
                        st.session_state["operational_detection_results"] = detection_res
                        alerts_df = detection_res.get("alerts", pd.DataFrame())
                        alerts_df.to_csv(alerts_path, index=False)
                        for item in registry:
                            if item.get("id") == dataset_id:
                                item["prediction_status"] = "Completed"
                        DatasetService._save_registry(registry)
                    except Exception:
                        for item in registry:
                            if item.get("id") == dataset_id:
                                item["prediction_status"] = "Failed"
                        DatasetService._save_registry(registry)
                else:
                    try:
                        alerts_df = pd.read_csv(alerts_path)
                        for col in ["status", "notes"]:
                            if col in alerts_df.columns:
                                alerts_df[col] = alerts_df[col].fillna("Pending Review" if col == "status" else "").astype(str)
                            else:
                                alerts_df[col] = "Pending Review" if col == "status" else ""
                        
                        if "probability" in alerts_df.columns:
                            alerts_df["probability"] = pd.to_numeric(alerts_df["probability"], errors="coerce").fillna(0.0)
                        else:
                            alerts_df["probability"] = alerts_df.apply(
                                lambda row: 1.0 - (row["time_gap_minutes"] / 10.0) if row["prediction"] != "Normal Usage" else 0.1, axis=1
                            ).clip(0.0, 0.95)
                        
                        st.session_state["operational_detection_results"] = {
                            "alerts": alerts_df,
                            "summary": {
                                "suspicious_cases": len(alerts_df),
                                "review_required": len(alerts_df[alerts_df["status"].isin(["Pending Review", "Under Investigation"])]),
                                "normal_transactions": len(df) - len(alerts_df),
                                "affected_stations": sorted(alerts_df["station"].dropna().unique().tolist()) if not alerts_df.empty else [],
                                "recommended_actions": [
                                    "Escalate repeated Smart Card activity for review.",
                                    "Confirm cardholder identity at the affected station.",
                                ]
                            }
                        }
                    except Exception:
                        pass
            else:
                st.session_state["active_passenger_df"] = None
                st.session_state["data_imported"] = False
                st.session_state.pop("operational_detection_results", None)
                st.session_state.pop("db_date_range", None)

    @staticmethod
    def add_dataset(name: str, df: pd.DataFrame, imported_by: str, import_option: str) -> str:
        """
        Registers a new dataset.
        Options:
            'Replace Active': archives/deletes current active dataset and activates the new one
            'Archive & Activate': archives current active dataset and activates the new one
        """
        registry = DatasetService._load_registry()
        dataset_id = DatasetService.generate_dataset_id(registry)
        
        # Save dataframe as CSV file
        csv_path = DATASETS_DIR / f"{dataset_id}.csv"
        DatasetService._ensure_dir()
        df.to_csv(csv_path, index=False)

        # Handle import options
        if import_option == "Replace Active":
            # Delete old active dataset files
            active_items = [item for item in registry if item.get("status") == "Active"]
            for active_item in active_items:
                old_csv = DATASETS_DIR / f"{active_item['id']}.csv"
                if old_csv.exists():
                    try:
                        os.remove(old_csv)
                    except Exception:
                        pass
            # Remove them from registry
            registry = [item for item in registry if item.get("status") != "Active"]
        else:
            # Change existing Active status to Archived
            for item in registry:
                if item.get("status") == "Active":
                    item["status"] = "Archived"

        # Create new entry
        new_entry = {
            "id": dataset_id,
            "name": name,
            "import_date": datetime.datetime.now().strftime("%d %B %Y, %H:%M"),
            "imported_by": imported_by,
            "record_count": len(df),
            "status": "Active",
            "prediction_status": "Pending"
        }
        registry.insert(0, new_entry)
        DatasetService._save_registry(registry)

        # Run predictions in session state
        st.session_state["active_passenger_df"] = df
        st.session_state["data_imported"] = True
        date_col = "travel_date" if "travel_date" in df.columns else "date" if "date" in df.columns else None
        if date_col:
            imported_dates = pd.to_datetime(df[date_col], errors="coerce").dropna().dt.date
            if not imported_dates.empty:
                st.session_state["db_date_range"] = (imported_dates.min(), imported_dates.max())

        from backend.services.passenger_service import PassengerService
        try:
            detection_res = PassengerService.get_operational_detection(df)
            st.session_state["operational_detection_results"] = detection_res
            alerts_df = detection_res.get("alerts", pd.DataFrame())
            alerts_df.to_csv(DATASETS_DIR / f"{dataset_id}_alerts.csv", index=False)
            # Update prediction status
            for item in registry:
                if item["id"] == dataset_id:
                    item["prediction_status"] = "Completed"
            DatasetService._save_registry(registry)
        except Exception as e:
            for item in registry:
                if item["id"] == dataset_id:
                    item["prediction_status"] = "Failed"
            DatasetService._save_registry(registry)
            raise e

        return dataset_id

    @staticmethod
    def delete_dataset(dataset_id: str):
        """
        Deletes the dataset file and removes it from registry.
        """
        registry = DatasetService._load_registry()
        item_to_delete = None
        for item in registry:
            if item.get("id") == dataset_id:
                item_to_delete = item
                break
        
        if item_to_delete:
            # Delete file
            csv_path = DATASETS_DIR / f"{dataset_id}.csv"
            if csv_path.exists():
                try:
                    os.remove(csv_path)
                except Exception:
                    pass
            # Delete alerts file
            alerts_path = DATASETS_DIR / f"{dataset_id}_alerts.csv"
            if alerts_path.exists():
                try:
                    os.remove(alerts_path)
                except Exception:
                    pass
            
            # Remove from registry
            registry = [item for item in registry if item.get("id") != dataset_id]
            DatasetService._save_registry(registry)

            # If it was active, check if there's any other dataset to fall back to, or clear
            if item_to_delete.get("status") == "Active":
                st.session_state.pop("active_passenger_df", None)
                st.session_state.pop("operational_detection_results", None)
                st.session_state.pop("db_date_range", None)
                st.session_state["data_imported"] = False

    @staticmethod
    def initialize_active_dataset_in_session():
        """
        Initializes Streamlit session state from the persistent active dataset.
        """
        if "active_passenger_df" not in st.session_state or st.session_state.get("active_passenger_df") is None:
            active_meta = DatasetService.get_active_dataset_metadata()
            if active_meta:
                df = DatasetService.get_dataset_df(active_meta["id"])
                if not df.empty:
                    st.session_state["active_passenger_df"] = df
                    st.session_state["data_imported"] = True
                    date_col = "travel_date" if "travel_date" in df.columns else "date" if "date" in df.columns else None
                    if date_col:
                        imported_dates = pd.to_datetime(df[date_col], errors="coerce").dropna().dt.date
                        if not imported_dates.empty:
                            st.session_state["db_date_range"] = (imported_dates.min(), imported_dates.max())
                    
                    # Load predictions from file if they exist, else generate
                    alerts_path = DATASETS_DIR / f"{active_meta['id']}_alerts.csv"
                    from backend.services.passenger_service import PassengerService
                    if alerts_path.exists():
                        try:
                            alerts_df = pd.read_csv(alerts_path)
                            for col in ["status", "notes"]:
                                if col in alerts_df.columns:
                                    alerts_df[col] = alerts_df[col].fillna("Pending Review" if col == "status" else "").astype(str)
                                else:
                                    alerts_df[col] = "Pending Review" if col == "status" else ""
                            
                            if "probability" in alerts_df.columns:
                                alerts_df["probability"] = pd.to_numeric(alerts_df["probability"], errors="coerce").fillna(0.0)
                            else:
                                alerts_df["probability"] = alerts_df.apply(
                                    lambda row: 1.0 - (row["time_gap_minutes"] / 10.0) if row["prediction"] != "Normal Usage" else 0.1, axis=1
                                ).clip(0.0, 0.95)
                            
                            st.session_state["operational_detection_results"] = {
                                "alerts": alerts_df,
                                "summary": {
                                    "suspicious_cases": len(alerts_df),
                                    "review_required": len(alerts_df[alerts_df["status"].isin(["Pending Review", "Under Investigation"])]),
                                    "normal_transactions": len(df) - len(alerts_df),
                                    "affected_stations": sorted(alerts_df["station"].dropna().unique().tolist()) if not alerts_df.empty else [],
                                    "recommended_actions": [
                                        "Escalate repeated Smart Card activity for review.",
                                        "Confirm cardholder identity at the affected station.",
                                    ]
                                }
                            }
                        except Exception:
                            try:
                                detection_res = PassengerService.get_operational_detection(df)
                                st.session_state["operational_detection_results"] = detection_res
                                detection_res.get("alerts", pd.DataFrame()).to_csv(alerts_path, index=False)
                            except Exception:
                                pass
                    else:
                        try:
                            detection_res = PassengerService.get_operational_detection(df)
                            st.session_state["operational_detection_results"] = detection_res
                            detection_res.get("alerts", pd.DataFrame()).to_csv(alerts_path, index=False)
                        except Exception:
                            pass
                else:
                    st.session_state["active_passenger_df"] = None
                    st.session_state["data_imported"] = False
            else:
                st.session_state["active_passenger_df"] = None
                st.session_state["data_imported"] = False

    @staticmethod
    def get_storage_status() -> dict:
        """
        Dynamically returns the storage availability status.
        """
        import os
        from backend.database.connection import db_manager
        
        use_postgres = os.getenv("USE_POSTGRES", "false").lower() == "true" or os.getenv("DB_TYPE") == "postgres"
        
        if use_postgres:
            if not db_manager._engine:
                return {
                    "label": "Database Connection",
                    "status": "Connection Error",
                    "color": "#EF4444"
                }
            try:
                from sqlalchemy import text
                with db_manager._engine.connect() as conn:
                    conn.execute(text("SELECT 1"))
                return {
                    "label": "Database Connection",
                    "status": "Connected",
                    "color": "#10B981"
                }
            except Exception as e:
                err_str = str(e).lower()
                if "refused" in err_str or "timeout" in err_str or "not connect" in err_str:
                    status = "Disconnected"
                else:
                    status = "Connection Error"
                return {
                    "label": "Database Connection",
                    "status": status,
                    "color": "#EF4444"
                }
        else:
            # Using JSON/CSV repository
            try:
                active_meta = DatasetService.get_active_dataset_metadata()
                if active_meta:
                    csv_path = DATASETS_DIR / f"{active_meta['id']}.csv"
                    if csv_path.exists():
                        status = "Active"
                        color = "#10B981"
                    else:
                        status = "Unavailable"
                        color = "#EF4444"
                else:
                    if DATASETS_DIR.exists():
                        status = "Available"
                        color = "#3B82F6"
                    else:
                        status = "Unavailable"
                        color = "#EF4444"
            except Exception:
                status = "Error"
                color = "#EF4444"
                
            return {
                "label": "Storage Status",
                "status": status,
                "color": color
            }

    @staticmethod
    def get_data_quality_status(df: pd.DataFrame) -> dict:
        """
        Dynamically evaluates dataset quality based on missing values, duplicates, and validation errors.
        """
        if df is None or df.empty:
            return {
                "status": "Poor",
                "color": "#EF4444",
                "missing_values": 0,
                "duplicates": 0,
                "invalid_records": 0,
                "score": 0.0
            }
            
        try:
            import streamlit as st
            settings = st.session_state.get("app_settings", {})
        except Exception:
            settings = {}
            
        thresh_excellent = float(settings.get("quality_threshold_excellent", 1.0))
        thresh_good = float(settings.get("quality_threshold_good", 5.0))
        thresh_fair = float(settings.get("quality_threshold_fair", 15.0))
        
        N = len(df)
        required_cols = ["transaction_id", "card_id", "passenger_id", "station", "route", "travel_date", "travel_time"]
        
        # 1. Missing values
        missing_values = 0
        for col in required_cols:
            if col in df.columns:
                missing_values += int(df[col].isnull().sum())
            else:
                missing_values += N
                
        # 2. Duplicate records (excluding transaction_id)
        cols_to_check = [c for c in df.columns if c != "transaction_id"]
        if cols_to_check:
            duplicates = int(df.duplicated(subset=cols_to_check).sum())
        else:
            duplicates = int(df.duplicated().sum())
            
        # 3. Invalid records
        invalid_records = 0
        if "passenger_count" in df.columns:
            invalid_records += int((df["passenger_count"] < 0).sum() + df["passenger_count"].isnull().sum())
        if "fare_amount" in df.columns:
            invalid_records += int((df["fare_amount"] < 0).sum())
        if "travel_date" in df.columns:
            invalid_records += int(pd.to_datetime(df["travel_date"], errors="coerce").isnull().sum())
            
        total_fields = N * len(required_cols)
        total_errors = missing_values + duplicates + invalid_records
        
        error_rate_pct = (total_errors / total_fields) * 100.0 if total_fields > 0 else 100.0
        
        if error_rate_pct <= thresh_excellent:
            status = "Excellent"
            color = "#10B981"
        elif error_rate_pct <= thresh_good:
            status = "Good"
            color = "#3B82F6"
        elif error_rate_pct <= thresh_fair:
            status = "Fair"
            color = "#F59E0B"
        else:
            status = "Poor"
            color = "#EF4444"
            
        return {
            "status": status,
            "color": color,
            "missing_values": missing_values,
            "duplicates": duplicates,
            "invalid_records": invalid_records,
            "error_rate_pct": error_rate_pct
        }

    @staticmethod
    def get_data_quality(df: pd.DataFrame) -> dict:
        """
        Public status retriever method for data quality.
        """
        return DatasetService.get_data_quality_status(df)

    @staticmethod
    def get_system_health(df: pd.DataFrame) -> dict:
        """
        Calculates overall system health dynamically based on storage, dataset quality, predictions, and registry.
        """
        import os
        from backend.database.connection import db_manager
        from backend.analytics_engine.anomaly_classifier import CardSharingClassifier
        
        active_meta = DatasetService.get_active_dataset_metadata()
        has_active = active_meta is not None
        loaded = df is not None and not df.empty
        record_count = len(df) if loaded else 0
        
        # Registry availability
        registry_ok = REGISTRY_FILE.exists()
        
        # ML model availability (loaded)
        try:
            classifier = CardSharingClassifier()
            ml_loaded = classifier.model is not None
        except Exception:
            ml_loaded = False
            
        # Prediction engine availability
        prediction_available = False
        if has_active:
            try:
                alerts_path = DATASETS_DIR / f"{active_meta['id']}_alerts.csv"
                prediction_available = alerts_path.exists() or active_meta.get("prediction_status") == "Completed" or loaded
            except Exception:
                prediction_available = False
            
        # Storage status (Available if EITHER Postgres is connected OR local CSV files exist)
        use_postgres = os.getenv("USE_POSTGRES", "false").lower() == "true" or os.getenv("DB_TYPE") == "postgres"
        local_storage_ok = False
        try:
            if active_meta:
                csv_path = DATASETS_DIR / f"{active_meta['id']}.csv"
                local_storage_ok = csv_path.exists()
            else:
                local_storage_ok = DATASETS_DIR.exists()
        except Exception:
            local_storage_ok = False
            
        postgres_ok = False
        if use_postgres:
            try:
                postgres_ok = db_manager.check_connection()
            except Exception:
                postgres_ok = False
                
        storage_ok = postgres_ok or local_storage_ok
        
        # Data quality
        q_res = DatasetService.get_data_quality_status(df)
        quality = q_res["status"]

        # 1. CRITICAL
        if not has_active or not loaded or record_count == 0 or not storage_ok or not prediction_available:
            return {
                "status": "Critical",
                "color": "#EF4444"
            }
            
        # 2. WARNING
        if not registry_ok or quality in ["Fair", "Poor"]:
            return {
                "status": "Warning",
                "color": "#F59E0B"
            }
            
        # 3. EXCELLENT
        if quality == "Excellent" and ml_loaded and registry_ok:
            return {
                "status": "Excellent",
                "color": "#10B981"
            }
            
        # 4. GOOD (Fallback if not Excellent but passes Good rules)
        if quality in ["Excellent", "Good"] and prediction_available:
            return {
                "status": "Good",
                "color": "#3B82F6"
            }
            
        return {
            "status": "Good",
            "color": "#3B82F6"
        }

    @staticmethod
    def get_last_import() -> str:
        """
        Public status retriever method for last data import timestamp.
        """
        active_meta = DatasetService.get_active_dataset_metadata()
        return active_meta.get("import_date", "N/A") if active_meta else "N/A"

    @staticmethod
    def get_system_status_summary(df: pd.DataFrame) -> dict:
        """
        Aggregates all status parameters for UI rendering.
        """
        active_meta = DatasetService.get_active_dataset_metadata()
        storage_info = DatasetService.get_storage_status()
        quality_info = DatasetService.get_data_quality_status(df)
        health_info = DatasetService.get_system_health(df)
        
        last_import = DatasetService.get_last_import()
        ds_name = active_meta.get("name", "N/A") if active_meta else "N/A"
        records_count = f"{active_meta.get('record_count', 0):,}" if active_meta else "0"
        import_status = active_meta.get("status", "N/A") if active_meta else "N/A"
        
        return {
            "storage_label": storage_info["label"],
            "storage_status": storage_info["status"],
            "storage_color": storage_info["color"],
            "quality_status": quality_info["status"],
            "quality_color": quality_info["color"],
            "last_import_time": last_import,
            "dataset_name": ds_name,
            "record_count": records_count,
            "import_status": import_status,
            "system_health": health_info["status"],
            "system_health_color": health_info["color"]
        }
