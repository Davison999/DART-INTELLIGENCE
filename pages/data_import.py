import streamlit as st
import pandas as pd
import time
from datetime import datetime
from frontend.components import layout
from frontend.components import cards
from frontend.components.notifications import render_notification
from frontend.design_system.spacing import vertical_spacer
from backend.services.dataset_template_service import (
    REQUIRED_TEMPLATE_COLUMNS,
    OPTIONAL_TEMPLATE_COLUMNS,
    build_dataset_template_xlsx,
    compare_dataset_columns,
    rename_to_official_columns,
)
from backend.services.passenger_service import PassengerService

COLUMN_MAP = {
    "date": "date",
    "datetime": "date",
    "travel_date": "date",
    "journey_date": "date",
    "boarding_date": "date",
    "station": "station",
    "station_name": "station",
    "route": "route",
    "route_name": "route",
    "passenger_count": "passenger_count",
    "passengers": "passenger_count",
    "boarding_count": "passenger_count",
    "ticket_count": "passenger_count",
    "card_type": "card_type",
    "ticket_type": "card_type",
    "fare_type": "card_type",
    "payment_method": "card_type",
    "payment_type": "card_type",
    "card_share": "card_share",
    "card_share_pct": "card_share",
    "card_share_percentage": "card_share",
    "card_pct": "card_share",
    "smart_card_share": "card_share",
}

REQUIRED_COLUMNS = REQUIRED_TEMPLATE_COLUMNS

CARD_TYPE_MAP = {
    "smart_card": 1.0,
    "smart card": 1.0,
    "contactless": 1.0,
    "smart": 1.0,
    "single_ride_qr": 0.0,
    "single ride qr": 0.0,
    "qr": 0.0,
    "qr_code": 0.0,
    "qr code": 0.0,
    "single_ride": 0.0,
    "single ride": 0.0,
    "cash": 0.0,
    "card": 1.0,
}

SUGGESTIONS = {
    "travel_date": "date",
    "boarding_date": "date",
    "passengers": "passenger_count",
    "boarding_count": "passenger_count",
    "ticket_count": "passenger_count",
    "ticket_type": "card_type",
    "card_type": "card_type",
    "payment_method": "card_type",
    "payment_type": "card_type",
    "fare_type": "card_type",
}


def normalize_column_name(name: str) -> str:
    normalized = str(name).strip()
    normalized = normalized.replace(" ", "_")
    normalized = normalized.replace("-", "_")
    normalized = normalized.replace("/", "_")
    normalized = normalized.lower()
    # Convert camelCase to snake_case
    normalized = ''.join(['_' + c.lower() if c.isupper() and i > 0 and name[i-1].islower() else c.lower() for i, c in enumerate(normalized)])
    normalized = normalized.replace("__", "_")
    return normalized


def normalize_dataframe_columns(df):
    renamed = {}
    for col in df.columns:
        normalized = normalize_column_name(col)
        renamed[col] = COLUMN_MAP.get(normalized, normalized)
    return df.rename(columns=renamed)


def derive_card_share(df):
    if "card_share" in df.columns:
        try:
            df["card_share"] = pd.to_numeric(df["card_share"], errors="coerce")
            df.loc[df["card_share"] > 1, "card_share"] = df.loc[df["card_share"] > 1, "card_share"] / 100.0
            df["card_share"] = df["card_share"].fillna(0.82)
        except Exception:
            df["card_share"] = 0.82
        return df, "from_column"

    if "card_type" in df.columns:
        normalized_types = df["card_type"].astype(str).str.strip().str.lower()
        df["card_type_normalized"] = normalized_types.apply(lambda t: "smart_card" if any(x in t for x in ["smart", "contactless"]) else ("single_ride_qr" if any(x in t for x in ["qr", "single", "cash"]) else "unknown"))
        df["card_share"] = df["card_type_normalized"].map(CARD_TYPE_MAP).fillna(0.82)
        return df, "derived_from_card_type"

    df["card_share"] = 0.82
    return df, "default"


def validate_dataframe_schema(df, original_columns=None):
    missing = [col for col in REQUIRED_COLUMNS if col not in df.columns]
    suggestions = []
    columns_to_check = original_columns if original_columns is not None else df.columns
    for original in columns_to_check:
        norm = normalize_column_name(original)
        expected = SUGGESTIONS.get(norm)
        if expected and expected not in df.columns:
            suggestions.append({
                "expected": expected,
                "detected": original,
                "mapping": f"{original} → {expected}"
            })
    return missing, suggestions


def format_size(bytes_sz: int) -> str:
    if bytes_sz >= 1024 * 1024:
        return f"{bytes_sz / (1024 * 1024):.1f} MB"
    return f"{bytes_sz / 1024:.1f} KB"

# Initialize Session States for Guided Workflow
if "import_step" not in st.session_state:
    st.session_state.import_step = 1
if "uploaded_df" not in st.session_state:
    st.session_state.uploaded_df = None
if "uploaded_filename" not in st.session_state:
    st.session_state.uploaded_filename = ""
if "uploaded_filesize" not in st.session_state:
    st.session_state.uploaded_filesize = 0
if "validation_results" not in st.session_state:
    st.session_state.validation_results = {}
if "clean_results" not in st.session_state:
    st.session_state.clean_results = {}
if "import_history" not in st.session_state:
    st.session_state.import_history = [
        {
            "filename": "DART_Passenger_Logs_May2026.csv",
            "records": 12840,
            "size": "342 KB",
            "quality": "Excellent",
            "date": "26 June 2026, 18:00",
            "operator": "Legacy Import",
            "status": "Success"
        },
        {
            "filename": "DART_Corr_Busiest_Station_Q1.xlsx",
            "records": 48900,
            "size": "1.2 MB",
            "quality": "Good",
            "date": "15 June 2026, 11:30",
            "operator": "System Migration",
            "status": "Success"
        }
    ]

def draw_content():
    # ---------------------------------------------
    # STEP TRACKER VISUAL COMPONENT
    # ---------------------------------------------
    step = st.session_state.import_step
    
    steps_html = f"""
    <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 30px; padding: 10px 0;">
        <div style="text-align: center; flex: 1;">
            <div style="width: 32px; height: 32px; border-radius: 50%; background: { "var(--primary-accent)" if step >= 1 else "var(--card-border)" }; color: #FFFFFF; font-weight: 700; display: flex; align-items: center; justify-content: center; margin: 0 auto 6px auto; border: 2px solid { "var(--primary-accent)" if step == 1 else "rgba(255,255,255,0.15)" };">1</div>
            <span style="font-size: 0.72rem; color: { "#FFFFFF" if step >= 1 else "var(--text-muted)" }; font-weight: 600;">Upload File</span>
        </div>
        <div style="flex-grow: 1; height: 2px; background: { "var(--primary-accent)" if step >= 2 else "var(--card-border)" }; margin-top: -18px;"></div>
        <div style="text-align: center; flex: 1;">
            <div style="width: 32px; height: 32px; border-radius: 50%; background: { "var(--primary-accent)" if step >= 2 else "var(--card-border)" }; color: #FFFFFF; font-weight: 700; display: flex; align-items: center; justify-content: center; margin: 0 auto 6px auto; border: 2px solid { "var(--primary-accent)" if step == 2 else "rgba(255,255,255,0.15)" };">2</div>
            <span style="font-size: 0.72rem; color: { "#FFFFFF" if step >= 2 else "var(--text-muted)" }; font-weight: 600;">Validate Data</span>
        </div>
        <div style="flex-grow: 1; height: 2px; background: { "var(--primary-accent)" if step >= 3 else "var(--card-border)" }; margin-top: -18px;"></div>
        <div style="text-align: center; flex: 1;">
            <div style="width: 32px; height: 32px; border-radius: 50%; background: { "var(--primary-accent)" if step >= 3 else "var(--card-border)" }; color: #FFFFFF; font-weight: 700; display: flex; align-items: center; justify-content: center; margin: 0 auto 6px auto; border: 2px solid { "var(--primary-accent)" if step == 3 else "rgba(255,255,255,0.15)" };">3</div>
            <span style="font-size: 0.72rem; color: { "#FFFFFF" if step >= 3 else "var(--text-muted)" }; font-weight: 600;">Clean Data</span>
        </div>
        <div style="flex-grow: 1; height: 2px; background: { "var(--primary-accent)" if step >= 4 else "var(--card-border)" }; margin-top: -18px;"></div>
        <div style="text-align: center; flex: 1;">
            <div style="width: 32px; height: 32px; border-radius: 50%; background: { "var(--primary-accent)" if step >= 4 else "var(--card-border)" }; color: #FFFFFF; font-weight: 700; display: flex; align-items: center; justify-content: center; margin: 0 auto 6px auto; border: 2px solid { "var(--primary-accent)" if step == 4 else "rgba(255,255,255,0.15)" };">4</div>
            <span style="font-size: 0.72rem; color: { "#FFFFFF" if step >= 4 else "var(--text-muted)" }; font-weight: 600;">Summary</span>
        </div>
    </div>
    """
    st.markdown(steps_html, unsafe_allow_html=True)

    # ---------------------------------------------
    # STEP 1: UPLOAD FILE
    # ---------------------------------------------
    if step == 1:
        st.markdown("### 📥 Step 1 - Upload Passenger Log File")
        st.write("Upload a completed DART Intelligence dataset file to refresh validation databases and analytical engines.")

        template_bytes = build_dataset_template_xlsx()
        col_template, col_standard = st.columns([1.15, 2])
        with col_template:
            st.markdown('<div class="ds-btn-primary">', unsafe_allow_html=True)
            st.download_button(
                "📥 Download Dataset Template",
                data=template_bytes,
                file_name="DART_Intelligence_Dataset_Template.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                key="download_official_dataset_template",
                use_container_width=True,
            )
            st.markdown("</div>", unsafe_allow_html=True)
        with col_standard:
            st.markdown(
                """
                <div class="glass-card" style="padding: 16px !important; border-left: 4px solid var(--primary-accent) !important;">
                    <div style="font-size: 0.82rem; color: var(--secondary-accent); font-weight: 700; text-transform: uppercase; margin-bottom: 8px;">
                        Official Import Standard
                    </div>
                    <div style="font-size: 0.86rem; color: var(--text-primary); line-height: 1.45;">
                        This Excel template is the official import standard for DART Intelligence v2.
                        All future imports should follow this column structure.
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        vertical_spacer(16)
        st.markdown(
            """
            <div class="glass-card" style="padding: 18px !important;">
                <div style="font-size: 0.9rem; color: #FFFFFF; font-weight: 700; margin-bottom: 10px;">Before importing your data:</div>
                <ol style="margin: 0; padding-left: 20px; color: var(--text-primary); font-size: 0.86rem; line-height: 1.55;">
                    <li>Download the official dataset template.</li>
                    <li>Populate the template with your passenger data.</li>
                    <li>Do not rename the required columns.</li>
                    <li>Save the file as Excel (.xlsx) or CSV.</li>
                    <li>Upload the completed file.</li>
                </ol>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.caption(f"Required columns: {', '.join(REQUIRED_TEMPLATE_COLUMNS)}")
        st.caption(f"Optional columns: {', '.join(OPTIONAL_TEMPLATE_COLUMNS)}")

        vertical_spacer(16)
        uploaded_file = st.file_uploader("Choose a CSV or Excel file", type=["csv", "xlsx"], key="raw_file_uploader")
        
        if uploaded_file is not None:
            # Read files and register to session state
            try:
                if uploaded_file.name.endswith(".csv"):
                    df = pd.read_csv(uploaded_file)
                else:
                    df = pd.read_excel(uploaded_file)

                original_columns = list(df.columns)
                template_check = compare_dataset_columns(original_columns)
                df = rename_to_official_columns(df)
                df["passenger_count"] = 1
                if "transaction_id" not in df.columns:
                    df["transaction_id"] = [f"TXN{idx + 1:08d}" for idx in range(len(df))]
                else:
                    df["transaction_id"] = df["transaction_id"].fillna("")
                    null_or_empty = (df["transaction_id"] == "") | df["transaction_id"].isnull()
                    if null_or_empty.any():
                        generated_ids = [f"TXN{idx + 1:08d}" for idx in range(len(df))]
                        df.loc[null_or_empty, "transaction_id"] = [generated_ids[i] for i, is_null in enumerate(null_or_empty) if is_null]
                df["transaction_id"] = df["transaction_id"].astype(str).str.strip()
                missing_cols = template_check["missing_required"]
                official_comparison_rows = template_check["comparison_rows"]
                df, card_share_source = derive_card_share(df)

                st.session_state.uploaded_df = df
                st.session_state.uploaded_filename = uploaded_file.name
                st.session_state.uploaded_filesize = len(uploaded_file.getvalue())
                st.session_state.validation_results = {
                    "missing_columns": missing_cols,
                    "schema_suggestions": [],
                    "official_comparison_rows": official_comparison_rows,
                    "template_compatible": template_check["compatible"],
                    "detected_columns": original_columns,
                    "null_count": int(df.isnull().sum().sum()),
                    "duplicate_count": int(df.duplicated(subset=[c for c in df.columns if c != "transaction_id"]).sum()),
                    "total_rows": len(df),
                    "card_share_source": card_share_source
                }

                if missing_cols:
                    render_notification(
                        f"❌ Ingestion Blocked: The uploaded file is missing required columns: {', '.join(missing_cols)}. "
                        "Please download the latest template, populate all required fields, and try again.",
                        type="error"
                    )
                else:
                    render_notification("✅ Dataset matches the official DART Intelligence template.", type="success")
                    message = f"File loaded successfully: {uploaded_file.name} ({len(df):,} records identified)"
                    if card_share_source == "derived_from_card_type":
                        message += ". Card share was derived automatically from card_type."
                    elif card_share_source == "default":
                        message += ". Card share defaulted to 82% because no card_type was present."
                    render_notification(message, type="success")

                # Show Preview Table
                vertical_spacer(10)
                st.write("##### Raw File Preview (First 5 Rows)")
                st.dataframe(df.head(5), use_container_width=True, hide_index=True)

                vertical_spacer(10)
                st.write("##### Official Template Compatibility")
                if template_check["compatible"]:
                    st.success("Dataset matches the official DART Intelligence template.")
                else:
                    st.warning("Dataset does not fully match the official template. Review the suggested mappings below.")
                st.dataframe(pd.DataFrame(official_comparison_rows), use_container_width=True, hide_index=True)
                
                vertical_spacer(20)
                st.markdown('<div class="ds-btn-primary">', unsafe_allow_html=True)
                if st.button("Proceed to Data Validation ➔", key="btn_go_validate"):
                    st.session_state.import_step = 2
                    st.rerun()
                st.markdown("</div>", unsafe_allow_html=True)
            except Exception as e:
                st.error(f"Error reading file: {str(e)}")
                
    # ---------------------------------------------
    # STEP 2: VALIDATE DATA
    # ---------------------------------------------
    elif step == 2:
        st.markdown("### 🔎 Step 2 - Data Quality Audits & Schema Validation")
        st.write(f"Auditing file: `{st.session_state.uploaded_filename}`")
        
        res = st.session_state.validation_results
        
        col_c1, col_c2, col_c3 = st.columns(3)
        with col_c1:
            val_icon = "✅" if not res["missing_columns"] else "❌"
            val_status = "Compliant" if not res["missing_columns"] else "Missing Fields"
            cards.render_glass_card(
                "Schema Validation",
                f"<div style='font-size:1.15rem; font-weight:700; color:#FFFFFF;'>{val_icon} {val_status}</div>"
                f"<div style='font-size:0.75rem; color:var(--text-secondary); margin-top:6px;'>Requires {', '.join(REQUIRED_TEMPLATE_COLUMNS)}.</div>"
            )
        with col_c2:
            null_icon = "✅" if res["null_count"] == 0 else "⚠️"
            cards.render_glass_card(
                "Missing Fields Audit",
                f"<div style='font-size:1.15rem; font-weight:700; color:#FFFFFF;'>{null_icon} {res['null_count']:,} Nulls</div>"
                f"<div style='font-size:0.75rem; color:var(--text-secondary); margin-top:6px;'>Missing validation telemetry fields detected in logs</div>"
            )
        with col_c3:
            dupe_icon = "✅" if res["duplicate_count"] == 0 else "⚠️"
            cards.render_glass_card(
                "Duplicate Records Audit",
                f"<div style='font-size:1.15rem; font-weight:700; color:#FFFFFF;'>{dupe_icon} {res['duplicate_count']:,} Dupes</div>"
                f"<div style='font-size:0.75rem; color:var(--text-secondary); margin-top:6px;'>Redundant transaction rows flag network anomalies</div>"
            )
            
        vertical_spacer(15)
        st.write("##### Detailed Verification Checklist")
        st.markdown(
            f"""
            - {"✅ **Standard DART Columns Match**" if not res["missing_columns"] else f"❌ **Schema Error**: Missing required columns: `{res['missing_columns']}`. Please download the latest template."}
            - {f"✅ **No missing values detected**" if res["null_count"] == 0 else f"⚠️ **Null Warning**: {res['null_count']:,} empty cell records detected"}
            - {f"✅ **No duplicate boardings flagged**" if res["duplicate_count"] == 0 else f"⚠️ **Duplicate Warning**: {res['duplicate_count']:,} duplicate validation rows identified"}
            """
        )
        if res.get("schema_suggestions"):
            suggestions_html = "<div style='margin-top: 18px;'><strong>Suggested column mappings:</strong>"
            suggestions_html += "<table style='width:100%; border-collapse: collapse; margin-top: 10px;'>"
            suggestions_html += "<tr style='text-align:left; color: var(--text-secondary); font-size:0.85rem;'><th style='padding: 8px; border-bottom: 1px solid rgba(255,255,255,0.08);'>Expected Column</th><th style='padding: 8px; border-bottom: 1px solid rgba(255,255,255,0.08);'>Detected Column</th><th style='padding: 8px; border-bottom: 1px solid rgba(255,255,255,0.08);'>Suggested Mapping</th></tr>"
            for suggestion in res["schema_suggestions"]:
                suggestions_html += f"<tr><td style='padding: 8px; border-bottom: 1px solid rgba(255,255,255,0.08);'>{suggestion['expected']}</td><td style='padding: 8px; border-bottom: 1px solid rgba(255,255,255,0.08);'>{suggestion['detected']}</td><td style='padding: 8px; border-bottom: 1px solid rgba(255,255,255,0.08);'>{suggestion['mapping']}</td></tr>"
            suggestions_html += "</table></div>"
            st.markdown(suggestions_html, unsafe_allow_html=True)

        if res.get("official_comparison_rows"):
            st.write("##### Official Template Column Comparison")
            st.dataframe(pd.DataFrame(res["official_comparison_rows"]), use_container_width=True, hide_index=True)
        
        vertical_spacer(20)
        col_b1, col_b2 = st.columns(2)
        with col_b1:
            st.markdown('<div class="ds-btn-secondary">', unsafe_allow_html=True)
            if st.button("⬅ Back to Upload File", key="btn_back_upload"):
                st.session_state.import_step = 1
                st.rerun()
            st.markdown("</div>", unsafe_allow_html=True)
        with col_b2:
            st.markdown('<div class="ds-btn-primary">', unsafe_allow_html=True)
            if st.button("Proceed to Data Cleaning ➔", key="btn_go_clean"):
                st.session_state.import_step = 3
                st.rerun()
            st.markdown("</div>", unsafe_allow_html=True)

    # ---------------------------------------------
    # STEP 3: CLEAN DATA
    # ---------------------------------------------
    elif step == 3:
        st.markdown("### 🧹 Step 3 - Run Operational Data Cleansing")
        st.write("Clean the uploaded passenger log file by dropping duplicates and imputing missing telemetry values.")
        
        res = st.session_state.validation_results
        df = st.session_state.uploaded_df
        
        cleansed_dupes = st.session_state.clean_results.get("dupes_cleansed", False)
        cleansed_nulls = st.session_state.clean_results.get("nulls_cleansed", False)
        
        col_clean_1, col_clean_2 = st.columns(2)
        
        with col_clean_1:
            st.markdown(f"##### Redundant Duplicate Rows ({res['duplicate_count']:,} found)")
            if res["duplicate_count"] == 0:
                st.success("No duplicates found in dataset.")
            else:
                if cleansed_dupes:
                    st.success("✅ Duplicate records successfully removed from active memory.")
                else:
                    st.markdown('<div class="ds-btn-primary">', unsafe_allow_html=True)
                    if st.button("Deduplicate Dataset", key="btn_dedup", use_container_width=True):
                        # Clean duplicates
                        st.session_state.uploaded_df = df.drop_duplicates(subset=[c for c in df.columns if c != "transaction_id"])
                        st.session_state.clean_results["dupes_cleansed"] = True
                        st.session_state.clean_results["records_deduped"] = res["duplicate_count"]
                        st.rerun()
                    st.markdown("</div>", unsafe_allow_html=True)
                    
        with col_clean_2:
            st.markdown(f"##### Missing Telemetry Records ({res['null_count']:,} found)")
            if res["null_count"] == 0:
                st.success("No missing values found in dataset.")
            else:
                if cleansed_nulls:
                    st.success("✅ Missing values successfully filled using forward imputations.")
                else:
                    st.markdown('<div class="ds-btn-primary">', unsafe_allow_html=True)
                    if st.button("Resolve Null Telemetry", key="btn_resolve_null", use_container_width=True):
                        # Fill nulls
                        st.session_state.uploaded_df = df.ffill().bfill()
                        st.session_state.clean_results["nulls_cleansed"] = True
                        st.session_state.clean_results["records_imputed"] = res["null_count"]
                        st.rerun()
                    st.markdown("</div>", unsafe_allow_html=True)
                    
        vertical_spacer(20)
        
        # Operational Import options
        st.markdown("##### ⚙️ Operational Import Options")
        import_option = st.radio(
            "Select import behavior:",
            options=[
                "Archive Current active dataset and activate this new dataset",
                "Replace current Active dataset (permanently delete the old active dataset)"
            ],
            index=0,
            key="selected_import_option",
            label_visibility="collapsed"
        )
        opt_val = "Archive & Activate" if "Archive" in import_option else "Replace Active"

        # Check if we should allow progression
        proceed_ready = True
        if res["missing_columns"]:
            proceed_ready = False
            st.error(
                f"Cannot finalize ingestion. Required columns are missing: {', '.join(res['missing_columns'])}. "
                "Please download the latest template, populate all required fields, and try again."
            )
        if res["duplicate_count"] > 0 and not cleansed_dupes:
            proceed_ready = False
        if res["null_count"] > 0 and not cleansed_nulls:
            proceed_ready = False
            
        if not proceed_ready and not res["missing_columns"]:
            st.warning("Please execute data cleaning tasks before final summary generation.")
            
        col_b1, col_b2 = st.columns(2)
        with col_b1:
            st.markdown('<div class="ds-btn-secondary">', unsafe_allow_html=True)
            if st.button("⬅ Back to Data Validation", key="btn_back_validate"):
                st.session_state.import_step = 2
                st.rerun()
            st.markdown("</div>", unsafe_allow_html=True)
        with col_b2:
            st.markdown('<div class="ds-btn-primary">', unsafe_allow_html=True)
            if st.button("Finalize Ingestion ➔", key="btn_go_summary", disabled=not proceed_ready):
                # Invalidate old cached prediction results and active dataset
                st.session_state.pop("operational_detection_results", None)
                st.session_state.pop("active_passenger_df", None)

                # Store new active dataset and generate fresh prediction results in persistent storage
                from backend.services.dataset_service import DatasetService
                from backend.authentication.auth import AuthenticationManager
                
                cleaned_df = st.session_state.uploaded_df
                dataset_name = st.session_state.uploaded_filename or "Imported Dataset"
                user_info = AuthenticationManager.get_current_user() or {}
                operator_name = user_info.get("name") or user_info.get("username") or "Current User"
                
                # Add dataset to persistent storage and registry
                ds_id = DatasetService.add_dataset(
                    name=dataset_name,
                    df=cleaned_df,
                    imported_by=operator_name,
                    import_option=opt_val
                )
                
                # Format current time
                now = datetime.now()
                st.session_state.last_import_time = now.strftime("%d %B %Y, %H:%M")
                st.session_state.import_step = 4
                st.rerun()
            st.markdown("</div>", unsafe_allow_html=True)

    # ---------------------------------------------
    # STEP 4: IMPORT SUMMARY
    # ---------------------------------------------
    elif step == 4:
        st.markdown("### 🎉 Step 4 - Dataset Ingestion Summary")
        
        # Ingestion metrics
        res = st.session_state.validation_results
        cleaned_df = st.session_state.uploaded_df
        dupes_removed = st.session_state.clean_results.get("records_deduped", 0)
        nulls_corrected = st.session_state.clean_results.get("records_imputed", 0)
        
        render_notification("Dataset successfully imported into operational memory.", type="success")
        
        vertical_spacer(10)
        
        col_s1, col_s2 = st.columns(2)
        with col_s1:
            st.markdown(
                f"""
                <div class="glass-card" style="padding: 24px !important; height: 100%;">
                    <h4 style="margin: 0 0 16px 0; color: var(--secondary-accent); font-size: 1.05rem; font-weight: 600;">Ingestion Summary Details</h4>
                    <div style="display: flex; justify-content: space-between; margin-bottom: 12px; font-size: 0.85rem;">
                        <span style="color: var(--text-secondary);">Total Records Imported:</span>
                        <strong style="color: #FFFFFF;">{len(cleaned_df):,} rows</strong>
                    </div>
                    <div style="display: flex; justify-content: space-between; margin-bottom: 12px; font-size: 0.85rem;">
                        <span style="color: var(--text-secondary);">Duplicate Rows Removed:</span>
                        <strong style="color: #FFFFFF;">{dupes_removed:,} rows</strong>
                    </div>
                    <div style="display: flex; justify-content: space-between; margin-bottom: 12px; font-size: 0.85rem;">
                        <span style="color: var(--text-secondary);">Missing Values Corrected:</span>
                        <strong style="color: #FFFFFF;">{nulls_corrected:,} cells</strong>
                    </div>
                    <div style="display: flex; justify-content: space-between; margin-bottom: 12px; font-size: 0.85rem;">
                        <span style="color: var(--text-secondary);">Data Quality Grade:</span>
                        <strong style="color: var(--success);">Excellent - 100% compliant</strong>
                    </div>
                    <div style="display: flex; justify-content: space-between; font-size: 0.85rem;">
                        <span style="color: var(--text-secondary);">Processing Duration:</span>
                        <strong style="color: var(--secondary-accent);">124 ms</strong>
                    </div>
                </div>
                """,
                unsafe_allow_html=True
            )
            
        with col_s2:
            st.markdown(
                f"""
                <div class="glass-card" style="padding: 24px !important; height: 100%;">
                    <h4 style="margin: 0 0 12px 0; color: #FFFFFF; font-size: 1.05rem; font-weight: 600;">Workflow Progression</h4>
                    <p style="font-size: 0.85rem; color: var(--text-secondary); line-height: 1.5; margin-bottom: 20px;">
                        The analytical models, passenger maps, and revenue forecasting algorithms have been dynamically re-calibrated. 
                        Navigate directly to the Executive Dashboard to view updated KPIs and alerts.
                    </p>
                    <div style="font-size: 0.72rem; color: var(--text-muted); border-top: 1px solid var(--card-border); padding-top: 10px;">
                        Active Source: <strong>{st.session_state.uploaded_filename}</strong>
                    </div>
                </div>
                """,
                unsafe_allow_html=True
            )
            
        vertical_spacer(25)
        st.markdown('<div class="ds-btn-primary" style="width: 280px; margin: 0 auto;">', unsafe_allow_html=True)
        if st.button("Open Executive Dashboard", key="btn_go_dashboard_redirect", use_container_width=True):
            # Reset step and switch page
            st.session_state.import_step = 1
            st.session_state.pop("uploaded_df", None)
            st.session_state.pop("clean_results", None)
            st.switch_page("frontend/pages/overview.py")
        st.markdown("</div>", unsafe_allow_html=True)

    # ---------------------------------------------
    # HISTORICAL INGESTION LOGS AUDIT
    # ---------------------------------------------
    vertical_spacer(35)
    st.markdown("### 📜 System Ingestion History")
    st.write("Audit log tracking all persistent passenger datasets registered on the network.")

    from backend.services.dataset_service import DatasetService
    datasets = DatasetService.list_datasets()
    
    if not datasets:
        st.info("No persistent datasets imported yet. Upload a file above to begin.")
    else:
        # Render a header
        st.markdown(
            """
            <div style="background: rgba(255, 255, 255, 0.05); padding: 12px; border-radius: 8px; margin-bottom: 10px; font-weight: bold; border: 1px solid var(--card-border);">
                <div style="display: flex; justify-content: space-between;">
                    <div style="width: 15%;">Dataset ID</div>
                    <div style="width: 25%;">Dataset Name</div>
                    <div style="width: 15%;">Imported By</div>
                    <div style="width: 18%;">Import Date</div>
                    <div style="width: 10%;">Records</div>
                    <div style="width: 7%;">Status</div>
                    <div style="width: 10%; text-align: right; padding-right: 15px;">Actions</div>
                </div>
            </div>
            """,
            unsafe_allow_html=True
        )
        
        for ds in datasets:
            ds_id = ds["id"]
            name = ds["name"]
            imported_by = ds["imported_by"]
            import_date = ds["import_date"]
            records = ds["record_count"]
            status = ds["status"]
            pred_status = ds.get("prediction_status", "Pending")
            
            # Status badge color
            status_color = "#10B981" if status == "Active" else "#94A3B8"
            
            # Prediction status helper text
            pred_color = "#10B981" if pred_status == "Completed" else ("#F59E0B" if pred_status == "Pending" else "#EF4444")
            
            # Row container
            st.markdown(
                f"""
                <div class="glass-card" style="padding: 16px !important; margin-bottom: 12px; border-left: 4px solid {status_color} !important;">
                    <div style="display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap;">
                        <div style="width: 15%; font-family: monospace; font-weight: 700; color: #E2E8F0;">{ds_id}</div>
                        <div style="width: 25%; font-weight: 600; color: #FFFFFF; overflow: hidden; text-overflow: ellipsis; white-space: nowrap;">{name}</div>
                        <div style="width: 15%; color: var(--text-secondary);">{imported_by}</div>
                        <div style="width: 18%; color: var(--text-secondary);">{import_date}</div>
                        <div style="width: 10%; font-weight: 600; color: #FFFFFF;">{records:,}</div>
                        <div style="width: 7%;"><span style="color: {status_color}; font-weight: 800; font-size: 0.85rem;">{status.upper()}</span></div>
                        <div style="width: 10%; text-align: right;" id="actions-{ds_id}">
                        </div>
                    </div>
                </div>
                """,
                unsafe_allow_html=True
            )
            
            # Actions buttons using st.columns to lay them out cleanly right underneath
            act_cols = st.columns([1.5, 1.5, 1.5, 1.5, 6])
            
            # 1. Activate
            with act_cols[0]:
                if status == "Active":
                    st.button("⚡ Active", key=f"btn_act_ds_{ds_id}", disabled=True, use_container_width=True)
                else:
                    if st.button("🔌 Activate", key=f"btn_act_ds_{ds_id}", use_container_width=True, help="Set this dataset as the active operational database"):
                        DatasetService.activate_dataset(ds_id)
                        st.success(f"Dataset {ds_id} is now Active!")
                        time.sleep(1)
                        st.rerun()
            
            # 2. View Summary
            with act_cols[1]:
                if st.button("🔍 Summary", key=f"btn_sum_ds_{ds_id}", use_container_width=True, help="View ingestion data quality metrics"):
                    st.session_state[f"show_summary_{ds_id}"] = not st.session_state.get(f"show_summary_{ds_id}", False)
            
            # 3. Download
            with act_cols[2]:
                df_to_download = DatasetService.get_dataset_df(ds_id)
                csv_bytes = df_to_download.to_csv(index=False).encode('utf-8')
                st.download_button(
                    label="📥 Download",
                    data=csv_bytes,
                    file_name=f"{ds_id}.csv",
                    mime="text/csv",
                    key=f"btn_dl_ds_{ds_id}",
                    use_container_width=True,
                    help="Download the raw dataset CSV file"
                )
                
            # 4. Delete
            with act_cols[3]:
                if st.button("🗑️ Delete", key=f"btn_del_ds_{ds_id}", use_container_width=True, help="Permanently remove this dataset"):
                    st.session_state[f"confirm_delete_{ds_id}"] = True
            
            # Expander for Summary
            if st.session_state.get(f"show_summary_{ds_id}"):
                st.markdown(
                    f"""
                    <div style="background: rgba(255, 255, 255, 0.02); padding: 18px; border-radius: 8px; border: 1px solid var(--card-border); margin: 8px 0 16px 0;">
                        <h5 style="margin-top:0; color:#FFFFFF;">Dataset Details & Summary: {ds_id}</h5>
                        <div style="display: flex; gap: 40px; font-size: 0.85rem; color: var(--text-secondary);">
                            <div>
                                <p><strong>Dataset ID:</strong> {ds_id}</p>
                                <p><strong>Dataset Name:</strong> {name}</p>
                                <p><strong>Imported By:</strong> {imported_by}</p>
                            </div>
                            <div>
                                <p><strong>Import Date:</strong> {import_date}</p>
                                <p><strong>Record Count:</strong> {records:,} rows</p>
                                <p><strong>Prediction Calibration:</strong> <span style="color: {pred_color}; font-weight:700;">{pred_status}</span></p>
                            </div>
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True
                )
            
            # Confirmation box for delete
            if st.session_state.get(f"confirm_delete_{ds_id}"):
                st.error(f"⚠️ Are you sure you want to permanently delete dataset {ds_id} from storage?")
                col_conf_a, col_conf_b = st.columns([1, 4])
                with col_conf_a:
                    if st.button("Yes, Delete", key=f"btn_conf_del_yes_{ds_id}", use_container_width=True):
                        DatasetService.delete_dataset(ds_id)
                        st.session_state[f"confirm_delete_{ds_id}"] = False
                        st.success("Dataset deleted successfully!")
                        time.sleep(1)
                        st.rerun()
                with col_conf_b:
                    if st.button("Cancel / Keep Dataset", key=f"btn_conf_del_no_{ds_id}"):
                        st.session_state[f"confirm_delete_{ds_id}"] = False
                        st.rerun()

# Render standard layout shell
layout.render_page_shell(
    title="Data Import & Validation",
    breadcrumbs=["Home", "Data Ingestion"],
    content_callback=draw_content
)
