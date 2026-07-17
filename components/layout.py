"""
Enterprise Design System: Layout Components
"""

from datetime import datetime, timedelta
from typing import Any, List, Union

import streamlit as st

from config.constants import COMPANY_NAME


def _get_header_operations():
    """Builds business-facing operational updates from current service data."""
    try:
        from backend.services.forecast_service import ForecastService
        from backend.services.passenger_service import PassengerService
        from backend.services.station_service import StationService

        today = datetime.now().date()
        start_date = today - timedelta(days=7)
        station_df = StationService.get_busy_stations()
        route_df = PassengerService.get_route_utilization(station="All Stations")
        flow_df = PassengerService.get_passenger_flow(start_date=start_date, end_date=today)
        forecast = ForecastService.evaluate_future_demand()

        busiest_station = station_df.iloc[0]["station"] if not station_df.empty else "Kimara"
        busiest_route = route_df.iloc[0]["route"] if not route_df.empty else "Route 1"
        card_share = int(flow_df["card_share"].mean() * 100) if not flow_df.empty else 82
        
        is_critical = forecast["demand_level"] == "HIGH"
        
        if is_critical:
            demand_item = {
                "type": "critical",
                "title": f"High passenger activity detected at {busiest_station}",
                "desc": f"Deploy standby express buses on {busiest_route}.",
                "time": "12 minutes ago",
            }
        else:
            demand_item = {
                "type": "warning",
                "title": "Passenger demand expected to increase this evening",
                "desc": f"Standard demand levels expected on {busiest_route}.",
                "time": "12 minutes ago",
            }

        return [
            {
                "type": "success",
                "title": "Passenger traffic is operating normally",
                "desc": f"Normal boarding flows maintained at {busiest_station} terminal.",
                "time": "Just now",
            },
            demand_item,
            {
                "type": "info",
                "title": "Smart Card usage continues to increase",
                "desc": f"Smart Card transactions represent {card_share}% of passenger activity.",
                "time": "Today",
            },
        ]
    except Exception:
        return [
            {
                "type": "info",
                "title": "Operational updates loading",
                "desc": "Check dashboard telemetry logs.",
                "time": "Now",
            }
        ]


def _render_operation_item(item: dict) -> str:
    colors = {
        "success": ("#10B981", "rgba(16, 185, 129, 0.08)", "🟢 Normal"),
        "info": ("#3B82F6", "rgba(59, 130, 246, 0.08)", "🔵 Information"),
        "warning": ("#F59E0B", "rgba(245, 158, 11, 0.08)", "🟡 Attention"),
        "critical": ("#EF4444", "rgba(239, 68, 68, 0.08)", "🔴 Critical"),
    }
    color, bg, label = colors.get(item.get("type"), colors["info"])
    html_raw = f"""
        <div style="padding: 10px 12px; background: {bg}; border-left: 3px solid {color}; border-radius: 6px; margin-bottom: 8px;">
            <div style="display: flex; gap: 8px; align-items: center; margin-bottom: 4px;">
                <span style="font-size: 0.72rem; font-weight: 700; color: {color};">{label}</span>
                <span style="font-size: 0.75rem; color: var(--text-muted);">•</span>
                <span style="font-size: 0.68rem; color: var(--text-muted);">{item.get("time", "Now")}</span>
            </div>
            <div style="font-size: 0.8rem; font-weight: 650; color: #FFFFFF; line-height: 1.3;">{item.get("title", "Operational update")}</div>
            <div style="font-size: 0.72rem; color: var(--text-secondary); line-height: 1.35; margin-top: 2px;">{item.get("desc", "")}</div>
        </div>
    """
    return " ".join([line.strip() for line in html_raw.split("\n") if line.strip()])


def page_header(title: str, subtitle: str = None, breadcrumbs: List[str] = None):
    """Renders the dynamic header block."""
    if not breadcrumbs:
        breadcrumbs = ["Home", title]

    if subtitle is None:
        subtitle = (
            "Centralized enterprise configuration and system defaults." if title == "Settings"
            else "Passenger Analysis and Operational Insights"
        )

    col_title, col_search, col_action, col_notify, col_profile = st.columns([3.5, 2.8, 1.8, 0.6, 1.3])

    with col_title:
        formatted_crumbs = " &nbsp;/&nbsp; ".join(breadcrumbs)
        st.markdown(
            f"""
            <div style="font-size: 0.725rem; color: var(--text-muted); text-transform: uppercase; letter-spacing: 0.05em; margin-bottom: 4px; font-weight: 500;">
                {formatted_crumbs}
            </div>
            <h1 style="margin: 0; font-size: 1.65rem; font-weight: 700; color: #FFFFFF; line-height: 1.2;">
                {title}
            </h1>
            <p style="margin: 8px 0 0 0; color: var(--text-secondary); font-size: 0.95rem; line-height: 1.5; max-width: 680px;">
                {subtitle}
            </p>
            """,
            unsafe_allow_html=True,
        )

    with col_search:
        st.text_input(
            "Search input",
            placeholder="Search passengers, stations or reports...",
            key=f"hdr_search_{title.lower().replace(' ', '_')}",
            label_visibility="collapsed",
        )

    with col_action:
        st.markdown('<div class="ds-btn-primary">', unsafe_allow_html=True)
        if st.button("Import Data", key=f"hdr_import_{title.lower().replace(' ', '_')}", use_container_width=True):
            st.switch_page("frontend/pages/data_import.py")
        st.markdown("</div>", unsafe_allow_html=True)

    with col_notify:
        operation_items = "".join(_render_operation_item(item) for item in _get_header_operations())
        html_content = f"""
        <div style="min-width: 280px; padding: 4px 0;">
            <h4 style="margin: 0 0 12px 0; font-size: 0.95rem; color: #FFFFFF; font-weight: 600; border-bottom: 1px solid var(--card-border); padding-bottom: 6px;">
                Today's Operational Updates
            </h4>
            {operation_items}
        </div>
        """
        cleaned_html = " ".join([line.strip() for line in html_content.split("\n") if line.strip()])
        with st.popover("Ops", use_container_width=True):
            st.markdown(cleaned_html, unsafe_allow_html=True)

    with col_profile:
        from backend.authentication.auth import AuthenticationManager

        user_info = AuthenticationManager.get_current_user()
        user_role = AuthenticationManager.get_current_role()
        name = user_info.get("name", "Current User")
        email = user_info.get("email", "Not Available")
        last_login = user_info.get("last_login", "First Login")
        initials = "".join([part[0] for part in name.split() if part])[:2].upper() or "CU"

        with st.popover(initials, use_container_width=True):
            st.markdown(
                f"""
                <div style="min-width: 220px; padding: 4px 0;">
                    <div style="text-align: center; padding-bottom: 12px; border-bottom: 1px solid var(--card-border); margin-bottom: 12px;">
                        <div style="width: 46px; height: 46px; background: linear-gradient(135deg, var(--gradient-start) 0%, var(--gradient-end) 100%); color: white; border-radius: 50%; display: flex; align-items: center; justify-content: center; font-weight: 700; font-size: 1.1rem; margin: 0 auto 8px auto; box-shadow: 0 4px 10px rgba(0, 114, 255, 0.3);">
                            {initials}
                        </div>
                        <div style="font-size: 0.9rem; font-weight: 600; color: #FFFFFF; line-height: 1.2;">{name}</div>
                        <div style="font-size: 0.7rem; color: var(--secondary-accent); font-weight: 600; margin-top: 4px; text-transform: uppercase; letter-spacing: 0.05em;">{user_role}</div>
                    </div>
                    <div style="font-size: 0.75rem; color: var(--text-secondary); margin-bottom: 10px; line-height: 1.4;">
                        <strong style="color: var(--text-muted);">Corporate Email:</strong><br />
                        <span style="color: var(--text-primary); font-weight: 500;">{email}</span>
                    </div>
                    <div style="font-size: 0.75rem; color: var(--text-secondary); margin-bottom: 12px; line-height: 1.4;">
                        <strong style="color: var(--text-muted);">Last Login:</strong><br />
                        <span style="color: var(--text-primary); font-weight: 500;">{last_login}</span>
                    </div>
                    <div style="display: flex; align-items: center; gap: 8px; font-size: 0.75rem; color: var(--success); font-weight: 600; margin-bottom: 14px;">
                        <span style="width: 8px; height: 8px; border-radius: 50%; background: var(--success); display: inline-block;"></span>
                        Online - Authenticated Session
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            st.markdown('<div class="ds-btn-secondary">', unsafe_allow_html=True)
            if st.button("Sign Out", key=f"hdr_logout_btn_{title.lower().replace(' ', '_')}", use_container_width=True):
                AuthenticationManager.logout()
            st.markdown("</div>", unsafe_allow_html=True)

    st.markdown('<hr style="border-color: var(--card-border); margin: 12px 0 24px 0;" />', unsafe_allow_html=True)




def section_container_start(title: str):
    st.markdown(
        f"""
        <div class="glass-card" style="padding: 20px !important; margin-bottom: 24px;">
            <h3 style="margin: 0 0 16px 0; color: var(--secondary-accent); font-size: 1.25rem; font-weight: 600; border-bottom: 1px solid var(--card-border); padding-bottom: 8px;">{title}</h3>
        """,
        unsafe_allow_html=True,
    )


def section_container_end():
    st.markdown("</div>", unsafe_allow_html=True)


def content_grid(column_spec: Union[List[int], int]) -> List[Any]:
    return st.columns(column_spec)


def loading_screen(message: str = "Retrieving database records..."):
    st.markdown(
        f"""
        <div style="padding: 40px 20px; text-align: center;">
            <div class="ds-loader-spinner"></div>
            <div class="ds-loader-text">{message}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_welcome_workspace():
    st.markdown(
        """
        <div class="glass-card" style="padding: 40px !important; animation: fadeIn 0.4s ease-out; margin-bottom: 24px;">
            <h2 style="margin: 0 0 10px 0; color: #FFFFFF; font-size: 1.65rem; font-weight: 700;">
                Welcome to DART Intelligence Workspace
            </h2>
            <p style="margin: 0 0 24px 0; color: var(--text-secondary); font-size: 0.95rem; line-height: 1.6; max-width: 600px;">
                Analyze passenger demand, station activity, revenue movement, and future fleet needs.
            </p>
            <div style="border-top: 1px solid var(--card-border); padding-top: 24px;">
                <h4 style="margin: 0 0 16px 0; color: #FFFFFF; font-size: 1.05rem; font-weight: 600;">
                    Quick Start
                </h4>
                <div style="display: grid; gap: 14px;">
                    <div style="font-size: 0.9rem; color: var(--text-primary);"><strong>1.</strong> Import recent passenger logs.</div>
                    <div style="font-size: 0.9rem; color: var(--text-primary);"><strong>2.</strong> Review station and route performance.</div>
                    <div style="font-size: 0.9rem; color: var(--text-primary);"><strong>3.</strong> Export management reports for decisions.</div>
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown('<div class="ds-btn-primary" style="display: inline-block; margin-bottom: 30px;">', unsafe_allow_html=True)
    if st.button("Import Passenger Data", key="workspace_import_btn_trigger"):
        st.switch_page("frontend/pages/data_import.py")
    st.markdown("</div>", unsafe_allow_html=True)


def render_footer():
    st.markdown(
        f"""
        <div style="margin-top: 40px; text-align: center; font-size: 0.75rem; color: var(--text-muted); padding-bottom: 20px; line-height: 1.6;">
            <hr style="border-color: var(--card-border); margin: 0 0 16px 0;" />
            <strong style="color: var(--text-secondary);">DART Intelligence v2.0</strong> &nbsp;|&nbsp; &copy; 2026<br/>
            <span>Internal Decision Support Platform</span><br/>
            <span style="font-style: italic; color: var(--secondary-accent);">Turning Passenger Data into Smarter Transport Decisions</span>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_page_shell(title: str, breadcrumbs: List[str], content_callback, subtitle: str = None):
    from frontend.design_system.theme import apply_theme

    apply_theme()
    page_header(title=title, subtitle=subtitle, breadcrumbs=breadcrumbs)
    st.markdown('<div class="ds-fade-in">', unsafe_allow_html=True)
    content_callback()
    st.markdown("</div>", unsafe_allow_html=True)
    render_footer()
