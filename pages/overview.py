import streamlit as st
import pandas as pd
from datetime import datetime, timedelta
import textwrap

# Import typography and spacing tokens
from frontend.design_system import typography as ty
from frontend.design_system import icons
from frontend.design_system.spacing import vertical_spacer

# Import reusable components
from frontend.components import layout
from frontend.components import cards
from frontend.components import forms
from frontend.components import buttons
from frontend.components.notifications import render_notification
from frontend.components.chart_factory import create_line_chart, create_bar_chart

# Import backend domain services
from backend.services.passenger_service import PassengerService
from backend.services.revenue_service import RevenueService
from backend.services.station_service import StationService
from backend.services.forecast_service import ForecastService
from backend.services.dataset_service import DatasetService
from backend.database.connection import db_manager

# TEST CONFIG OVERRIDES (AUTOMATED SCREENSHOTS)
DEFAULT_START_DAYS = 7
DEFAULT_STATION_INDEX = 0
DEFAULT_ROUTE_INDEX = 0
DEFAULT_CARD_INDEX = 0

def render_html(html_str: str):
    cleaned = " ".join([line.strip() for line in html_str.split("\n") if line.strip()])
    st.markdown(cleaned, unsafe_allow_html=True)

# ---------------------------------------------
# DYNAMIC KPI RENDERER WITH TIMESTAMP
# ---------------------------------------------
def render_dashboard_kpi(label: str, value: str, trend: str, direction: str, icon_name: str):
    """
    Renders a dynamic KPI card matching design guidelines.
    Shows the icon, main value, and trend offset.
    """
    color = "#10B981" if direction == "up" else "#EF4444"
    arrow = "↑" if direction == "up" else "↓"
    icon_html = f'<div style="opacity: 0.85; color: var(--secondary-accent); display: flex; align-items: center; justify-content: center; width: 24px; height: 24px;">{icons.get_icon(icon_name)}</div>' if icon_name else ''
    
    render_html(f"""
        <div class="glass-card" style="padding: 16px !important; margin-bottom: 12px; height: 100%; display: flex; flex-direction: column; justify-content: space-between;">
            <div>
                <div style="display: flex; justify-content: space-between; align-items: flex-start; margin-bottom: 8px; height: 24px;">
                    <div style="font-size: 0.75rem; text-transform: uppercase; letter-spacing: 0.05em; color: var(--text-secondary); font-weight: 600; line-height: 1.2;">
                        {label}
                    </div>
                    {icon_html}
                </div>
                <div style="font-size: 1.65rem; font-weight: 700; color: #FFFFFF; line-height: 1.1; margin-top: 4px;">
                    {value}
                </div>
            </div>
            <div style="margin-top: 12px; font-size: 0.75rem; display: flex; align-items: center;">
                <span style="color: {color}; font-weight: 600;">{arrow} {trend}</span>
            </div>
        </div>
    """)

# ---------------------------------------------
# DYNAMIC RECOMMENDATIONS CARD
# ---------------------------------------------
def render_recommendation_block(title: str, summary: str, interpretation: str, recommendation: str):
    """
    Renders an operational insight card below charts containing
    Summary, Interpretation, and Actionable Recommendations.
    """
    render_html(f"""
        <div class="glass-card" style="padding: 18px !important; margin-top: -12px; margin-bottom: 24px; border-left: 3px solid var(--primary-accent) !important;">
            <div style="font-size: 0.8rem; font-weight: 600; text-transform: uppercase; color: var(--secondary-accent); margin-bottom: 10px;">
                {title} Insights
            </div>
            <div style="font-size: 0.85rem; line-height: 1.4; margin-bottom: 8px;">
                <strong style="color: #FFFFFF;">Summary:</strong> <span style="color: var(--text-secondary);">{summary}</span>
            </div>
            <div style="font-size: 0.85rem; line-height: 1.4; margin-bottom: 8px;">
                <strong style="color: #FFFFFF;">Interpretation:</strong> <span style="color: var(--text-secondary);">{interpretation}</span>
            </div>
            <div style="font-size: 0.85rem; line-height: 1.4;">
                <strong style="color: var(--success);">Operational Recommendation:</strong> <span style="color: var(--text-primary); font-weight: 500;">{recommendation}</span>
            </div>
        </div>
    """)

# Helper to format Currency in TZS
def format_tzs(value: float) -> str:
    if value >= 10_000_000:
        return f"TZS {value / 1_000_000:.1f} Million"
    return f"TZS {value:,.0f}"

# ---------------------------------------------
# MAIN CONTENT WORKSPACE CALLBACK
# ---------------------------------------------
def draw_dashboard_content():
    # Session state to track custom data import status
    if "data_imported" not in st.session_state:
        st.session_state.data_imported = bool(st.session_state.get("active_passenger_df"))
    if "last_import_time" not in st.session_state:
        st.session_state.last_import_time = "26 June 2026, 18:00"
    from backend.services.dataset_service import DatasetService
    active_meta = DatasetService.get_active_dataset_metadata()
    active_id = active_meta["id"] if active_meta else "None"
    if "current_active_dataset_id" not in st.session_state or st.session_state["current_active_dataset_id"] != active_id:
        st.session_state["current_active_dataset_id"] = active_id
        active_bounds = PassengerService.get_active_date_bounds()
        if active_bounds:
            st.session_state["db_date_range"] = active_bounds

    # Inject interactive nav card animation styling
    st.markdown(
        """
        <style>
        .nav-card-container {
            cursor: pointer;
            transition: transform 0.2s ease, box-shadow 0.2s ease, border-color 0.2s ease;
            border: 1px solid var(--card-border) !important;
        }
        .nav-card-container:hover {
            transform: translateY(-3px);
            box-shadow: 0 8px 24px rgba(59, 130, 246, 0.18) !important;
            border-color: var(--primary-accent) !important;
        }
        .nav-card-container:active {
            transform: translateY(0);
        }
        </style>
        """,
        unsafe_allow_html=True
    )

    # Dynamic Refresh Timestamps
    now = datetime.now()
    refresh_time = now.strftime("%H:%M")
    date_today_str = now.strftime("%d %B %Y")
    
    # ---------------------------------------------
    # 1. HORIZONTAL OPERATIONAL FILTERS TOOLBAR
    # ---------------------------------------------
    st.markdown("### 🛠 Operational Filters")
    col_date, col_st, col_rt, col_tk, col_btns = st.columns([1.8, 1.2, 1.2, 1.2, 1.2])
    
    with col_date:
        dates = st.date_input(
            "📅 Date Range", 
            value=st.session_state.get("db_date_range", (now.date() - timedelta(days=DEFAULT_START_DAYS), now.date())),
            key="db_date_range"
        )
        if isinstance(dates, tuple) and len(dates) == 2:
            start_date, end_date = dates
        else:
            start_date = dates[0] if isinstance(dates, tuple) else dates
            end_date = start_date + timedelta(days=DEFAULT_START_DAYS)
            
    with col_st:
        station_list = ["All Stations"] + StationService.get_station_directory()["name"].tolist()
        selected_station = st.selectbox("📍 Station", options=station_list, index=DEFAULT_STATION_INDEX, key="db_station")
        
    with col_rt:
        selected_route = st.selectbox(
            "🚌 Route",
            options=["All Routes", "Route 1 (Kimara - Kivukoni)", "Route 2 (Kimara - Gerezani)", "Route 3 (Morocco - Kivukoni)"],
            index=DEFAULT_ROUTE_INDEX,
            key="db_route"
        )
        
    with col_tk:
        selected_card = st.selectbox(
            "💳 Ticket Type",
            options=["All Card Types", "Smart Card", "Single-Ride QR"],
            index=DEFAULT_CARD_INDEX,
            key="db_card"
        )
        
    with col_btns:
        st.markdown("<div style='height: 24px;'></div>", unsafe_allow_html=True)
        col_b_apply, col_b_reset = st.columns(2)
        with col_b_apply:
            st.markdown('<div class="ds-btn-primary">', unsafe_allow_html=True)
            apply_clicked = st.button("Apply", key="db_btn_apply", use_container_width=True)
            st.markdown("</div>", unsafe_allow_html=True)
        with col_b_reset:
            st.markdown('<div class="ds-btn-secondary">', unsafe_allow_html=True)
            reset_clicked = st.button("Reset", key="db_btn_reset", use_container_width=True)
            st.markdown("</div>", unsafe_allow_html=True)

    if reset_clicked:
        st.session_state["db_date_range"] = (now.date() - timedelta(days=DEFAULT_START_DAYS), now.date())
        st.session_state["db_station"] = "All Stations"
        st.session_state["db_route"] = "All Routes"
        st.session_state["db_card"] = "All Card Types"
        st.rerun()

    # ---------------------------------------------
    # 2. DATA PROCESSING & QUERY LIFECYCLE
    # ---------------------------------------------
    passenger_df = PassengerService.get_passenger_flow(
        start_date=start_date,
        end_date=end_date,
        station=selected_station,
        route=selected_route,
        card_type=selected_card
    )
    revenue_df = RevenueService.get_revenue_summary(
        start_date, end_date, selected_station, selected_route, selected_card
    )
    forecast_df = ForecastService.forecast_passenger_demand(
        days_ahead=7, station=selected_station, route=selected_route
    )
    forecast_eval = ForecastService.evaluate_future_demand(
        station=selected_station, route=selected_route, start_date=start_date, end_date=end_date
    )
    if "operational_detection_results" not in st.session_state:
        st.session_state["operational_detection_results"] = PassengerService.get_operational_detection()
    detection_results = st.session_state["operational_detection_results"]
    alerts_df = detection_results.get("alerts", pd.DataFrame())
    
    if not alerts_df.empty:
        alerts_copy = alerts_df.copy()
        alerts_copy["date_only"] = pd.to_datetime(alerts_copy["first_seen"]).dt.date
        mask = (alerts_copy["date_only"] >= start_date) & (alerts_copy["date_only"] <= end_date)
        if selected_station != "All Stations":
            mask &= (alerts_copy["station"] == selected_station)
        if selected_route != "All Routes":
            mask &= (alerts_copy["route"] == selected_route)
        filtered_alerts = alerts_copy[mask]
    else:
        filtered_alerts = pd.DataFrame()
        
    alert_count = len(filtered_alerts)

    total_passengers = int(passenger_df["passenger_count"].sum())
    avg_card_share = passenger_df["card_share"].mean() if not passenger_df.empty else 0.82
    cardholders_count = int(total_passengers * avg_card_share)
    non_cardholders_count = total_passengers - cardholders_count
    total_revenue = float(revenue_df["fare_revenue"].sum())
    station_perf_df = StationService.get_busy_stations(
        limit=5,
        start_date=start_date,
        end_date=end_date,
        station=selected_station,
        route=selected_route,
        card_type=selected_card
    )
    busiest_station = selected_station if selected_station != "All Stations" else (
        station_perf_df.iloc[0]["station"] if not station_perf_df.empty else "Not Available"
    )
    expected_demand_val = int(forecast_eval["expected_demand_avg"])

    st.markdown("### Today's Operations Overview")

    # ---------------------------------------------
    # 3. LIVE DASHBOARD STATUS & SYNC BANNER
    # ---------------------------------------------
    if not st.session_state.get("data_imported", False):
        st.markdown(
            """
            <div class="glass-card" style="padding: 16px 18px !important; margin-bottom: 20px; background: rgba(239, 68, 68, 0.15); border-color: rgba(239, 68, 68, 0.35); color: #FFFFFF;">
                <div style="display: flex; align-items: center; gap: 12px;">
                    <span style="font-size: 1.1rem;">⚠️</span>
                    <div>
                        <div style="font-size: 1rem; font-weight: 700; color: #FFFFFF;">Imported data has not been applied yet.</div>
                        <div style="font-size: 0.9rem; color: rgba(255, 255, 255, 0.85);">Open the ingestion portal and finalize the dataset import to refresh dashboard metrics.</div>
                    </div>
                </div>
            </div>
            """,
            unsafe_allow_html=True
        )


    # ---------------------------------------------
    # OPERATIONAL ALERTS WIDGET
    # ---------------------------------------------
    alert_widget_cols = st.columns([4, 1.2])
    with alert_widget_cols[0]:
        render_html(
            f"""
            <div class="glass-card" style="padding: 18px 24px !important; margin-bottom: 20px; border-left: 4px solid var(--warning) !important; height: 100%; display: flex; flex-direction: column; justify-content: center;">
                <div style="font-size: 0.85rem; color: var(--warning); font-weight: 700; text-transform: uppercase; letter-spacing: 0.05em; margin-bottom: 6px; display: flex; align-items: center; gap: 6px;">
                    <span>⚠️</span> Operational Alerts
                </div>
                <div style="font-size: 0.95rem; color: var(--text-secondary); margin-bottom: 6px;">
                    Today's Suspected Card Sharing Cases
                </div>
                <div style="font-size: 2.2rem; font-weight: 850; color: #FFFFFF; line-height: 1.1;">
                    {alert_count}
                </div>
            </div>
            """
        )
    with alert_widget_cols[1]:
        st.markdown("<div style='height: 24px;'></div>", unsafe_allow_html=True)
        st.markdown('<div class="ds-btn-secondary" style="height: 100%; display: flex; align-items: center;">', unsafe_allow_html=True)
        if st.button("View Details", key="btn_go_passenger_analysis_alerts", use_container_width=True):
            st.switch_page("frontend/pages/passenger_analysis.py")
        st.markdown("</div>", unsafe_allow_html=True)
    
    vertical_spacer(10)

    st.markdown(
        f"""
        <div class="glass-card" style="padding: 12px 18px !important; margin-bottom: 20px; display: flex; justify-content: space-between; align-items: center; font-size: 0.8rem;">
            <div style="display: flex; align-items: center; gap: 10px;">
                <span style="color: #10B981; font-weight: 700; display: flex; align-items: center; gap: 5px;">
                    <span style="width: 8px; height: 8px; border-radius: 50%; background: #10B981; display: inline-block; box-shadow: 0 0 6px #10B981;"></span>
                    🟢 Live
                </span>
                <span style="color: var(--text-muted);">|</span>
                <span style="color: var(--text-secondary);">Last Sync:</span>
                <strong style="color: #FFFFFF;">{date_today_str} at {refresh_time}</strong>
            </div>
            <div style="display: flex; align-items: center; gap: 6px; color: var(--success); font-weight: 600; font-size: 0.75rem;">
                <span style="width: 6px; height: 6px; border-radius: 50%; background: var(--success); display: inline-block; box-shadow: 0 0 4px var(--success);"></span>
                Auto Refresh
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )

    # ---------------------------------------------
    # 4. KPI ROW (6 CARDS GRID - NO TIMESTAMPS)
    # ---------------------------------------------
    col_k1, col_k2, col_k3, col_k4, col_k5, col_k6 = st.columns(6)
    
    with col_k1:
        render_dashboard_kpi("Total Passengers", f"{total_passengers:,}", "Total boarding events", "up", "passengers")
    with col_k2:
        render_dashboard_kpi("Cardholders", f"{cardholders_count:,}", f"{int(avg_card_share*100)}% share of riders", "up", "revenue")
    with col_k3:
        render_dashboard_kpi("Non-Cardholders", f"{non_cardholders_count:,}", f"{int((1.0 - avg_card_share)*100)}% share of riders", "down", "passengers")
    with col_k4:
        render_dashboard_kpi("Fare Revenue", format_tzs(total_revenue), "Total fare revenue collected", "up", "revenue")
    with col_k5:
        render_dashboard_kpi("Active Station", busiest_station, "Highest activity corridor station", "up", "dashboard")
    with col_k6:
        render_dashboard_kpi("Demand Level", forecast_eval['demand_level'], "Passenger Demand Level", "up", "travel_trends")

    vertical_spacer(20)

    # ---------------------------------------------
    # 5. TODAY'S HIGHLIGHTS & SYSTEM STATUS
    # ---------------------------------------------
    col_sum, col_status = st.columns([2.1, 1])
    
    with col_sum:
        highlights_html = f"""
        <div style="font-size: 0.88rem; line-height: 1.6; color: var(--text-primary);">
            <ul style="margin: 0; padding-left: 20px;">
                <li style="margin-bottom: 8px;">Total estimated fare revenue for the selected reporting period is <strong>{format_tzs(total_revenue)}</strong>.</li>
                <li style="margin-bottom: 8px;"><strong>{busiest_station}</strong> recorded the highest passenger volume during the selected reporting period.</li>
                <li style="margin-bottom: 8px;">Smart Card transactions accounted for approximately <strong>{int(avg_card_share*100)}%</strong> of all passenger records.</li>
                <li style="margin-bottom: 8px;">Passenger demand level was classified as <strong>{forecast_eval["demand_level"]}</strong> based on the analyzed transaction data.</li>
                <li>The system detected <strong>{alert_count}</strong> suspicious Smart Card sharing cases during the selected period.</li>
            </ul>
        </div>
        """
        cards.render_glass_card("Today's Highlights", highlights_html)
        
    with col_status:
        active_df = st.session_state.get("active_passenger_df", pd.DataFrame())
        
        # Call individual backend decoupled status metrics
        storage_status = DatasetService.get_storage_status()
        quality_status = DatasetService.get_data_quality(active_df)
        health_status = DatasetService.get_system_health(active_df)
        last_import = DatasetService.get_last_import()
        
        active_meta = DatasetService.get_active_dataset_metadata()
        ds_name = active_meta.get("name", "N/A") if active_meta else "N/A"
        records_count = f"{active_meta.get('record_count', 0):,}" if active_meta else "0"
        import_status = active_meta.get("status", "N/A") if active_meta else "N/A"
        
        render_html(f"""
            <div class="glass-card" style="padding: 16px !important; font-size: 0.8rem; line-height: 1.4; height: 100%;">
                <h4 style="margin: 0 0 12px 0; color: #FFFFFF; font-size: 0.9rem; font-weight: 600;">System Status Monitor</h4>
                <div style="display: flex; justify-content: space-between; margin-bottom: 8px;">
                    <span style="color: var(--text-secondary);">{storage_status['label']}:</span>
                    <span style="color: {storage_status['color']}; font-weight: 600;">{storage_status['status']}</span>
                </div>
                <div style="display: flex; justify-content: space-between; margin-bottom: 8px;">
                    <span style="color: var(--text-secondary);">Data Quality Audit:</span>
                    <span style="color: {quality_status['color']}; font-weight: 600;">{quality_status['status']}</span>
                </div>
                <div style="display: flex; justify-content: space-between; margin-bottom: 8px;">
                    <span style="color: var(--text-secondary);">Last Data Import:</span>
                    <span style="color: var(--text-primary); font-weight: 500;">{last_import}</span>
                </div>
                <div style="display: flex; justify-content: space-between; margin-bottom: 8px;">
                    <span style="color: var(--text-secondary);">Dataset Name:</span>
                    <span style="color: var(--text-primary); font-weight: 500;">{ds_name}</span>
                </div>
                <div style="display: flex; justify-content: space-between; margin-bottom: 8px;">
                    <span style="color: var(--text-secondary);">Record Count:</span>
                    <span style="color: var(--text-primary); font-weight: 500;">{records_count}</span>
                </div>
                <div style="display: flex; justify-content: space-between; margin-bottom: 8px;">
                    <span style="color: var(--text-secondary);">Import Status:</span>
                    <span style="color: var(--text-primary); font-weight: 500;">{import_status}</span>
                </div>
                <div style="display: flex; justify-content: space-between;">
                    <span style="color: var(--text-secondary);">System Health:</span>
                    <span style="color: {health_status['color']}; font-weight: 600;">{health_status['status']}</span>
                </div>
            </div>
        """)

    vertical_spacer(20)

    # ---------------------------------------------
    # 6. HIGH-LEVEL OVERVIEW & NAVIGATION SPLIT GRID
    # ---------------------------------------------
    col_charts, col_insights = st.columns([1.8, 1])
    
    with col_charts:
        st.markdown("### 💰 Executive Revenue Summary")
        import plotly.graph_objects as go
        fig_rev = go.Figure()
        fig_rev.add_trace(go.Scatter(
            x=revenue_df["date"] if not revenue_df.empty else [],
            y=revenue_df["fare_revenue"] if not revenue_df.empty else [],
            mode='lines',
            fill='tozeroy',
            line=dict(color="#10B981", width=3),
            name="Fare Revenue"
        ))
        fig_rev.update_layout(
            title=dict(text="Daily Fare Revenue Trends", x=0.01),
            xaxis=dict(title="Travel Date"),
            yaxis=dict(title="Revenue (TZS)"),
            paper_bgcolor='rgba(0,0,0,0)',
            plot_bgcolor='rgba(0,0,0,0)',
            font=dict(color="#ffffff"),
            margin=dict(l=10, r=10, t=40, b=10)
        )
        st.plotly_chart(fig_rev, use_container_width=True)
        
        st.markdown(
            f"The estimated fare revenue for the selected reporting period was **{format_tzs(total_revenue)}**. "
            f"Approximately **{int(avg_card_share*100)}%** of the analyzed passenger transactions were made using Smart Cards."
        )

        vertical_spacer(20)

        # 2. Modern Navigation Cards
        st.markdown("### 🗺 Quick Portal Navigation")
        col_nav1, col_nav2 = st.columns(2)
        with col_nav1:
            render_html(
                """
                <div class="glass-card nav-card-container" style="padding: 16px !important; margin-bottom: 12px; display: flex; align-items: center; gap: 12px; height: 92px;">
                    <div style="font-size: 1.8rem; line-height: 1.1;">📥</div>
                    <div>
                        <strong style="color: #FFFFFF; font-size: 0.9rem;">Import Passenger Data</strong><br/>
                        <span style="font-size: 0.72rem; color: var(--text-secondary); line-height: 1.35; display: block; margin-top: 2px;">Ingest, validate, and clean raw logs.</span>
                    </div>
                </div>
                """
            )
            st.markdown('<div class="ds-btn-secondary" style="margin-top: -6px; margin-bottom: 16px;">', unsafe_allow_html=True)
            if st.button("Open Ingestion Portal", key="btn_nav_import", use_container_width=True):
                st.switch_page("frontend/pages/data_import.py")
            st.markdown("</div>", unsafe_allow_html=True)
            
            render_html(
                """
                <div class="glass-card nav-card-container" style="padding: 16px !important; margin-bottom: 12px; display: flex; align-items: center; gap: 12px; height: 92px;">
                    <div style="font-size: 1.8rem; line-height: 1.1;">📄</div>
                    <div>
                        <strong style="color: #FFFFFF; font-size: 0.9rem;">Reporting Center</strong><br/>
                        <span style="font-size: 0.72rem; color: var(--text-secondary); line-height: 1.35; display: block; margin-top: 2px;">Generate and export management reports.</span>
                    </div>
                </div>
                """
            )
            st.markdown('<div class="ds-btn-secondary" style="margin-top: -6px; margin-bottom: 16px;">', unsafe_allow_html=True)
            if st.button("Open Reports Portal", key="btn_nav_reports", use_container_width=True):
                st.switch_page("frontend/pages/reports.py")
            st.markdown("</div>", unsafe_allow_html=True)
            
        with col_nav2:
            render_html(
                """
                <div class="glass-card nav-card-container" style="padding: 16px !important; margin-bottom: 12px; display: flex; align-items: center; gap: 12px; height: 92px;">
                    <div style="font-size: 1.8rem; line-height: 1.1;">👥</div>
                    <div>
                        <strong style="color: #FFFFFF; font-size: 0.9rem;">Passenger Analysis</strong><br/>
                        <span style="font-size: 0.72rem; color: var(--text-secondary); line-height: 1.35; display: block; margin-top: 2px;">Review detailed travel patterns and trends.</span>
                    </div>
                </div>
                """
            )
            st.markdown('<div class="ds-btn-secondary" style="margin-top: -6px; margin-bottom: 16px;">', unsafe_allow_html=True)
            if st.button("Open Analytics Portal", key="btn_nav_analysis", use_container_width=True):
                st.switch_page("frontend/pages/passenger_analysis.py")
            st.markdown("</div>", unsafe_allow_html=True)
            
            render_html(
                """
                <div class="glass-card nav-card-container" style="padding: 16px !important; margin-bottom: 12px; display: flex; align-items: center; gap: 12px; height: 92px;">
                    <div style="font-size: 1.8rem; line-height: 1.1;">👤</div>
                    <div>
                        <strong style="color: #FFFFFF; font-size: 0.9rem;">User Management</strong><br/>
                        <span style="font-size: 0.72rem; color: var(--text-secondary); line-height: 1.35; display: block; margin-top: 2px;">Configure operator logins and permissions.</span>
                    </div>
                </div>
                """
            )
            st.markdown('<div class="ds-btn-secondary" style="margin-top: -6px; margin-bottom: 16px;">', unsafe_allow_html=True)
            if st.button("Open Users Portal", key="btn_nav_users", use_container_width=True):
                st.switch_page("frontend/pages/user_management.py")
            st.markdown("</div>", unsafe_allow_html=True)

    with col_insights:
        st.markdown('<h3 style="font-size: 1.15rem; font-weight: 600; color: #FFFFFF; margin: 0 0 16px 0; white-space: nowrap;">📊 Passenger Demand</h3>', unsafe_allow_html=True)
        
        # Passenger Demand Level Card (Poppins + Warning Orange highlights)
        render_html(f"""
            <div class="glass-card" style="padding: 24px !important; margin-bottom: 24px; border: 1px solid var(--warning) !important;">
                <div style="margin-bottom: 18px;">
                    <div style="font-size: 0.8rem; color: var(--text-secondary); text-transform: uppercase; font-weight: 600; letter-spacing: 0.05em;">
                        Passenger Demand Level
                    </div>
                    <div style="font-size: 2.25rem; font-weight: 800; color: var(--warning); line-height: 1.1; margin-top: 6px;">
                        {forecast_eval["demand_level"]}
                    </div>
                </div>
                
                <div>
                    <div style="font-size: 0.8rem; color: var(--text-secondary); text-transform: uppercase; font-weight: 600; letter-spacing: 0.05em;">
                        Operational Summary
                    </div>
                    <div style="font-size: 0.85rem; color: var(--text-primary); margin-top: 6px; line-height: 1.5; font-weight: 500;">
                        {forecast_eval["recommendation"]}
                    </div>
                </div>
            </div>
        """)

# ---------------------------------------------
# MAIN APP SHELL ORCHESTRATION WITH WELCOME GREETING
# ---------------------------------------------
from backend.authentication.auth import AuthenticationManager

# Retrieve dynamic user greeting parameters
hour_now = datetime.now().hour
user_role = AuthenticationManager.get_current_role()
role_mapping = {"Admin": "Administrator", "Analyst": "Analyst", "Operator": "Operator"}
role_display = role_mapping.get(user_role, user_role)

if 5 <= hour_now < 12:
    time_greeting = "Good Morning"
elif 12 <= hour_now < 17:
    time_greeting = "Good Afternoon"
else:
    time_greeting = "Good Evening"

# Render page layout with dynamic breadcrumbs
layout.render_page_shell(
    title=f"{time_greeting},\n{role_display}",
    breadcrumbs=["Home", "Dashboard"],
    content_callback=draw_dashboard_content
)
