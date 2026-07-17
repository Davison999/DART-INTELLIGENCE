import streamlit as st
import pandas as pd
from datetime import date, datetime, timedelta

from backend.authentication.auth import AuthenticationManager
from backend.services.user_service import UserService
from frontend.components import buttons, cards, empty_state, forms, layout, modal, table_factory

ROLE_OPTIONS = ["Administrator", "Operations Manager", "Data Analyst", "Report Viewer"]
STATUS_OPTIONS = ["Active", "Pending", "Disabled", "Locked"]
SORT_KEYS = {
    "Full Name": "name",
    "Corporate Email": "email",
    "Department": "department",
    "Role": "role",
    "Account Status": "status",
    "Last Login": "last_login_date",
    "Date Created": "date_created"
}


def _initialize_session_state():
    if "user_management_all_users" not in st.session_state:
        st.session_state["user_management_all_users"] = UserService.get_user_directory()
    if "user_management_audit_trail" not in st.session_state:
        st.session_state["user_management_audit_trail"] = [
            {
                "user": "Corporate Admin",
                "action": "Logged In",
                "module": "Authentication",
                "date": date.today().isoformat(),
                "time": datetime.now().strftime("%H:%M")
            },
            {
                "user": "Corporate Admin",
                "action": "Created user Analytics Specialist",
                "module": "User Management",
                "date": (date.today() - timedelta(days=16)).isoformat(),
                "time": "09:12"
            },
            {
                "user": "Operations Lead",
                "action": "Generated Executive Report",
                "module": "Executive Reporting Center",
                "date": (date.today() - timedelta(days=5)).isoformat(),
                "time": "14:22"
            },
            {
                "user": "Data Analyst",
                "action": "Imported Passenger Dataset",
                "module": "Data Import & Validation",
                "date": (date.today() - timedelta(days=2)).isoformat(),
                "time": "11:08"
            }
        ]
    if "user_management_selected_email" not in st.session_state:
        st.session_state["user_management_selected_email"] = None
    for modal_key in [
        "modal_create_user",
        "modal_view_user",
        "modal_edit_user",
        "modal_reset_password",
        "modal_change_status",
        "modal_delete_user",
        "modal_view_audit"
    ]:
        if modal_key not in st.session_state:
            st.session_state[modal_key] = False
    if "user_management_sort_column" not in st.session_state:
        st.session_state["user_management_sort_column"] = "Full Name"
    if "user_management_sort_asc" not in st.session_state:
        st.session_state["user_management_sort_asc"] = True
    if "user_management_page" not in st.session_state:
        st.session_state["user_management_page"] = 1


def _get_current_user_email() -> str:
    return AuthenticationManager.get_current_user().get("email", "system@dart.co.tz")


def _log_audit(action: str, module: str, target_email: str = None):
    actor = AuthenticationManager.get_current_user().get("name", "System Admin")
    entry = {
        "user": actor,
        "action": action if not target_email else f"{action}: {target_email}",
        "module": module,
        "date": date.today().isoformat(),
        "time": datetime.now().strftime("%H:%M")
    }
    st.session_state["user_management_audit_trail"].insert(0, entry)


def _get_user_dataframe() -> pd.DataFrame:
    df = pd.DataFrame(st.session_state["user_management_all_users"])
    if "department" not in df.columns:
        df["department"] = "General Management"
    if "date_created" not in df.columns:
        df["date_created"] = date.today().isoformat()
    if "last_login_date" not in df.columns:
        df["last_login_date"] = df["last_login"].apply(
            lambda x: date.today().isoformat() if isinstance(x, str) and x.startswith("Today") else (
                (date.today() - timedelta(days=1)).isoformat() if isinstance(x, str) and x.startswith("Yesterday") else "1970-01-01"
            )
        )
    return df


def _find_user(email: str) -> dict:
    for user in st.session_state["user_management_all_users"]:
        if user["email"].lower() == email.lower():
            return user
    return {}


def _open_modal(modal_key: str, email: str):
    st.session_state["user_management_selected_email"] = email
    for key in [
        "modal_view_user",
        "modal_edit_user",
        "modal_reset_password",
        "modal_change_status",
        "modal_delete_user",
        "modal_view_audit",
    ]:
        st.session_state[key] = False
    st.session_state[modal_key] = True
    st.rerun()


def _save_user_record(updated_record: dict):
    saved_record = UserService.update_user(updated_record)
    st.session_state["user_management_all_users"] = UserService.get_user_directory()
    return saved_record


def _delete_user_record(email: str):
    deleted = UserService.delete_user(email)
    st.session_state["user_management_all_users"] = UserService.get_user_directory()
    return deleted


def _build_status_badge(status: str) -> str:
    mapping = {
        "Active": ("#10B981", "🟢"),
        "Pending": ("#F59E0B", "🟡"),
        "Disabled": ("#EF4444", "🔴"),
        "Locked": ("#9CA3AF", "⚪")
    }
    color, symbol = mapping.get(status, ("#6B7280", "⚪"))
    return f"<span style='display:inline-flex; align-items:center; gap:8px; padding: 6px 12px; border-radius: 999px; background:{color}20; color:{color}; font-size:0.82rem; font-weight:700;'>{symbol}{status}</span>"


def _render_role_permissions():
    st.markdown("<div style='display:grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap: 18px; margin-top: 28px;'>", unsafe_allow_html=True)
    for role in ROLE_OPTIONS:
        role_data = UserService.get_role_permissions(role)
        module_html = "".join(
            f"<li style='margin-bottom: 8px; color: var(--text-secondary); font-size:0.9rem;'>{module}</li>"
            for module in role_data.get("modules", [])
        )
        cards.render_glass_card(
            role,
            f"<div style='font-size:0.92rem; line-height:1.75; color: var(--text-secondary);'>"
            f"<p style='margin:0 0 12px 0; color: var(--text-primary); font-weight:600;'>Accessible Modules</p>"
            f"<ul style='margin:0; padding-left: 18px;'>{module_html}</ul>"
            f"</div>"
        )
    st.markdown("</div>", unsafe_allow_html=True)


def _render_summary_cards(df: pd.DataFrame):
    role_counts = {
        "Administrator": int((df["role"] == "Administrator").sum()),
        "Operations Manager": int((df["role"] == "Operations Manager").sum()),
        "Data Analyst": int((df["role"] == "Data Analyst").sum()),
        "Report Viewer": int((df["role"] == "Report Viewer").sum())
    }
    active_count = int((df["status"] == "Active").sum())
    disabled_count = int((df["status"] == "Disabled").sum())
    active_sessions = int(
        df[(df["status"] == "Active") & (df["last_login_date"] == date.today().isoformat())].shape[0]
    )
    st.markdown("<div style='display:grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 18px; margin-bottom: 24px;'>", unsafe_allow_html=True)
    cards.kpi_card("Total Users", f"{len(df)}", "+8% MoM", "up", icon_name="users")
    cards.kpi_card("Active Users", f"{active_count}", "+4%", "up", icon_name="users")
    cards.kpi_card("Disabled Users", f"{disabled_count}", "-12%", "down", icon_name="users")
    cards.kpi_card("Active Sessions", f"{active_sessions}", "Live", "up", icon_name="users")
    cards.kpi_card("Administrators", f"{role_counts['Administrator']}", "Stable", "up", icon_name="users")
    cards.kpi_card("Operations Managers", f"{role_counts['Operations Manager']}", "+1", "up", icon_name="users")
    cards.kpi_card("Data Analysts", f"{role_counts['Data Analyst']}", "+2", "up", icon_name="users")
    cards.kpi_card("Report Viewers", f"{role_counts['Report Viewer']}", "New", "up", icon_name="users")
    st.markdown("</div>", unsafe_allow_html=True)


def _render_audit_summary():
    audit_entries = st.session_state.get("user_management_audit_trail", [])
    total_actions = len(audit_entries)
    critical_actions = sum(1 for entry in audit_entries if any(keyword in entry["action"].lower() for keyword in ["delete", "reset password", "force password", "status changed", "deleted"]))
    user_updates = sum(1 for entry in audit_entries if "updated" in entry["action"].lower())
    new_users = sum(1 for entry in audit_entries if "created" in entry["action"].lower())

    st.markdown("<div style='display:grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 18px; margin-bottom: 22px;'>", unsafe_allow_html=True)
    cards.kpi_card("Audit Events", f"{total_actions}", "Last 30 days", "up", icon_name="users")
    cards.kpi_card("Security Actions", f"{critical_actions}", "Flagged", "down", icon_name="users")
    cards.kpi_card("Profile Updates", f"{user_updates}", "Monitored", "up", icon_name="users")
    cards.kpi_card("New Accounts", f"{new_users}", "Tracked", "up", icon_name="users")
    st.markdown("</div>", unsafe_allow_html=True)


def _get_department_options(df: pd.DataFrame) -> list[str]:
    departments = sorted(df["department"].dropna().unique().tolist())
    return ["All Departments"] + departments if departments else ["All Departments"]


def _get_filtered_user_list(df: pd.DataFrame, search: str, role: str, department: str, status: str, login_range: tuple[date, date]) -> pd.DataFrame:
    filtered = df.copy()
    if search:
        mask = filtered[["name", "email", "department", "role", "status"]].astype(str).apply(
            lambda row: row.str.contains(search, case=False, na=False), axis=1
        ).any(axis=1)
        filtered = filtered[mask]
    if role != "All Roles":
        filtered = filtered[filtered["role"] == role]
    if department != "All Departments":
        filtered = filtered[filtered["department"] == department]
    if status != "All Status":
        filtered = filtered[filtered["status"] == status]
    if login_range and len(login_range) == 2:
        start_date, end_date = login_range
        try:
            converted = pd.to_datetime(filtered["last_login_date"], errors="coerce")
            filtered = filtered[converted.between(pd.to_datetime(start_date), pd.to_datetime(end_date), inclusive="both")]
        except Exception:
            pass
    return filtered


def _render_user_table(df: pd.DataFrame):
    if df.empty:
        st.markdown(
            '<div class="glass-card" style="text-align:center; padding:40px 24px !important;">'
            '<h3 style="margin:0 0 10px 0; color:#FFFFFF; font-size:1.35rem; font-weight:700;">No user accounts have been created yet.</h3>'
            '<p style="margin:0 auto; color:var(--text-secondary); max-width:520px; font-size:0.95rem; line-height:1.6;">Create your first user to begin managing access, monitoring activity, and enforcing enterprise governance.</p>'
            '</div>',
            unsafe_allow_html=True
        )
        return

    page_size = 6
    current_page = st.session_state["user_management_page"]
    total_pages = max(1, (len(df) + page_size - 1) // page_size)
    current_page = min(max(current_page, 1), total_pages)
    st.session_state["user_management_page"] = current_page

    header_cols = st.columns([2.0, 2.2, 1.6, 1.5, 1.4, 1.4, 1.1, 2.0])
    headers = ["Full Name", "Corporate Email", "Department", "Role", "Status", "Last Login", "Created", "Actions"]
    for col, title in zip(header_cols, headers):
        col.markdown(f"<span style='color:var(--text-secondary); font-size:0.78rem; letter-spacing:0.04em; text-transform:uppercase; font-weight:700;'>{title}</span>", unsafe_allow_html=True)

    current_user_email = _get_current_user_email().lower()
    page_df = df.iloc[(current_page - 1) * page_size: current_page * page_size]
    for _, row in page_df.iterrows():
        row_cols = st.columns([2.0, 2.2, 1.6, 1.5, 1.4, 1.4, 1.1, 2.0])
        with row_cols[0]:
            st.markdown(f"<div style='color:#FFFFFF; font-weight:600;'>{row['name']}</div>\n<div style='color:var(--text-secondary); font-size:0.9rem;'>{row['department']}</div>", unsafe_allow_html=True)
        with row_cols[1]:
            st.markdown(f"<div style='color:#FFFFFF;'>{row['email']}</div>", unsafe_allow_html=True)
        with row_cols[2]:
            st.markdown(f"<div style='color:#FFFFFF;'>{row['department']}</div>", unsafe_allow_html=True)
        with row_cols[3]:
            st.markdown(f"<div style='color:#FFFFFF;'>{row['role']}</div>", unsafe_allow_html=True)
        with row_cols[4]:
            st.markdown(_build_status_badge(row['status']), unsafe_allow_html=True)
        with row_cols[5]:
            st.markdown(f"<div style='color:#FFFFFF;'>{row['last_login']}</div>", unsafe_allow_html=True)
        with row_cols[6]:
            st.markdown(f"<div style='color:var(--text-secondary); font-size:0.9rem;'>{row['date_created']}</div>", unsafe_allow_html=True)
        with row_cols[7]:
            is_self = row['email'].lower() == current_user_email
            with st.popover("⋮", use_container_width=True):
                if st.button("👁 View Profile", key=f"v_prof_{row['email']}", use_container_width=True):
                    _open_modal("modal_view_user", row['email'])
                if st.button("✏ Edit User", key=f"e_user_{row['email']}", use_container_width=True):
                    _open_modal("modal_edit_user", row['email'])
                if st.button("🔑 Reset Password", key=f"r_pass_{row['email']}", use_container_width=True):
                    _open_modal("modal_reset_password", row['email'])

                status_label = "✅ Enable Account" if row['status'] == "Disabled" else "🚫 Disable Account"
                if st.button(status_label, key=f"t_status_{row['email']}", use_container_width=True):
                    _open_modal("modal_change_status", row['email'])

                if st.button("🗑 Delete User", key=f"del_user_{row['email']}", disabled=is_self, use_container_width=True):
                    _open_modal("modal_delete_user", row['email'])

                if st.button("📋 View Audit History", key=f"v_audit_{row['email']}", use_container_width=True):
                    _open_modal("modal_view_audit", row['email'])

    footer_cols = st.columns([2, 6, 2])
    with footer_cols[0]:
        if buttons.secondary_button("◀ Prev", key="um_prev_page") and current_page > 1:
            st.session_state["user_management_page"] = current_page - 1
            st.rerun()
    with footer_cols[1]:
        st.markdown(f"<div style='text-align:center; color:var(--text-secondary); margin-top:10px;'>Page {current_page} of {total_pages}</div>", unsafe_allow_html=True)
    with footer_cols[2]:
        if buttons.secondary_button("Next ▶", key="um_next_page") and current_page < total_pages:
            st.session_state["user_management_page"] = current_page + 1
            st.rerun()


@modal.drawer_dialog("User Profile Detail")
def _show_view_user_modal(user_record, user_audit):
    # Initials for avatar
    parts = [part[0].upper() for part in user_record["name"].split() if part]
    initials = "".join(parts)[:2] if parts else "U"
    
    # Avatar and Header
    st.markdown(
        f"""
        <div style="display: flex; flex-direction: column; align-items: center; margin-bottom: 24px;">
            <div style="
                width: 80px;
                height: 80px;
                border-radius: 50%;
                background: linear-gradient(135deg, var(--primary-accent), #3B82F6);
                color: #FFFFFF;
                font-size: 2rem;
                font-weight: 700;
                display: flex;
                align-items: center;
                justify-content: center;
                margin-bottom: 12px;
                box-shadow: 0 4px 15px rgba(59, 130, 246, 0.4);
            ">
                {initials}
            </div>
            <div style="font-size: 1.25rem; font-weight: 700; color: #FFFFFF; margin-bottom: 4px;">{user_record['name']}</div>
            <div style="font-size: 0.88rem; color: var(--text-secondary); font-weight: 600; text-transform: uppercase; letter-spacing: 0.05em;">{user_record['role']}</div>
        </div>
        """,
        unsafe_allow_html=True
    )
    
    # Metadata Fields
    status_style = {
        "Active": "background: rgba(16, 185, 129, 0.15); color: #10B981; border: 1px solid rgba(16, 185, 129, 0.3);",
        "Disabled": "background: rgba(239, 68, 68, 0.15); color: #EF4444; border: 1px solid rgba(239, 68, 68, 0.3);",
        "Pending": "background: rgba(245, 158, 11, 0.15); color: #F59E0B; border: 1px solid rgba(245, 158, 11, 0.3);",
        "Locked": "background: rgba(239, 68, 68, 0.15); color: #EF4444; border: 1px solid rgba(239, 68, 68, 0.3);"
    }
    status_badge_style = status_style.get(user_record["status"], "background: rgba(255,255,255,0.1); color:#FFFFFF;")
    
    st.markdown(
        f"""
        <div style="background: rgba(255, 255, 255, 0.02); border: 1px solid rgba(255, 255, 255, 0.06); border-radius: 12px; padding: 20px; margin-bottom: 24px;">
            <div style="margin-bottom: 14px; display: flex; justify-content: space-between; align-items: center;"><span style="color: var(--text-secondary); font-size: 0.9rem;">Email</span><span style="color: #FFFFFF; font-weight: 600; font-size: 0.9rem;">{user_record['email']}</span></div>
            <div style="margin-bottom: 14px; display: flex; justify-content: space-between; align-items: center;"><span style="color: var(--text-secondary); font-size: 0.9rem;">Department</span><span style="color: #FFFFFF; font-weight: 600; font-size: 0.9rem;">{user_record['department']}</span></div>
            <div style="margin-bottom: 14px; display: flex; justify-content: space-between; align-items: center;"><span style="color: var(--text-secondary); font-size: 0.9rem;">Status</span><span style="{status_badge_style} padding: 2px 8px; border-radius: 4px; font-size: 0.78rem; font-weight: 700; text-transform: uppercase;">{user_record['status']}</span></div>
            <div style="margin-bottom: 14px; display: flex; justify-content: space-between; align-items: center;"><span style="color: var(--text-secondary); font-size: 0.9rem;">Created</span><span style="color: #FFFFFF; font-weight: 600; font-size: 0.9rem;">{user_record['date_created']}</span></div>
            <div style="display: flex; justify-content: space-between; align-items: center;"><span style="color: var(--text-secondary); font-size: 0.9rem;">Last Login</span><span style="color: #FFFFFF; font-weight: 600; font-size: 0.9rem;">{user_record['last_login']}</span></div>
        </div>
        """,
        unsafe_allow_html=True
    )
    
    # Accessible Modules
    st.markdown("<div style='font-weight: 700; color: #FFFFFF; margin-bottom: 12px; font-size: 1rem;'>Accessible Modules</div>", unsafe_allow_html=True)
    modules = UserService.get_role_permissions(user_record["role"]).get("modules", [])
    if modules:
        modules_html = "".join([f"<span style='background: rgba(59, 130, 246, 0.12); color: #60A5FA; border: 1px solid rgba(59, 130, 246, 0.25); padding: 4px 10px; border-radius: 20px; font-size: 0.78rem; font-weight: 600; margin-right: 6px; margin-bottom: 8px; display: inline-block;'>{m}</span>" for m in modules])
        st.markdown(f"<div>{modules_html}</div>", unsafe_allow_html=True)
    else:
        st.markdown("<div style='color: var(--text-secondary); font-size: 0.9rem;'>No modules assigned.</div>", unsafe_allow_html=True)
    
    st.markdown("<hr style='border-color: var(--card-border); margin: 20px 0;' />", unsafe_allow_html=True)
    
    # Recent Activity
    st.markdown("<div style='font-weight: 700; color: #FFFFFF; margin-bottom: 12px; font-size: 1rem;'>Recent Activity</div>", unsafe_allow_html=True)
    if user_audit:
        for entry in user_audit[:3]:
            st.markdown(
                f"<div style='margin-bottom: 10px; font-size: 0.85rem; line-height: 1.4; color: var(--text-secondary); border-left: 2px solid var(--primary-accent); padding-left: 8px;'>"
                f"<div style='font-size: 0.75rem; color: var(--text-muted);'>{entry['date']} {entry['time']}</div>"
                f"<div>{entry['action']}</div>"
                f"</div>",
                unsafe_allow_html=True
            )
    else:
        st.markdown("<div style='color: var(--text-secondary); font-size: 0.85rem;'>No recent activity.</div>", unsafe_allow_html=True)
        
    st.markdown("<hr style='border-color: var(--card-border); margin: 24px 0 20px 0;' />", unsafe_allow_html=True)
    
    # Edit & Reset buttons inside Drawer
    col_d1, col_d2 = st.columns(2)
    with col_d1:
        st.markdown('<div class="ds-btn-primary">', unsafe_allow_html=True)
        if st.button("✏ Edit User Profile", key="drawer_edit_user", use_container_width=True):
            st.session_state["modal_view_user"] = False
            st.session_state["modal_edit_user"] = True
            st.rerun()
        st.markdown('</div>', unsafe_allow_html=True)
    with col_d2:
        st.markdown('<div class="ds-btn-secondary">', unsafe_allow_html=True)
        if st.button("🔑 Reset Password", key="drawer_reset_password", use_container_width=True):
            st.session_state["modal_view_user"] = False
            st.session_state["modal_reset_password"] = True
            st.rerun()
        st.markdown('</div>', unsafe_allow_html=True)

@modal.modal_dialog("Edit User Settings")
def _show_edit_user_modal(user_record):
    name = forms.text_input("Full Name", value=user_record["name"], key="edit_user_name")
    email = forms.text_input("Corporate Email", value=user_record["email"], key="edit_user_email")
    department = forms.text_input("Department", value=user_record["department"], key="edit_user_department")
    role = st.selectbox("Role", ROLE_OPTIONS, index=ROLE_OPTIONS.index(user_record["role"]) if user_record["role"] in ROLE_OPTIONS else 0, key="edit_user_role")
    status = st.selectbox("Account Status", STATUS_OPTIONS, index=STATUS_OPTIONS.index(user_record["status"]) if user_record["status"] in STATUS_OPTIONS else 0, key="edit_user_status")
    st.markdown("<div style='display:flex; gap:12px; margin-top:22px;'>", unsafe_allow_html=True)
    if buttons.primary_button("Save Changes", key="um_save_user"):
        new_email = email.strip().lower()
        current_email = user_record["email"].lower()
        if new_email != current_email and new_email in [u["email"].lower() for u in st.session_state["user_management_all_users"]]:
            st.error("A user with that corporate email already exists.")
        else:
            updated = {
                **user_record,
                "name": name.strip() or user_record["name"],
                "email": email.strip() or user_record["email"],
                "department": department.strip() or user_record["department"],
                "role": role,
                "status": status
            }
            _save_user_record(updated)
            _log_audit("Updated user account", "User Management", updated["email"])
            st.session_state["modal_edit_user"] = False
            st.success("User updated successfully.")
            st.rerun()
    if buttons.secondary_button("Cancel", key="um_cancel_edit"):
        st.session_state["modal_edit_user"] = False
        st.rerun()
    st.markdown("</div>", unsafe_allow_html=True)

@modal.modal_dialog("Reset Password")
def _show_reset_password_modal(user_record):
    generate_temp = st.checkbox("Generate new temporary password", value=True, key="reset_generate_temp")
    force_change = st.checkbox("Force password change on next login", value=True, key="reset_force_change")
    send_notification = st.checkbox("Send password reset notification email", value=True, key="reset_send_notification")
    
    st.markdown("<div style='display:flex; gap:12px; margin-top:22px;'>", unsafe_allow_html=True)
    if buttons.danger_button("Reset Password", key="um_confirm_reset"):
        _log_audit("Reset password", "User Management", user_record["email"])
        if force_change:
            _log_audit("Force password change flag set", "User Management", user_record["email"])
        if send_notification:
            _log_audit("Sent password reset notification email", "User Management", user_record["email"])
            
        if generate_temp:
            temp_pwd = "Temp@" + datetime.now().strftime("%M%S")
            user_record["temporary_password"] = temp_pwd
            user_record["password"] = temp_pwd
            _save_user_record(user_record)
            st.success(f"Password reset recorded. Temporary password: {temp_pwd}")
        else:
            st.success("Password reset recorded successfully.")
        
        st.session_state["modal_reset_password"] = False
        st.rerun()
    if buttons.secondary_button("Cancel", key="um_cancel_reset"):
        st.session_state["modal_reset_password"] = False
        st.rerun()
    st.markdown("</div>", unsafe_allow_html=True)

@modal.modal_dialog("Account Status Confirmation")
def _show_change_status_modal(user_record):
    is_active = user_record["status"] == "Active"
    if is_active:
        st.markdown(f"<p style='color:var(--text-secondary);'>Select a reason to disable the account for <strong>{user_record['name']}</strong>:</p>", unsafe_allow_html=True)
        reason_opt = st.selectbox("Reason for disabling", [
            "Temporary Leave",
            "Security Investigation",
            "Contract Ended",
            "Other"
        ], key="disable_reason_select")
        
        custom_reason = ""
        if reason_opt == "Other":
            custom_reason = st.text_input("Please specify", key="disable_reason_custom")
        reason = custom_reason if reason_opt == "Other" else reason_opt
        
        st.markdown("<div style='display:flex; gap:12px; margin-top:22px;'>", unsafe_allow_html=True)
        if buttons.danger_button("Disable Account", key="confirm_disable"):
            updated = {**user_record, "status": "Disabled"}
            _save_user_record(updated)
            _log_audit(f"Disabled account (Reason: {reason})", "User Management", user_record["email"])
            st.session_state["modal_change_status"] = False
            st.success("Account successfully disabled.")
            st.rerun()
    else:
        st.markdown(f"<p style='color:var(--text-secondary);'>Are you sure you want to reactivate the account for <strong>{user_record['name']}</strong>?</p>", unsafe_allow_html=True)
        st.markdown("<div style='display:flex; gap:12px; margin-top:22px;'>", unsafe_allow_html=True)
        if buttons.primary_button("Activate Account", key="confirm_enable"):
            updated = {**user_record, "status": "Active"}
            _save_user_record(updated)
            _log_audit("Reactivated account", "User Management", user_record["email"])
            st.session_state["modal_change_status"] = False
            st.success("Account successfully activated.")
            st.rerun()
            
    if buttons.secondary_button("Cancel", key="cancel_change_status"):
        st.session_state["modal_change_status"] = False
        st.rerun()
    st.markdown("</div>", unsafe_allow_html=True)

@modal.modal_dialog("Delete User Account")
def _show_delete_user_modal(user_record):
    st.markdown(
        f"<p style='color:var(--text-secondary); line-height:1.7;'>"
        f"Are you sure you want to permanently delete the account for <strong>{user_record['name']}</strong>?<br/>"
        f"<strong style='color:#EF4444;'>This action is permanent and cannot be undone.</strong>"
        f"</p>",
        unsafe_allow_html=True
    )
    st.markdown("<div style='display:flex; gap:12px; margin-top:22px;'>", unsafe_allow_html=True)
    if buttons.danger_button("Delete Permanently", key="um_confirm_delete"):
        current_user = _get_current_user_email().lower()
        if user_record["email"].lower() == current_user:
            st.error("You cannot delete your own account.")
        else:
            _delete_user_record(user_record["email"])
            _log_audit("Deleted user account", "User Management", user_record["email"])
            st.session_state["modal_delete_user"] = False
            st.success("User account deleted successfully.")
            st.rerun()
    if buttons.secondary_button("Cancel", key="um_cancel_delete"):
        st.session_state["modal_delete_user"] = False
        st.rerun()
    st.markdown("</div>", unsafe_allow_html=True)

@modal.modal_dialog("Audit History")
def _show_view_audit_modal(user_record, user_audit):
    st.markdown(f"<p style='color:var(--text-secondary); margin-bottom:12px;'>Recent administrative logs related to <strong>{user_record['name']}</strong>:</p>", unsafe_allow_html=True)
    if user_audit:
        for item in user_audit[:5]:
            st.markdown(
                f"<div style='padding: 10px 14px; margin-bottom: 8px; background: rgba(255,255,255,0.02); border-radius: 8px; border: 1px solid rgba(255,255,255,0.05);'>"
                f"<div style='color: var(--text-muted); font-size: 0.78rem; margin-bottom: 4px;'>{item['date']} {item['time']}</div>"
                f"<strong style='color: #FFFFFF;'>{item['user']}</strong>: {item['action']} "
                f"<span style='color: #60A5FA; font-size: 0.8rem; font-weight: 600; margin-left:6px;'>[{item['module']}]</span>"
                f"</div>",
                unsafe_allow_html=True
            )
    else:
        st.markdown("<p style='color: var(--text-secondary);'>No recent activity logs recorded for this user.</p>", unsafe_allow_html=True)
        
    st.markdown("<div style='margin-top: 22px;'>", unsafe_allow_html=True)
    if buttons.secondary_button("Close", key="close_audit_modal"):
        st.session_state["modal_view_audit"] = False
        st.rerun()
    st.markdown("</div>", unsafe_allow_html=True)


def _render_modals():
    selected_email = st.session_state.get("user_management_selected_email")
    if not selected_email:
        return
    user_record = _find_user(selected_email)
    if not user_record:
        return

    # Filter audit logs for this user
    user_audit = []
    for entry in st.session_state["user_management_audit_trail"]:
        is_actor = entry["user"].lower() == user_record["name"].lower()
        is_target = user_record["email"].lower() in entry["action"].lower()
        if is_actor or is_target:
            user_audit.append(entry)

    # 1. View User Profile Drawer
    if st.session_state.get("modal_view_user"):
        _show_view_user_modal(user_record, user_audit)

    # 2. Edit User Modal
    if st.session_state.get("modal_edit_user"):
        _show_edit_user_modal(user_record)

    # 3. Reset Password Modal
    if st.session_state.get("modal_reset_password"):
        _show_reset_password_modal(user_record)

    # 4. Disable / Enable User Confirmation Modal
    if st.session_state.get("modal_change_status"):
        _show_change_status_modal(user_record)

    # 5. Delete User Modal
    if st.session_state.get("modal_delete_user"):
        _show_delete_user_modal(user_record)

    # 6. View Audit History Modal
    if st.session_state.get("modal_view_audit"):
        _show_view_audit_modal(user_record, user_audit)


def draw_content():
    _initialize_session_state()
    user_df = _get_user_dataframe()
    audit_df = pd.DataFrame(st.session_state["user_management_audit_trail"])

    st.markdown(
        "<div style='display:flex; justify-content:space-between; flex-wrap:wrap; gap:18px; margin-bottom:24px;'>"
        "<div><h1 style=\'margin:0; font-size:1.85rem; color:#FFFFFF; font-weight:700;'>Enterprise User & Access Management</h1>"
        "<p style=\'margin:8px 0 0 0; color:var(--text-secondary); font-size:0.95rem;'>Manage users, access roles, permissions, and audit activity across the DART platform.</p></div>"
        "</div>",
        unsafe_allow_html=True
    )

    if user_df.empty:
        empty_state.render_empty_state(
            title="No user accounts have been created yet.",
            description="Add the first user to initiate enterprise access management and audit tracking.",
            action_label="+ Create First User",
            action_callback=lambda: st.session_state.update({"modal_create_user": True}),
            key_suffix="um_empty"
        )
    else:
        _render_summary_cards(user_df)
        _render_audit_summary()
        col_search, col_role, col_department, col_status, col_date = st.columns([3, 1.4, 1.8, 1.6, 2.0])
        with col_search:
            search_query = forms.search_input("Search by name, email, department or role...", key="um_search")
        with col_role:
            role_filter = st.selectbox("Role", ["All Roles"] + ROLE_OPTIONS, key="um_role_filter", label_visibility="collapsed")
        with col_department:
            department_filter = st.selectbox("Department", _get_department_options(user_df), key="um_department_filter", label_visibility="collapsed")
        with col_status:
            status_filter = st.selectbox("Account Status", ["All Status"] + STATUS_OPTIONS, key="um_status_filter", label_visibility="collapsed")
        with col_date:
            login_range = st.date_input("Last Login Date", value=(date.today() - timedelta(days=30), date.today()), key="um_last_login_range")
            if not isinstance(login_range, tuple):
                login_range = (login_range, login_range)

        sort_col = st.selectbox("Sort by", list(SORT_KEYS.keys()), key="um_sort_column")
        sort_asc = st.checkbox("Ascending", value=st.session_state.get("user_management_sort_asc", True), key="um_sort_asc")
        st.session_state["user_management_sort_column"] = sort_col
        st.session_state["user_management_sort_asc"] = sort_asc

        filtered_df = _get_filtered_user_list(user_df, search_query, role_filter, department_filter, status_filter, login_range)
        if sort_col in SORT_KEYS:
            filtered_df = filtered_df.sort_values(by=SORT_KEYS[sort_col], ascending=sort_asc)

        st.markdown('<div style="display:flex; justify-content:flex-end; margin-bottom:18px;">', unsafe_allow_html=True)
        if buttons.primary_button("+ Add New User", key="um_add_new_user"):
            st.session_state["modal_create_user"] = True
            st.rerun()
        st.markdown('</div>', unsafe_allow_html=True)

        _render_user_table(filtered_df)

    st.markdown('<div style="margin-top:30px;">', unsafe_allow_html=True)
    st.markdown('<h2 style="color:#FFFFFF; margin-bottom:12px;">Audit Trail</h2>', unsafe_allow_html=True)
    if not audit_df.empty:
        table_factory.render_reusable_table(audit_df, page_size=5, key_suffix="um_audit")
    else:
        st.markdown('<div style="color:var(--text-secondary);">No administrative actions logged yet.</div>', unsafe_allow_html=True)
    st.markdown('</div>', unsafe_allow_html=True)

    _render_role_permissions()
    _render_modals()

@modal.modal_dialog("Add New User")
def _show_create_user_modal():
    name = forms.text_input("Full Name", placeholder="E.g. Jane Doe", key="new_user_name")
    email = forms.text_input("Corporate Email", placeholder="jane.doe@dart.co.tz", key="new_user_email")
    department = forms.text_input("Department", placeholder="E.g. Executive Operations", key="new_user_department")
    role = st.selectbox("Role", ROLE_OPTIONS, key="new_user_role")
    password = forms.text_input("Temporary Password", placeholder="Enter temporary password", key="new_user_password")
    status = st.selectbox("Account Status", STATUS_OPTIONS, key="new_user_status")
    st.markdown("<div style='display:flex; gap:12px; margin-top:22px;'>", unsafe_allow_html=True)
    if buttons.primary_button("Create User", key="um_confirm_create"):
        if not name.strip() or not email.strip():
            st.error("Full name and corporate email are required.")
        elif email.strip().lower() in [u["email"].lower() for u in st.session_state["user_management_all_users"]]:
            st.error("A user with that corporate email already exists.")
        else:
            new_user = {
                "name": name.strip(),
                "email": email.strip(),
                "department": department.strip() or "General Management",
                "role": role,
                "status": status,
                "last_login": "Not logged in",
                "last_login_date": "1970-01-01",
                "date_created": date.today().isoformat(),
                "temporary_password": password.strip() or "Temp@1234"
            }
            _save_user_record(new_user)
            _log_audit("Created new user account", "User Management", new_user["email"])
            st.session_state["modal_create_user"] = False
            st.success("User created and added to the directory.")
            st.rerun()
    if buttons.secondary_button("Cancel", key="um_cancel_create"):
        st.session_state["modal_create_user"] = False
        st.rerun()
    st.markdown("</div>", unsafe_allow_html=True)


    if st.session_state.get("modal_create_user", False):
        _show_create_user_modal()


layout.render_page_shell(
    title="User Management",
    breadcrumbs=["Home", "User Management"],
    content_callback=draw_content
)
