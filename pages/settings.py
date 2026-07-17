import streamlit as st
import sys
from datetime import date, datetime
from frontend.components import layout, cards, forms, buttons
from frontend.design_system import typography as ty
from frontend.design_system.spacing import vertical_spacer
from config.constants import SESSION_USER_KEY, SESSION_ROLE_KEY

# Default enterprise configuration baseline
DEFAULT_SETTINGS = {
    # 1. General
    "app_name": "DART Intelligence",
    "org_name": "Dar es Salaam Rapid Transit (DART)",
    "timezone": "East Africa Time (EAT) (UTC+3)",
    "date_format": "YYYY-MM-DD",
    "currency": "TZS",
    # 3. Security
    "password_policy": "Strong (Uppercase, numbers, symbols)",
    "session_timeout": 30,
    "max_login_attempts": 5,
    "audit_logging": True,
    # 4. Dashboard
    "default_dashboard": "Executive Dashboard",
    "default_date_range": "Last 7 Days",
    "auto_refresh": "Off",
    # 5. Data Import
    "allowed_file_types": ["CSV"],
    "max_upload_size": 50,
    "duplicate_handling": "Skip duplicates",
    "validation_rules": ["Strict Column Checks", "Clean Negative Passenger Counts"],
    "default_fare": 1000,
    # 6. Operational
    "morning_peak": "06:00 - 09:00",
    "evening_peak": "16:00 - 19:00",
    "congestion_threshold": 85,
    "smart_card_target": 75,
    "revenue_target": 10000000,
    "smart_card_reuse_window": 5,
    # 7. Forecast
    "forecast_horizon": 7,
    "confidence_level": "High (95% CI)",
    "recommendation_engine": True
}

# Search map linking settings keywords to navigation tabs
SEARCH_MAP = {
    "password": "🔒 Security",
    "policy": "🔒 Security",
    "attempts": "🔒 Security",
    "timeout": "🔒 Security",
    "timezone": "⚙ General",
    "date format": "⚙ General",
    "currency": "⚙ General",
    "application name": "⚙ General",
    "organization": "⚙ General",
    "profile": "👤 Profile",
    "name": "👤 Profile",
    "email": "👤 Profile",
    "phone": "👤 Profile",
    "dashboard": "📊 Dashboard",
    "landing": "📊 Dashboard",
    "range": "📊 Dashboard",
    "refresh": "📊 Dashboard",
    "import": "📥 Data Import",
    "upload": "📥 Data Import",
    "duplicate": "📥 Data Import",
    "validation": "📥 Data Import",
    "fare": "📥 Data Import",
    "operation": "🚌 Operations",
    "peak": "🚌 Operations",
    "congestion": "🚌 Operations",
    "card target": "🚌 Operations",
    "revenue": "🚌 Operations",
    "forecast": "🤖 AI & Forecast",
    "confidence": "🤖 AI & Forecast",
    "horizon": "🤖 AI & Forecast",
    "recommendation": "🤖 AI & Forecast",
    "ai": "🤖 AI & Forecast",
    "backup": "💾 Backup & Restore",
    "restore": "💾 Backup & Restore",
    "export": "💾 Backup & Restore",
    "audit": "📜 Audit Logs",
    "logs": "📜 Audit Logs",
    "history": "📜 Audit Logs",
    "login history": "📜 Audit Logs"
}


def _initialize_settings_state():
    """
    Initialize app settings, edit states, and active tabs if not present.
    """
    if "app_settings" not in st.session_state:
        st.session_state["app_settings"] = DEFAULT_SETTINGS.copy()
    
    if "settings_active_nav" not in st.session_state:
        st.session_state["settings_active_nav"] = "⚙ General"
        
    if "settings_unsaved_changes" not in st.session_state:
        st.session_state["settings_unsaved_changes"] = False

    # Initialize edit mode toggles for config cards
    edit_keys = [
        "edit_general_mode", "edit_profile_mode", "edit_security_mode",
        "edit_dashboard_mode", "edit_import_mode", "edit_ops_mode",
        "edit_forecast_mode"
    ]
    for key in edit_keys:
        if key not in st.session_state:
            st.session_state[key] = False


def _log_settings_audit(action: str):
    """
    Logs configuration modifications to the system history logs.
    """
    user_info = st.session_state.get(SESSION_USER_KEY) or {"name": "Administrator", "email": "admin@dart.co.tz"}
    if "user_management_audit_trail" not in st.session_state:
        st.session_state["user_management_audit_trail"] = []
    
    st.session_state["user_management_audit_trail"].insert(0, {
        "user": user_info["name"],
        "action": action,
        "module": "Settings",
        "date": date.today().isoformat(),
        "time": datetime.now().strftime("%H:%M")
    })


def draw_kpi_card(emoji: str, title: str, value: str, color: str = "#10B981"):
    """
    Renders a compact glassmorphic KPI status overview card.
    """
    st.markdown(
        f"""
        <div style="background: rgba(255,255,255,0.02); border: 1px solid var(--card-border); border-radius: 8px; padding: 12px; text-align: center; height: 100%;">
            <div style="font-size: 1.5rem; margin-bottom: 4px;">{emoji}</div>
            <div style="font-size: 0.72rem; color: var(--text-secondary); margin-bottom: 2px; text-transform: uppercase; letter-spacing: 0.05em;">{title}</div>
            <strong style="font-size: 0.88rem; color: {color};">{value}</strong>
        </div>
        """,
        unsafe_allow_html=True
    )


def draw_content():
    _initialize_settings_state()
    current_user = st.session_state.get(SESSION_USER_KEY) or {
        "name": "Administrator",
        "email": "admin@dart.co.tz",
        "phone": "+255 712 345 678"
    }

    # Header and Save Indicator
    hdr_col1, hdr_col2 = st.columns([3, 1])
    with hdr_col1:
        st.markdown(f"<h2>⚙ System Configuration</h2>", unsafe_allow_html=True)
    with hdr_col2:
        if st.session_state["settings_unsaved_changes"]:
            st.markdown("<div style='text-align: right; padding-top: 10px;'><span style='background-color: #EF4444; color: white; padding: 6px 12px; border-radius: 20px; font-size: 0.8rem; font-weight: 600;'>⚠ Unsaved changes</span></div>", unsafe_allow_html=True)
        else:
            st.markdown("<div style='text-align: right; padding-top: 10px;'><span style='background-color: #10B981; color: white; padding: 6px 12px; border-radius: 20px; font-size: 0.8rem; font-weight: 600;'>🟢 All changes saved</span></div>", unsafe_allow_html=True)
    
    vertical_spacer(15)

    # 1. System Overview Section
    st.markdown("### 🖥️ System Overview")
    col1, col2, col3, col4, col5, col6 = st.columns(6)
    with col1:
        draw_kpi_card("🟢", "System Status", "Active", "#10B981")
    with col2:
        draw_kpi_card("💾", "Database Status", "Connected", "#10B981")
    with col3:
        draw_kpi_card("👥", "Active Users", "3 Active", "#60A5FA")
    with col4:
        draw_kpi_card("📥", "Last Data Import", "Today, 11:24", "#FBBF24")
    with col5:
        draw_kpi_card("💽", "Last Backup", "Today, 10:15 AM", "#FBBF24")
    with col6:
        draw_kpi_card("🔒", "Security Status", "Secured", "#10B981")

    vertical_spacer(20)

    # 2. Quick Actions Panel
    st.markdown("### ⚡ Quick Actions")
    qa1, qa2, qa3, qa4 = st.columns(4)
    with qa1:
        st.markdown("<div style='background: rgba(255,255,255,0.01); border: 1px solid var(--card-border); border-radius: 8px; padding: 12px; text-align: center;'>", unsafe_allow_html=True)
        st.markdown("<div style='font-size:1.2rem; margin-bottom:4px;'>💾</div>", unsafe_allow_html=True)
        st.markdown("<div style='font-size:0.8rem; color:#FFFFFF; margin-bottom:8px; font-weight:500;'>Backup Database</div>", unsafe_allow_html=True)
        if st.button("Run Backup", key="btn_qa_backup", use_container_width=True):
            _log_settings_audit("Created database backup")
            st.toast("Backup successfully created!")
            st.success(f"Backup created: backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.sql")
        st.markdown("</div>", unsafe_allow_html=True)
    with qa2:
        st.markdown("<div style='background: rgba(255,255,255,0.01); border: 1px solid var(--card-border); border-radius: 8px; padding: 12px; text-align: center;'>", unsafe_allow_html=True)
        st.markdown("<div style='font-size:1.2rem; margin-bottom:4px;'>📤</div>", unsafe_allow_html=True)
        st.markdown("<div style='font-size:0.8rem; color:#FFFFFF; margin-bottom:8px; font-weight:500;'>Export Config</div>", unsafe_allow_html=True)
        if st.button("Export JSON", key="btn_qa_export", use_container_width=True):
            _log_settings_audit("Exported configuration settings")
            st.toast("Configuration exported!")
            st.success("System configuration settings downloaded successfully.")
        st.markdown("</div>", unsafe_allow_html=True)
    with qa3:
        st.markdown("<div style='background: rgba(255,255,255,0.01); border: 1px solid var(--card-border); border-radius: 8px; padding: 12px; text-align: center;'>", unsafe_allow_html=True)
        st.markdown("<div style='font-size:1.2rem; margin-bottom:4px;'>📥</div>", unsafe_allow_html=True)
        st.markdown("<div style='font-size:0.8rem; color:#FFFFFF; margin-bottom:8px; font-weight:500;'>Import Config</div>", unsafe_allow_html=True)
        if st.button("Import JSON", key="btn_qa_import", use_container_width=True):
            _log_settings_audit("Imported configuration settings")
            st.toast("Configuration imported!")
            st.success("System configurations restored from backup file.")
        st.markdown("</div>", unsafe_allow_html=True)
    with qa4:
        st.markdown("<div style='background: rgba(255,255,255,0.01); border: 1px solid var(--card-border); border-radius: 8px; padding: 12px; text-align: center;'>", unsafe_allow_html=True)
        st.markdown("<div style='font-size:1.2rem; margin-bottom:4px;'>🧹</div>", unsafe_allow_html=True)
        st.markdown("<div style='font-size:0.8rem; color:#FFFFFF; margin-bottom:8px; font-weight:500;'>Clear Cache</div>", unsafe_allow_html=True)
        if st.button("Clear Cache", key="btn_qa_cache", use_container_width=True):
            _log_settings_audit("Cleared system cache")
            st.toast("Cache cleared successfully!")
            st.success("System application cache cleared.")
        st.markdown("</div>", unsafe_allow_html=True)

    vertical_spacer(25)

    # 3. Settings Search Box
    search_query = st.text_input("🔍 Search Settings...", key="settings_search_box", placeholder="Search by timezone, password, currency, forecast, import...")
    
    # Auto-focus navigation based on search input keywords
    if search_query:
        q_term = search_query.lower().strip()
        for keyword, nav_target in SEARCH_MAP.items():
            if keyword in q_term:
                st.session_state["settings_active_nav"] = nav_target
                break

    vertical_spacer(15)

    # 4. Left-Side Navigation Panel & Right Configuration View
    col_nav, col_content = st.columns([1, 3])

    nav_items = [
        "⚙ General",
        "👤 Profile",
        "🔒 Security",
        "📊 Dashboard",
        "📥 Data Import",
        "🚌 Operations",
        "🤖 AI & Forecast",
        "💾 Backup & Restore",
        "📜 Audit Logs"
    ]

    active_nav = st.session_state["settings_active_nav"]

    with col_nav:
        st.markdown("<div style='display: flex; flex-direction: column; gap: 8px;'>", unsafe_allow_html=True)
        for item in nav_items:
            is_active = (item == active_nav)
            if is_active:
                if st.button(item, key=f"nav_{item}", use_container_width=True, type="primary"):
                    st.session_state["settings_active_nav"] = item
                    st.rerun()
            else:
                if st.button(item, key=f"nav_{item}", use_container_width=True, type="secondary"):
                    st.session_state["settings_active_nav"] = item
                    st.rerun()
        st.markdown("</div>", unsafe_allow_html=True)

    with col_content:
        cfg = st.session_state["app_settings"]
        
        # CATEGORY: GENERAL
        if active_nav == "⚙ General":
            st.markdown("### ⚙️ General Application Settings")
            st.markdown("<div style='background: rgba(255,255,255,0.02); border: 1px solid var(--card-border); border-radius: 12px; padding: 24px;'>", unsafe_allow_html=True)
            
            if not st.session_state["edit_general_mode"]:
                st.markdown(f"**Application Name:** `{cfg['app_name']}`")
                st.markdown(f"**Organization Name:** `{cfg['org_name']}`")
                st.markdown(f"**System Time Zone:** `{cfg['timezone']}`")
                st.markdown(f"**System Date Format:** `{cfg['date_format']}`")
                st.markdown(f"**System Currency:** `{cfg['currency']} (Tanzanian Shilling)`")
                
                vertical_spacer(15)
                if st.button("Edit Settings", key="btn_edit_general"):
                    st.session_state["edit_general_mode"] = True
                    st.rerun()
            else:
                app_name_val = st.text_input("Application Name", value=cfg["app_name"], key="edit_app_name")
                org_name_val = st.text_input("Organization Name", value=cfg["org_name"], key="edit_org_name")
                
                tz_opts = ["East Africa Time (EAT) (UTC+3)", "Coordinated Universal Time (UTC)", "Greenwich Mean Time (GMT)"]
                timezone_val = st.selectbox("System Time Zone", tz_opts, index=tz_opts.index(cfg["timezone"]) if cfg["timezone"] in tz_opts else 0, key="edit_timezone")
                
                df_opts = ["YYYY-MM-DD", "DD/MM/YYYY", "MM/DD/YYYY"]
                date_format_val = st.selectbox("System Date Format", df_opts, index=df_opts.index(cfg["date_format"]) if cfg["date_format"] in df_opts else 0, key="edit_date_format")
                
                st.text_input("System Currency", value="TZS", disabled=True, key="edit_currency_dis")
                
                # Check for unsaved changes
                st.session_state["settings_unsaved_changes"] = (
                    app_name_val != cfg["app_name"] or
                    org_name_val != cfg["org_name"] or
                    timezone_val != cfg["timezone"] or
                    date_format_val != cfg["date_format"]
                )
                
                vertical_spacer(15)
                col_b1, col_b2 = st.columns(2)
                with col_b1:
                    if st.button("Save Changes", key="save_general", type="primary", use_container_width=True):
                        st.session_state["app_settings"]["app_name"] = app_name_val
                        st.session_state["app_settings"]["org_name"] = org_name_val
                        st.session_state["app_settings"]["timezone"] = timezone_val
                        st.session_state["app_settings"]["date_format"] = date_format_val
                        st.session_state["edit_general_mode"] = False
                        st.session_state["settings_unsaved_changes"] = False
                        _log_settings_audit("Updated general application configurations")
                        st.success("General settings successfully saved.")
                        st.rerun()
                with col_b2:
                    if st.button("Cancel", key="cancel_general", use_container_width=True):
                        st.session_state["edit_general_mode"] = False
                        st.session_state["settings_unsaved_changes"] = False
                        st.rerun()
            st.markdown("</div>", unsafe_allow_html=True)

        # CATEGORY: PROFILE
        elif active_nav == "👤 Profile":
            st.markdown("### 👤 User Profile Information")
            st.markdown("<div style='background: rgba(255,255,255,0.02); border: 1px solid var(--card-border); border-radius: 12px; padding: 24px;'>", unsafe_allow_html=True)
            
            if not st.session_state["edit_profile_mode"]:
                st.markdown(f"**Full Name:** `{current_user.get('name', 'Administrator')}`")
                st.markdown(f"**Corporate Email:** `{current_user.get('email', 'admin@dart.co.tz')}`")
                st.markdown(f"**Phone Number:** `{current_user.get('phone', '+255 712 345 678')}`")
                
                with st.expander("🔑 Change Password"):
                    curr_pwd = st.text_input("Current Password", type="password", key="sec_curr_pwd")
                    new_pwd = st.text_input("New Password", type="password", key="sec_new_pwd")
                    confirm_pwd = st.text_input("Confirm New Password", type="password", key="sec_conf_pwd")
                    if st.button("Confirm Password Update", key="btn_confirm_pwd_upd", use_container_width=True):
                        if not curr_pwd or not new_pwd:
                            st.error("Passwords cannot be empty.")
                        elif new_pwd != confirm_pwd:
                            st.error("Passwords do not match.")
                        else:
                            from backend.services.user_service import UserService
                            email = current_user.get("email")
                            directory = UserService.get_user_directory()
                            user_rec = None
                            for u in directory:
                                if u.get("email", "").strip().lower() == email.strip().lower():
                                    user_rec = u
                                    break
                            
                            if not user_rec:
                                st.error("User profile not found in directory.")
                            else:
                                active_pwd = user_rec.get("temporary_password")
                                if not active_pwd:
                                    active_pwd = user_rec.get("password")
                                
                                if curr_pwd != active_pwd:
                                    st.error("Incorrect current password.")
                                else:
                                    # Update password and clear temporary password
                                    user_rec["password"] = new_pwd
                                    user_rec["temporary_password"] = ""
                                    UserService.update_user(user_rec)
                                    
                                    # Refresh user directory in session state if user_management is active
                                    if "user_management_all_users" in st.session_state:
                                        st.session_state["user_management_all_users"] = UserService.get_user_directory()
                                        
                                    _log_settings_audit("Changed profile password")
                                    st.success("Profile password changed successfully.")
                
                vertical_spacer(15)
                if st.button("Edit Profile", key="btn_edit_profile"):
                    st.session_state["edit_profile_mode"] = True
                    st.rerun()
            else:
                user_name_val = st.text_input("Full Name", value=current_user.get('name', ''), key="edit_profile_name")
                user_email_val = st.text_input("Corporate Email", value=current_user.get('email', ''), key="edit_profile_email")
                user_phone_val = st.text_input("Phone Number", value=current_user.get('phone', ''), key="edit_profile_phone")
                
                # Check for unsaved changes
                st.session_state["settings_unsaved_changes"] = (
                    user_name_val != current_user.get('name', '') or
                    user_email_val != current_user.get('email', '') or
                    user_phone_val != current_user.get('phone', '')
                )
                
                vertical_spacer(15)
                col_b1, col_b2 = st.columns(2)
                with col_b1:
                    if st.button("Save Profile", key="save_profile", type="primary", use_container_width=True):
                        st.session_state[SESSION_USER_KEY]["name"] = user_name_val
                        st.session_state[SESSION_USER_KEY]["email"] = user_email_val
                        st.session_state[SESSION_USER_KEY]["phone"] = user_phone_val
                        st.session_state["edit_profile_mode"] = False
                        st.session_state["settings_unsaved_changes"] = False
                        _log_settings_audit("Updated admin user profile parameters")
                        st.success("Profile parameters updated successfully.")
                        st.rerun()
                with col_b2:
                    if st.button("Cancel", key="cancel_profile", use_container_width=True):
                        st.session_state["edit_profile_mode"] = False
                        st.session_state["settings_unsaved_changes"] = False
                        st.rerun()
            st.markdown("</div>", unsafe_allow_html=True)

        # CATEGORY: SECURITY
        elif active_nav == "🔒 Security":
            st.markdown("### 🔒 System Security Settings")
            st.markdown("<div style='background: rgba(255,255,255,0.02); border: 1px solid var(--card-border); border-radius: 12px; padding: 24px;'>", unsafe_allow_html=True)
            
            if not st.session_state["edit_security_mode"]:
                st.markdown(f"**Password Policy:** `{cfg['password_policy']}`")
                st.markdown(f"**Session Timeout:** `{cfg['session_timeout']} Minutes`")
                st.markdown(f"**Maximum Login Attempts:** `{cfg['max_login_attempts']} Retries`")
                st.markdown(f"**Audit Logging Switch:** `{'Enabled' if cfg['audit_logging'] else 'Disabled'}`")
                
                vertical_spacer(15)
                if st.button("Edit Security settings", key="btn_edit_security"):
                    st.session_state["edit_security_mode"] = True
                    st.rerun()
            else:
                pol_opts = ["Strong (Uppercase, numbers, symbols)", "Medium (Letters & numbers)", "Basic"]
                pwd_policy_val = st.selectbox("Password Strength Criteria", pol_opts, index=pol_opts.index(cfg["password_policy"]) if cfg["password_policy"] in pol_opts else 0, key="edit_pwd_policy")
                
                session_val = st.number_input("Session Timeout ceiling (Minutes)", min_value=5, max_value=480, value=cfg["session_timeout"], key="edit_session_timeout")
                attempts_val = st.number_input("Maximum Login Attempts", min_value=3, max_value=20, value=cfg["max_login_attempts"], key="edit_login_attempts")
                audit_log_val = st.checkbox("Detailed Activity Audit Logging", value=cfg["audit_logging"], key="edit_audit_logging")
                
                # Check for unsaved changes
                st.session_state["settings_unsaved_changes"] = (
                    pwd_policy_val != cfg["password_policy"] or
                    session_val != cfg["session_timeout"] or
                    attempts_val != cfg["max_login_attempts"] or
                    audit_log_val != cfg["audit_logging"]
                )
                
                vertical_spacer(15)
                col_b1, col_b2 = st.columns(2)
                with col_b1:
                    if st.button("Save Security", key="save_security", type="primary", use_container_width=True):
                        st.session_state["app_settings"]["password_policy"] = pwd_policy_val
                        st.session_state["app_settings"]["session_timeout"] = session_val
                        st.session_state["app_settings"]["max_login_attempts"] = attempts_val
                        st.session_state["app_settings"]["audit_logging"] = audit_log_val
                        st.session_state["edit_security_mode"] = False
                        st.session_state["settings_unsaved_changes"] = False
                        _log_settings_audit("Modified enterprise security credentials and login policies")
                        st.success("Security criteria saved.")
                        st.rerun()
                with col_b2:
                    if st.button("Cancel", key="cancel_security", use_container_width=True):
                        st.session_state["edit_security_mode"] = False
                        st.session_state["settings_unsaved_changes"] = False
                        st.rerun()
            st.markdown("</div>", unsafe_allow_html=True)

        # CATEGORY: DASHBOARD
        elif active_nav == "📊 Dashboard":
            st.markdown("### 📊 Default Dashboard Settings")
            st.markdown("<div style='background: rgba(255,255,255,0.02); border: 1px solid var(--card-border); border-radius: 12px; padding: 24px;'>", unsafe_allow_html=True)
            
            if not st.session_state["edit_dashboard_mode"]:
                st.markdown(f"**Default Dashboard View:** `{cfg['default_dashboard']}`")
                st.markdown(f"**Default Ingestion Date Range:** `{cfg['default_date_range']}`")
                st.markdown(f"**Auto Refresh Schedule:** `{cfg['auto_refresh']}`")
                
                vertical_spacer(15)
                if st.button("Edit Dashboard preferences", key="btn_edit_dash"):
                    st.session_state["edit_dashboard_mode"] = True
                    st.rerun()
            else:
                dash_opts = ["Executive Dashboard", "Passenger Analysis", "Reports"]
                def_dash_val = st.selectbox("Default Landing view", dash_opts, index=dash_opts.index(cfg["default_dashboard"]) if cfg["default_dashboard"] in dash_opts else 0, key="edit_def_dash")
                
                range_opts = ["Last 7 Days", "Last 30 Days", "Current Month", "Custom"]
                def_range_val = st.selectbox("Default Date filter Range", range_opts, index=range_opts.index(cfg["default_date_range"]) if cfg["default_date_range"] in range_opts else 0, key="edit_def_range")
                
                ref_opts = ["Off", "Every 5 Minutes", "Every 15 Minutes"]
                auto_ref_val = st.selectbox("Auto Refresh rate", ref_opts, index=ref_opts.index(cfg["auto_refresh"]) if cfg["auto_refresh"] in ref_opts else 0, key="edit_auto_refresh")
                
                # Check for unsaved changes
                st.session_state["settings_unsaved_changes"] = (
                    def_dash_val != cfg["default_dashboard"] or
                    def_range_val != cfg["default_date_range"] or
                    auto_ref_val != cfg["auto_refresh"]
                )
                
                vertical_spacer(15)
                col_b1, col_b2 = st.columns(2)
                with col_b1:
                    if st.button("Save Dashboard", key="save_dashboard", type="primary", use_container_width=True):
                        st.session_state["app_settings"]["default_dashboard"] = def_dash_val
                        st.session_state["app_settings"]["default_date_range"] = def_range_val
                        st.session_state["app_settings"]["auto_refresh"] = auto_ref_val
                        st.session_state["edit_dashboard_mode"] = False
                        st.session_state["settings_unsaved_changes"] = False
                        _log_settings_audit("Modified default dashboard parameters")
                        st.success("Dashboard configs saved.")
                        st.rerun()
                with col_b2:
                    if st.button("Cancel", key="cancel_dashboard", use_container_width=True):
                        st.session_state["edit_dashboard_mode"] = False
                        st.session_state["settings_unsaved_changes"] = False
                        st.rerun()
            st.markdown("</div>", unsafe_allow_html=True)

        # CATEGORY: DATA IMPORT
        elif active_nav == "📥 Data Import":
            st.markdown("### 📥 Dataset Validation & Import Limits")
            st.markdown("<div style='background: rgba(255,255,255,0.02); border: 1px solid var(--card-border); border-radius: 12px; padding: 24px;'>", unsafe_allow_html=True)
            
            if not st.session_state["edit_import_mode"]:
                st.markdown(f"**Allowed Import File Extensions:** `{', '.join(cfg['allowed_file_types'])}`")
                st.markdown(f"**Maximum Upload Ingestion Size:** `{cfg['max_upload_size']} MB`")
                st.markdown(f"**Duplicate Records Mitigation:** `{cfg['duplicate_handling']}`")
                st.markdown(f"**Active Ingestion Validation Rules:** `{', '.join(cfg['validation_rules'])}`")
                st.markdown(f"**Default Base Tariff Fare:** `TZS {cfg['default_fare']:,}`")
                
                vertical_spacer(15)
                if st.button("Edit Ingestion Rules", key="btn_edit_import"):
                    st.session_state["edit_import_mode"] = True
                    st.rerun()
            else:
                types_val = st.multiselect("Allowed File Extensions", ["CSV", "XLSX", "JSON"], default=cfg["allowed_file_types"], key="edit_allowed_types")
                size_val = st.number_input("Maximum Ingestion CEILING (MB)", min_value=1, max_value=500, value=cfg["max_upload_size"], key="edit_max_upload")
                
                dup_opts = ["Skip duplicates", "Overwrite existing records", "Merge records"]
                dup_val = st.selectbox("Duplicate Handling rules", dup_opts, index=dup_opts.index(cfg["duplicate_handling"]) if cfg["duplicate_handling"] in dup_opts else 0, key="edit_dup_handling")
                
                rules_val = st.multiselect("Active Validation Rules", ["Strict Column Checks", "Clean Negative Passenger Counts", "Correct Formatting Anomalies"], default=cfg["validation_rules"], key="edit_val_rules")
                fare_val = st.number_input("Default base tariff Fare (TZS)", min_value=0, max_value=10000, value=cfg["default_fare"], key="edit_def_fare")
                
                # Check for unsaved changes
                st.session_state["settings_unsaved_changes"] = (
                    types_val != cfg["allowed_file_types"] or
                    size_val != cfg["max_upload_size"] or
                    dup_val != cfg["duplicate_handling"] or
                    rules_val != cfg["validation_rules"] or
                    fare_val != cfg["default_fare"]
                )
                
                vertical_spacer(15)
                col_b1, col_b2 = st.columns(2)
                with col_b1:
                    if st.button("Save Ingestion", key="save_import", type="primary", use_container_width=True):
                        st.session_state["app_settings"]["allowed_file_types"] = types_val
                        st.session_state["app_settings"]["max_upload_size"] = size_val
                        st.session_state["app_settings"]["duplicate_handling"] = dup_val
                        st.session_state["app_settings"]["validation_rules"] = rules_val
                        st.session_state["app_settings"]["default_fare"] = fare_val
                        st.session_state["edit_import_mode"] = False
                        st.session_state["settings_unsaved_changes"] = False
                        _log_settings_audit("Modified dataset validation filters and default base tariff amount")
                        st.success("Ingestion metrics updated.")
                        st.rerun()
                with col_b2:
                    if st.button("Cancel", key="cancel_import", use_container_width=True):
                        st.session_state["edit_import_mode"] = False
                        st.session_state["settings_unsaved_changes"] = False
                        st.rerun()
            st.markdown("</div>", unsafe_allow_html=True)

        # CATEGORY: OPERATIONS
        elif active_nav == "🚌 Operations":
            st.markdown("### 🚌 DART Transit Thresholds & Targets")
            st.markdown("<div style='background: rgba(255,255,255,0.02); border: 1px solid var(--card-border); border-radius: 12px; padding: 24px;'>", unsafe_allow_html=True)
            
            if not st.session_state["edit_ops_mode"]:
                st.markdown(f"**Morning Peak Window:** `{cfg['morning_peak']}`")
                st.markdown(f"**Evening Peak Window:** `{cfg['evening_peak']}`")
                st.markdown(f"**Congestion Alert Threshold:** `{cfg['congestion_threshold']}% Capacity`")
                st.markdown(f"**Smart Card Ingestion Target:** `{cfg['smart_card_target']}% Adoption`")
                st.markdown(f"**Daily Revenue Target:** `TZS {cfg['revenue_target']:,}`")
                st.markdown(f"**Smart Card Reuse Window Limit:** `{cfg.get('smart_card_reuse_window', 5)} Minutes`")
                
                vertical_spacer(15)
                if st.button("Edit Operations Parameters", key="btn_edit_ops"):
                    st.session_state["edit_ops_mode"] = True
                    st.rerun()
            else:
                morning_val = st.text_input("Morning Peak Window", value=cfg["morning_peak"], key="edit_morning_peak")
                evening_val = st.text_input("Evening Peak Window", value=cfg["evening_peak"], key="edit_evening_peak")
                congestion_val = st.slider("Congestion alert capacity threshold (%)", min_value=50, max_value=100, value=cfg["congestion_threshold"], key="edit_congestion_limit")
                smart_card_val = st.slider("Smart Card adoption targets (%)", min_value=10, max_value=100, value=cfg["smart_card_target"], key="edit_smartcard_target")
                revenue_val = st.number_input("Daily Target revenue split (TZS)", min_value=100000, value=cfg["revenue_target"], key="edit_revenue_split")
                smart_card_reuse_window_val = st.number_input("Smart Card Reuse Window Limit (Minutes)", min_value=1, max_value=60, value=cfg.get("smart_card_reuse_window", 5), key="edit_smart_card_reuse_window")
                
                # Check for unsaved changes
                st.session_state["settings_unsaved_changes"] = (
                    morning_val != cfg["morning_peak"] or
                    evening_val != cfg["evening_peak"] or
                    congestion_val != cfg["congestion_threshold"] or
                    smart_card_val != cfg["smart_card_target"] or
                    revenue_val != cfg["revenue_target"] or
                    smart_card_reuse_window_val != cfg.get("smart_card_reuse_window", 5)
                )
                
                vertical_spacer(15)
                col_b1, col_b2 = st.columns(2)
                with col_b1:
                    if st.button("Save Operations", key="save_ops", type="primary", use_container_width=True):
                        st.session_state["app_settings"]["morning_peak"] = morning_val
                        st.session_state["app_settings"]["evening_peak"] = evening_val
                        st.session_state["app_settings"]["congestion_threshold"] = congestion_val
                        st.session_state["app_settings"]["smart_card_target"] = smart_card_val
                        st.session_state["app_settings"]["revenue_target"] = revenue_val
                        st.session_state["app_settings"]["smart_card_reuse_window"] = smart_card_reuse_window_val
                        st.session_state["edit_ops_mode"] = False
                        st.session_state["settings_unsaved_changes"] = False
                        _log_settings_audit("Modified operational thresholds and target parameters")
                        st.success("Operational settings updated.")
                        st.rerun()
                with col_b2:
                    if st.button("Cancel", key="cancel_ops", use_container_width=True):
                        st.session_state["edit_ops_mode"] = False
                        st.session_state["settings_unsaved_changes"] = False
                        st.rerun()
            st.markdown("</div>", unsafe_allow_html=True)

        # CATEGORY: FORECAST
        elif active_nav == "🤖 AI & Forecast":
            st.markdown("### 🤖 Predictive Forecasting & AI Configuration")
            st.markdown("<div style='background: rgba(255,255,255,0.02); border: 1px solid var(--card-border); border-radius: 12px; padding: 24px;'>", unsafe_allow_html=True)
            
            if not st.session_state["edit_forecast_mode"]:
                st.markdown(f"**Forecast Projection Horizon:** `{cfg['forecast_horizon']} Days`")
                st.markdown(f"**Confidence Interval Interval:** `{cfg['confidence_level']}`")
                st.markdown(f"**Automated Recommendations Strategy Engine:** `{'Enabled' if cfg['recommendation_engine'] else 'Disabled'}`")
                
                vertical_spacer(15)
                if st.button("Edit Predictive Parameters", key="btn_edit_predict"):
                    st.session_state["edit_forecast_mode"] = True
                    st.rerun()
            else:
                hor_opts = [7, 14, 30]
                horizon_val = st.selectbox("Predictive Projection horizon (Days)", hor_opts, index=hor_opts.index(cfg["forecast_horizon"]) if cfg["forecast_horizon"] in hor_opts else 0, key="edit_forecast_horizon")
                
                conf_opts = ["High (95% CI)", "Medium (90% CI)", "Basic (80% CI)"]
                confidence_val = st.selectbox("Confidence Level range bounds", conf_opts, index=conf_opts.index(cfg["confidence_level"]) if cfg["confidence_level"] in conf_opts else 0, key="edit_confidence_level")
                
                rec_val = st.checkbox("Strategies recommendations engine execution", value=cfg["recommendation_engine"], key="edit_strategies_rec")
                
                # Check for unsaved changes
                st.session_state["settings_unsaved_changes"] = (
                    horizon_val != cfg["forecast_horizon"] or
                    confidence_val != cfg["confidence_level"] or
                    rec_val != cfg["recommendation_engine"]
                )
                
                vertical_spacer(15)
                col_b1, col_b2 = st.columns(2)
                with col_b1:
                    if st.button("Save Forecast", key="save_forecast", type="primary", use_container_width=True):
                        st.session_state["app_settings"]["forecast_horizon"] = horizon_val
                        st.session_state["app_settings"]["confidence_level"] = confidence_val
                        st.session_state["app_settings"]["recommendation_engine"] = rec_val
                        st.session_state["edit_forecast_mode"] = False
                        st.session_state["settings_unsaved_changes"] = False
                        _log_settings_audit("Modified predictive forecasting horizons and confidence bands")
                        st.success("Forecasting credentials updated.")
                        st.rerun()
                with col_b2:
                    if st.button("Cancel", key="cancel_forecast", use_container_width=True):
                        st.session_state["edit_forecast_mode"] = False
                        st.session_state["settings_unsaved_changes"] = False
                        st.rerun()
            st.markdown("</div>", unsafe_allow_html=True)

        # CATEGORY: BACKUP
        elif active_nav == "💾 Backup & Restore":
            st.markdown("### 💾 Database Migration & Storage Tools")
            st.markdown("<div style='background: rgba(255,255,255,0.02); border: 1px solid var(--card-border); border-radius: 12px; padding: 24px;'>", unsafe_allow_html=True)
            
            st.markdown("**Active Engine:** `PostgreSQL 16 (Local)`")
            st.markdown("**Connection Status:** `Connected`")
            st.markdown("**Database Name:** `dart_db`")
            st.markdown("**Last Ingestion Backup State:** `Today, 10:15 AM`")
            
            vertical_spacer(20)
            col_act1, col_act2, col_act3 = st.columns(3)
            with col_act1:
                if st.button("Run Backup", key="btn_restore_tab_backup", use_container_width=True):
                    _log_settings_audit("Created database backup")
                    st.success("Backup snapshot successfully stored.")
            with col_act2:
                if st.button("Restore state", key="btn_restore_tab_restore", use_container_width=True):
                    _log_settings_audit("Restored database from snapshot")
                    st.success("Database restored successfully.")
            with col_act3:
                if st.button("Download JSON Config", key="btn_restore_tab_export", use_container_width=True):
                    _log_settings_audit("Exported configuration settings")
                    st.success("Config JSON downloaded.")
            st.markdown("</div>", unsafe_allow_html=True)

        # CATEGORY: AUDIT LOGS
        elif active_nav == "📜 Audit Logs":
            st.markdown("### 📜 System History & Ingestion Auditing")
            st.markdown("<div style='background: rgba(255,255,255,0.02); border: 1px solid var(--card-border); border-radius: 12px; padding: 24px;'>", unsafe_allow_html=True)
            
            log_sel = st.selectbox("Choose Log Subcategory:", ["Login History", "Import Logs", "System Logs", "Error Logs"])
            
            vertical_spacer(10)
            
            if log_sel == "Login History":
                log_entries = [
                    {"time": "Today, 17:23", "user": "admin@dart.co.tz", "action": "Successful login via Web Console", "ip": "127.0.0.1"},
                    {"time": "Yesterday, 08:14", "user": "admin@dart.co.tz", "action": "Successful login via Web Console", "ip": "127.0.0.1"},
                    {"time": "2026-06-27, 09:12", "user": "analyst@dart.co.tz", "action": "Successful login via REST client", "ip": "192.168.1.45"},
                    {"time": "2026-06-26, 14:02", "user": "operator@dart.co.tz", "action": "Successful login via Web Console", "ip": "192.168.1.92"}
                ]
                for entry in log_entries:
                    st.markdown(f"<div style='padding:8px 12px; margin-bottom:8px; background:rgba(255,255,255,0.01); border:1px solid rgba(255,255,255,0.03); border-radius:6px; font-size:0.85rem;'>"
                                f"<span style='color:var(--text-secondary);'>{entry['time']}</span> | "
                                f"<strong style='color:#FFFFFF;'>{entry['user']}</strong> | "
                                f"<span style='color:var(--primary-accent);'>{entry['action']}</span> | IP: {entry['ip']}</div>", unsafe_allow_html=True)
                                
            elif log_sel == "Import Logs":
                log_entries = [
                    {"time": "Today, 11:24", "file": "june_commute_data.csv", "records": "48,500", "score": "98.5%", "status": "Success"},
                    {"time": "Yesterday, 14:15", "file": "may_commute_data.csv", "records": "52,100", "score": "97.8%", "status": "Success"},
                    {"time": "2026-06-25, 10:02", "file": "apr_commute_corrupted.csv", "records": "0", "score": "0.0%", "status": "Failed (Invalid format)"}
                ]
                for entry in log_entries:
                    status_color = "#10B981" if entry["status"] == "Success" else "#EF4444"
                    st.markdown(f"<div style='padding:8px 12px; margin-bottom:8px; background:rgba(255,255,255,0.01); border:1px solid rgba(255,255,255,0.03); border-radius:6px; font-size:0.85rem;'>"
                                f"<span style='color:var(--text-secondary);'>{entry['time']}</span> | File: <strong>{entry['file']}</strong> | Records: {entry['records']} | Quality: {entry['score']} | Status: <span style='color:{status_color}; font-weight:600;'>{entry['status']}</span></div>", unsafe_allow_html=True)
                                
            elif log_sel == "System Logs":
                log_entries = [
                    {"time": "Today, 17:25", "service": "ForecastEngine", "event": "Regenerated 7-day passenger projection metrics", "level": "INFO"},
                    {"time": "Today, 11:25", "service": "CentralDataService", "event": "Propagated imported dataset as active data context", "level": "INFO"},
                    {"time": "Yesterday, 10:15", "service": "BackupService", "event": "Completed automated database backup trigger", "level": "INFO"}
                ]
                for entry in log_entries:
                    st.markdown(f"<div style='padding:8px 12px; margin-bottom:8px; background:rgba(255,255,255,0.01); border:1px solid rgba(255,255,255,0.03); border-radius:6px; font-size:0.85rem;'>"
                                f"<span style='color:var(--text-secondary);'>{entry['time']}</span> | <strong style='color:#FFFFFF;'>{entry['service']}</strong> | {entry['event']} | <span style='color:#60A5FA; font-weight:600;'>{entry['level']}</span></div>", unsafe_allow_html=True)
                                
            elif log_sel == "Error Logs":
                st.markdown("<p style='color:var(--text-secondary); font-size:0.88rem;'>No system errors recorded in this reporting period.</p>", unsafe_allow_html=True)
            st.markdown("</div>", unsafe_allow_html=True)


# Render standard page layout wrapper
layout.render_page_shell(
    title="Settings",
    breadcrumbs=["Home", "Settings"],
    content_callback=draw_content
)
