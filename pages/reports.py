from datetime import datetime, timedelta

import plotly.graph_objects as go
import streamlit as st

from backend.services.passenger_service import PassengerService
from backend.services.report_service import ReportService
from backend.services.station_service import StationService
from frontend.components import layout
from frontend.design_system.spacing import vertical_spacer


def format_tzs(value: float) -> str:
    if value >= 1_000_000:
        return f"TZS {value / 1_000_000:.1f}M"
    return f"TZS {value:,.0f}"


def render_html(html: str):
    st.markdown(" ".join(line.strip() for line in html.splitlines() if line.strip()), unsafe_allow_html=True)


def render_report_kpi(label: str, value: str, helper: str):
    render_html(
        f"""
        <div class="glass-card" style="padding: 18px !important; min-height: 118px;">
            <div style="font-size: 0.72rem; color: var(--text-muted); text-transform: uppercase; font-weight: 650; letter-spacing: 0.05em;">
                {label}
            </div>
            <div style="font-size: 1.65rem; color: #FFFFFF; font-weight: 750; margin-top: 8px; line-height: 1.15;">
                {value}
            </div>
            <div style="font-size: 0.75rem; color: var(--text-secondary); margin-top: 8px; line-height: 1.35;">
                {helper}
            </div>
        </div>
        """
    )


def render_file_result(label: str, filepath: str):
    render_html(
        f"""
        <div style="padding: 10px 12px; border: 1px solid var(--card-border); border-radius: 8px; margin-top: 8px; background: rgba(16, 185, 129, 0.08);">
            <div style="font-size: 0.78rem; color: var(--success); font-weight: 700;">{label} created successfully</div>
            <div style="font-size: 0.72rem; color: var(--text-secondary); margin-top: 4px; word-break: break-all;">{filepath}</div>
        </div>
        """
    )


def draw_content():
    active_bounds = PassengerService.get_active_date_bounds()
    if active_bounds and ("report_start" not in st.session_state or st.session_state.get("report_start") != active_bounds[0]):
        st.session_state["report_start"] = active_bounds[0]
        st.session_state["report_end"] = active_bounds[1]

    if active_bounds:
        default_start, default_end = active_bounds
    else:
        default_end = datetime.now().date()
        default_start = default_end - timedelta(days=30)

    st.markdown("### Report Controls")
    col_a, col_b, col_c, col_d = st.columns([1.2, 1.2, 1.35, 1.35])
    with col_a:
        start_date = st.date_input("Start Date", value=st.session_state.get("report_start", default_start), key="report_start")
    with col_b:
        end_date = st.date_input("End Date", value=st.session_state.get("report_end", default_end), key="report_end")
    with col_c:
        station_options = ["All Stations"] + StationService.get_station_directory()["name"].tolist()
        station = st.selectbox("Station", station_options, key="report_station")
    with col_d:
        route = st.selectbox(
            "Route",
            ["All Routes", "Route 1 (Kimara - Kivukoni)", "Route 2 (Kimara - Gerezani)", "Route 3 (Morocco - Kivukoni)"],
            key="report_route",
        )

    col_e, col_f, col_g, col_h = st.columns(4)
    with col_e:
        card_type = st.selectbox("Ticketing Method", ["All Card Types", "Smart Card", "Single-Ride QR"], key="report_card")
    with col_f:
        passenger_category = st.selectbox("Passenger Category", ["All Categories", "Ordinary", "Student"], key="report_category")
    with col_g:
        travel_period = st.selectbox("Travel Period", ["All Periods", "Morning Peak", "Mid-Day", "Evening Peak", "Night Peak"], key="report_period")
    with col_h:
        report_type = st.selectbox(
            "Report Type",
            ["Executive Operations", "Passenger Demand", "Revenue Performance", "Station Activity"],
            key="report_type",
        )

    if start_date > end_date:
        st.error("Start Date must be before End Date.")
        return

    filters = {
        "station": station,
        "route": route,
        "card_type": card_type,
        "passenger_category": passenger_category,
        "travel_period": travel_period
    }
    summary = ReportService.get_report_summary(start_date, end_date, **filters)
    recommendations = ReportService.build_recommendations(summary)
    tables = ReportService.build_report_tables(start_date, end_date, **filters)

    vertical_spacer(12)
    st.markdown("### Executive Report Preview")
    k1, k2, k3, k4 = st.columns(4)
    with k1:
        render_report_kpi("Total Passengers", f"{summary['total_passengers']:,}", "Filtered boardings for the selected period.")
    with k2:
        render_report_kpi("Fare Revenue", format_tzs(summary["total_revenue"]), "Estimated fare value from passenger volume.")
    with k3:
        render_report_kpi("Suspicious Cases", f"{summary['suspicious_cases']:,}", "Flagged Smart Card reuse validations.")
    with k4:
        render_report_kpi("High Risk Cases", f"{summary['high_risk_cases']:,}", "Card reuse flags with high probability scores.")

    vertical_spacer(16)
    st.markdown("#### 🚨 Non-Cardholder Activity Summary")
    sk1, sk2, sk3 = st.columns(3)
    with sk1:
        render_report_kpi("Normal Transactions", f"{summary['normal_transactions']:,}", "Taps showing regular transit reuse profiles.")
    with sk2:
        render_report_kpi("Most Affected Station", summary["most_affected_stations"], "Hub stations showing highest suspicious reuse rates.")
    with sk3:
        render_report_kpi("Most Affected Route", summary["most_affected_routes"], "Corridors showing highest card sharing probability.")

    vertical_spacer(16)
    col_summary, col_actions = st.columns([1.5, 1])
    with col_summary:
        render_html(
            f"""
            <div class="glass-card" style="padding: 22px !important;">
                <div style="font-size: 0.8rem; color: var(--secondary-accent); font-weight: 700; text-transform: uppercase; margin-bottom: 10px;">
                    Management Summary
                </div>
                <div style="font-size: 0.95rem; color: var(--text-primary); line-height: 1.55;">
                    The selected period recorded <strong>{summary['total_passengers']:,}</strong> passengers and
                    <strong>{format_tzs(summary['total_revenue'])}</strong> in estimated fare revenue.
                    Operational logs identified <strong>{summary['suspicious_cases']:,}</strong> suspected smart card sharing cases, 
                    with <strong>{summary['high_risk_cases']:,}</strong> assessed as high risk. Anomaly activity was concentrated 
                    around <strong>{summary['most_affected_stations']}</strong> and corridor routes <strong>{summary['most_affected_routes']}</strong>.
                </div>
            </div>
            """
        )
    with col_actions:
        action_items = "".join(f"<li>{item}</li>" for item in recommendations[:5])
        render_html(
            f"""
            <div class="glass-card" style="padding: 22px !important; border-left: 4px solid var(--success) !important;">
                <div style="font-size: 0.8rem; color: var(--success); font-weight: 700; text-transform: uppercase; margin-bottom: 10px;">
                    Recommended Actions
                </div>
                <ul style="margin: 0; padding-left: 18px; color: var(--text-primary); font-size: 0.86rem; line-height: 1.5;">
                    {action_items}
                </ul>
            </div>
            """
        )

    vertical_spacer(18)
    st.markdown("### Report Charts")
    chart_a, chart_b = st.columns(2)
    with chart_a:
        passenger_df = tables["passenger_trend"]
        fig = go.Figure()
        fig.add_trace(go.Scatter(x=passenger_df["date"], y=passenger_df["passenger_count"], mode="lines+markers", line=dict(color="#3B82F6", width=3)))
        fig.update_layout(
            title=dict(text="Daily Passenger Volume Trends", x=0.02),
            xaxis=dict(title="Travel Date"),
            yaxis=dict(title="Number of Passengers"),
            margin=dict(l=10, r=10, t=48, b=10)
        )
        st.plotly_chart(fig, use_container_width=True)
    with chart_b:
        revenue_df = tables["revenue_trend"]
        fig = go.Figure()
        fig.add_trace(go.Bar(x=revenue_df["date"], y=revenue_df["fare_revenue"], marker_color="#10B981"))
        fig.update_layout(
            title=dict(text="Daily Fare Revenue Trends", x=0.02),
            xaxis=dict(title="Travel Date"),
            yaxis=dict(title="Revenue (TZS)"),
            margin=dict(l=10, r=10, t=48, b=10)
        )
        st.plotly_chart(fig, use_container_width=True)

    table_a, table_b = st.columns(2)
    with table_a:
        st.markdown("#### Station Ranking")
        if tables["station_rankings"].empty:
            st.info("No operational station data available.")
        else:
            st.dataframe(tables["station_rankings"], use_container_width=True, hide_index=True)
    with table_b:
        st.markdown("#### Route Utilization")
        if tables["route_utilization"].empty:
            st.info("No operational route data available.")
        else:
            st.dataframe(tables["route_utilization"], use_container_width=True, hide_index=True)

    vertical_spacer(18)
    st.markdown("### Export Center")
    export_col1, export_col2, export_col3, export_col4 = st.columns(4)
    with export_col1:
        if st.button("Create HTML Report", key="export_html", use_container_width=True):
            st.session_state["last_html_report"] = ReportService.export_html_report(report_type, start_date, end_date, filters)
    with export_col2:
        if st.button("Create Excel Workbook", key="export_excel", use_container_width=True):
            st.session_state["last_excel_report"] = ReportService.export_excel_report(report_type, start_date, end_date, filters)
    with export_col3:
        if st.button("Create CSV Summary", key="export_csv", use_container_width=True):
            st.session_state["last_csv_report"] = ReportService.export_csv_report(report_type, start_date, end_date, filters)
    with export_col4:
        if st.button("Create PDF Report", key="export_pdf", use_container_width=True):
            st.session_state["last_pdf_report"] = ReportService.generate_pdf_report(report_type, {
                "start_date": start_date,
                "end_date": end_date,
                **filters
            })

    if st.session_state.get("last_html_report"):
        render_file_result("HTML report", st.session_state["last_html_report"])
    if st.session_state.get("last_excel_report"):
        render_file_result("Excel workbook", st.session_state["last_excel_report"])
    if st.session_state.get("last_csv_report"):
        render_file_result("CSV summary", st.session_state["last_csv_report"])
    if st.session_state.get("last_pdf_report"):
        render_file_result("PDF report", st.session_state["last_pdf_report"])


layout.render_page_shell(
    title="Reports",
    breadcrumbs=["Home", "Reports"],
    content_callback=draw_content,
)
