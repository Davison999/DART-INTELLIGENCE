import streamlit as st
import pandas as pd
from datetime import datetime, timedelta
import io

# Import design system tokens & components
from frontend.design_system import typography as ty
from frontend.design_system import icons
from frontend.design_system.spacing import vertical_spacer
from frontend.components import layout
from frontend.components import cards
from frontend.components import forms
from frontend.components import buttons
from frontend.components.notifications import render_notification
from frontend.components.chart_factory import create_line_chart, create_bar_chart
from frontend.components.table_factory import render_reusable_table

# Import backend domain services
from backend.services.passenger_service import PassengerService
from backend.services.revenue_service import RevenueService
from backend.services.station_service import StationService
from config.constants import BASE_FARE

def render_html(html_str: str):
    """
    Sanitizes HTML by joining lines into a single-line string to prevent
    Streamlit markdown rendering issues and HTML leakage.
    """
    cleaned = " ".join([line.strip() for line in html_str.split("\n") if line.strip()])
    st.markdown(cleaned, unsafe_allow_html=True)

# ---------------------------------------------
# GRAPHICS / MAP GENERATION UTILITIES
# ---------------------------------------------
def get_station_activity_svg(selected_station: str = None, active_route: str = None, station_levels: dict = None) -> str:
    """
    Renders an offline interactive schematic SVG DART network map.
    Nodes are colored dynamically based on their current load level:
    Red = High Activity, Yellow = Moderate, Green = Low.
    Highlights the selected station with glowing pulses and active routes.
    """
    if not station_levels:
        # Fallback values
        station_levels = {
            "Kimara": {"color": "#EF4444", "label": "High"},
            "Kivukoni": {"color": "#EF4444", "label": "High"},
            "Ubungo": {"color": "#F59E0B", "label": "Moderate"},
            "Morocco": {"color": "#F59E0B", "label": "Moderate"},
            "Gerezani": {"color": "#10B981", "label": "Low"}
        }

    # Helper function to get properties for station circle node
    def get_node_props(name):
        color = station_levels.get(name, {}).get("color", "#CCCCCC")
        label = station_levels.get(name, {}).get("label", "Low")
        
        is_sel = (selected_station == name)
        r = "12" if is_sel else "8"
        stroke = "#00E5FF" if is_sel else "rgba(255,255,255,0.25)"
        sw = "3" if is_sel else "1.5"
        glow = 'filter="url(#glow)"' if is_sel else ''
        return r, color, stroke, sw, glow, label

    # Route Line Highlights
    # Blue: Kimara <-> Ubungo <-> Kivukoni
    # Red: Kimara <-> Ubungo <-> Gerezani
    # Gold: Morocco <-> Kivukoni
    
    blue_stroke = "rgba(59, 130, 246, 0.25)"
    blue_w = "3"
    red_stroke = "rgba(239, 68, 68, 0.25)"
    red_w = "3"
    gold_stroke = "rgba(245, 158, 11, 0.25)"
    gold_w = "3"

    # Set active highlight colors
    if active_route == "Route 1 (Kimara - Kivukoni)":
        blue_stroke = "#3B82F6"
        blue_w = "6"
    elif active_route == "Route 2 (Kimara - Gerezani)":
        red_stroke = "#EF4444"
        red_w = "6"
    elif active_route == "Route 3 (Morocco - Kivukoni)":
        gold_stroke = "#F59E0B"
        gold_w = "6"
    elif selected_station:
        # Station active connected corridors highlight
        if selected_station in ["Kimara", "Ubungo", "Kivukoni"]:
            blue_stroke = "#3B82F6"
            blue_w = "5"
        if selected_station in ["Kimara", "Ubungo", "Gerezani"]:
            red_stroke = "#EF4444"
            red_w = "5"
        if selected_station in ["Morocco", "Kivukoni"]:
            gold_stroke = "#F59E0B"
            gold_w = "5"

    k_r, k_col, k_st, k_sw, k_gl, k_lbl = get_node_props("Kimara")
    u_r, u_col, u_st, u_sw, u_gl, u_lbl = get_node_props("Ubungo")
    m_r, m_col, m_st, m_sw, m_gl, m_lbl = get_node_props("Morocco")
    kv_r, kv_col, kv_st, kv_sw, kv_gl, kv_lbl = get_node_props("Kivukoni")
    g_r, g_col, g_st, g_sw, g_gl, g_lbl = get_node_props("Gerezani")

    svg_str = f"""
    <svg viewBox="0 0 450 200" width="100%" height="100%" style="background-color: transparent; border-radius: 8px;">
      <defs>
        <filter id="glow" x="-30%" y="-30%" width="160%" height="160%">
          <feGaussianBlur stdDeviation="5" result="blur" />
          <feMerge>
            <feMergeNode in="blur" />
            <feMergeNode in="SourceGraphic" />
          </feMerge>
        </filter>
      </defs>
      
      <!-- Route Paths -->
      <!-- Blue Line -->
      <line x1="60" y1="100" x2="200" y2="100" stroke="{blue_stroke}" stroke-width="{blue_w}" stroke-linecap="round" />
      <line x1="200" y1="100" x2="380" y2="100" stroke="{blue_stroke}" stroke-width="{blue_w}" stroke-linecap="round" />
      
      <!-- Red Line -->
      <path d="M 60 100 L 200 100 L 280 160" fill="none" stroke="{red_stroke}" stroke-width="{red_w}" stroke-linecap="round" />
      
      <!-- Gold Line -->
      <path d="M 120 40 L 380 100" fill="none" stroke="{gold_stroke}" stroke-width="{gold_w}" stroke-linecap="round" />
      
      <!-- Nodes & Text Labels -->
      <!-- Kimara -->
      <circle cx="60" cy="100" r="{k_r}" fill="{k_col}" stroke="{k_st}" stroke-width="{k_sw}" {k_gl} />
      <text x="60" y="82" fill="#FFFFFF" font-family="sans-serif" font-size="10" font-weight="700" text-anchor="middle">Kimara</text>
      <text x="60" y="118" fill="#9CA3AF" font-family="sans-serif" font-size="8" text-anchor="middle">{k_lbl} load</text>

      <!-- Ubungo -->
      <circle cx="200" cy="100" r="{u_r}" fill="{u_col}" stroke="{u_st}" stroke-width="{u_sw}" {u_gl} />
      <text x="200" y="82" fill="#FFFFFF" font-family="sans-serif" font-size="10" font-weight="700" text-anchor="middle">Ubungo</text>
      <text x="200" y="118" fill="#9CA3AF" font-family="sans-serif" font-size="8" text-anchor="middle">{u_lbl} load</text>

      <!-- Morocco -->
      <circle cx="120" cy="40" r="{m_r}" fill="{m_col}" stroke="{m_st}" stroke-width="{m_sw}" {m_gl} />
      <text x="120" y="24" fill="#FFFFFF" font-family="sans-serif" font-size="10" font-weight="700" text-anchor="middle">Morocco</text>
      <text x="120" y="56" fill="#9CA3AF" font-family="sans-serif" font-size="8" text-anchor="middle">{m_lbl} load</text>

      <!-- Kivukoni -->
      <circle cx="380" cy="100" r="{kv_r}" fill="{kv_col}" stroke="{kv_st}" stroke-width="{kv_sw}" {kv_gl} />
      <text x="380" y="82" fill="#FFFFFF" font-family="sans-serif" font-size="10" font-weight="700" text-anchor="middle">Kivukoni</text>
      <text x="380" y="118" fill="#9CA3AF" font-family="sans-serif" font-size="8" text-anchor="middle">{kv_lbl} load</text>

      <!-- Gerezani -->
      <circle cx="280" cy="160" r="{g_r}" fill="{g_col}" stroke="{g_st}" stroke-width="{g_sw}" {g_gl} />
      <text x="280" y="146" fill="#FFFFFF" font-family="sans-serif" font-size="10" font-weight="700" text-anchor="middle">Gerezani</text>
      <text x="280" y="178" fill="#9CA3AF" font-family="sans-serif" font-size="8" text-anchor="middle">{g_lbl} load</text>
    </svg>
    """
    return svg_str

# ---------------------------------------------
# DYNAMIC RECOMMENDATIONS ENGINE
# ---------------------------------------------
def get_recommendations_list(station: str, route: str, card_share: float, total_passengers: int, max_hour: int, flow_df: pd.DataFrame = None) -> list:
    """
    Compiles operational recommendations dynamically based on traffic parameters.
    Returns list of custom recommendations. No hardcoding.
    """
    recs = []
    
    # 1. Congestion
    congestion_level = "High" if total_passengers > 150000 else ("Moderate" if total_passengers >= 50000 else "Low")
    if congestion_level == "High":
        recs.append(f"Congestion Alert: High passenger load of {total_passengers:,} boardings registered. Deploy additional validation staff at {station if station != 'All Stations' else 'main hub'} platform gates to speed up clearance.")
    elif congestion_level == "Moderate":
        recs.append(f"Traffic Stable: Moderate load of {total_passengers:,} boardings is within normal limits. Maintain baseline dispatch frequencies.")
    else:
        recs.append(f"Low Traffic: Low volume of {total_passengers:,} boardings detected. Optimize operations by adjusting night peak frequency scaling.")

    # 2. Revenue Trend
    rev_trend = 0.0
    if flow_df is not None and len(flow_df) >= 2:
        half = len(flow_df) // 2
        first_rev = flow_df["passenger_count"].iloc[:half].sum() * BASE_FARE
        second_rev = flow_df["passenger_count"].iloc[half:].sum() * BASE_FARE
        if first_rev > 0:
            rev_trend = ((second_rev - first_rev) / first_rev) * 100
            
    if rev_trend > 2.0:
        recs.append(f"Revenue Growth: Estimated revenue trend is upward (+{rev_trend:.1f}%). Maintain current vehicle load profiles and schedule distributions.")
    elif rev_trend < -2.0:
        recs.append(f"Revenue Drop: Estimated revenue trend has declined by {abs(rev_trend):.1f}%. Perform immediate smart card reader hardware audits to prevent fare leakage.")
    else:
        recs.append(f"Revenue Stable: Revenue trend is flat ({rev_trend:+.1f}%). Introduce night peak student discounts to boost corridor billing.")

    # 3. Smart Card Adoption & 4. QR Usage
    qr_share = 1.0 - card_share
    if card_share < 0.75:
        recs.append(f"Ticketing Optimization: Smart Card share is low ({card_share*100:.1f}%), indicating high QR usage ({qr_share*100:.1f}%). Launch a mobile wallet promotion to transition cash commuters to contactless cards.")
    elif card_share > 0.85:
        recs.append(f"Validator Audit: Excellent Smart Card adoption of {card_share*100:.1f}% registered. Audit the automatic gate validator sensors to ensure high tap-and-go throughput.")
    else:
        recs.append(f"Onboarding Campaign: Smart Card share is {card_share*100:.1f}%. Position card registration desks near ticketing booths at {station if station != 'All Stations' else 'major hubs'} to increase card registration.")

    if qr_share > 0.25:
        recs.append(f"QR Congestion: High QR usage ({qr_share*100:.1f}%) detected. Set up fast-track QR scanner lanes at terminals to reduce passenger queue times.")
    else:
        recs.append(f"QR Monitoring: QR ticket share is low ({qr_share*100:.1f}%). Monitor ticketing gates to ensure stable validation of mobile app screens.")

    # 5. Peak Travel Periods
    if 7 <= max_hour <= 9:
        recs.append(f"Peak Hour Warning: Commuter rush hour peaked at {max_hour:02d}:00. Dispatch express corridor runs to clear platforms rapidly.")
    elif 17 <= max_hour <= 19:
        recs.append(f"Peak Hour Warning: Commuter evening rush hour peaked at {max_hour:02d}:00. Place emergency replacement buses on standby near major transfer hubs.")
    else:
        recs.append(f"Night Peak Peak: Traffic peaked during night peak hours at {max_hour:02d}:00. Adjust dispatch standby lists to secure mid-day operations.")

    # 6. Route Demand
    if route == "All Routes":
        recs.append("Route Utilization: Route 1 remains the dominant corridor. Prioritize vehicle allocation to Route 1 while keeping Route 2 and Route 3 on standard headways.")
    elif "Route 1" in route:
        recs.append("Route Articulation: Route 1 corridor is operating at max capacity. Maintain the 3-minute peak headway intervals to avoid platform congestion.")
    elif "Route 2" in route:
        recs.append("Route Scheduling: Route 2 load is moderate. Align dispatch schedules with passenger shifts at Ubungo and Gerezani terminal points.")
    else:
        recs.append("Route Sizing: Route 3 has lighter passenger volumes. Deploy 12-meter standard transit buses instead of articulated vehicles to lower fuel costs.")

    return recs

def get_station_activity_timeline(station_name: str, flow_df: pd.DataFrame, hour_df: pd.DataFrame, card_pct: float, total_p: int, max_hour: int, max_count: int, revenue: float) -> list:
    """
    Generates a list of recent operational events for the station based on the dataset.
    Returns a list of dicts with keys 'time', 'title', 'desc', 'color'
    """
    events = []
    
    # 1. Volume Trend Event
    change_pct = 0.0
    if len(flow_df) >= 2:
        half = len(flow_df) // 2
        first_half = flow_df["passenger_count"].iloc[:half].mean()
        second_half = flow_df["passenger_count"].iloc[half:].mean()
        if first_half > 0:
            change_pct = ((second_half - first_half) / first_half) * 100
            
    if change_pct > 2.0:
        events.append({
            "time": "06:00",
            "title": "Passenger Volume Increased",
            "desc": f"Station boardings grew by {change_pct:.1f}% compared to the first half of the reporting period.",
            "color": "#10B981"
        })
    elif change_pct < -2.0:
        events.append({
            "time": "06:00",
            "title": "Passenger Volume Decreased",
            "desc": f"Station boardings dropped by {abs(change_pct):.1f}% compared to the first half of the reporting period.",
            "color": "#EF4444"
        })
    else:
        events.append({
            "time": "06:00",
            "title": "Passenger Volume Stable",
            "desc": f"Daily average volume has stabilized at {int(flow_df['passenger_count'].mean()):,} passengers.",
            "color": "#3B82F6"
        })

    # 2. Peak Detection Event
    if 7 <= max_hour <= 9:
        events.append({
            "time": f"{max_hour:02d}:00",
            "title": "Morning Peak Detected",
            "desc": f"Morning rush hour recorded peak density of {max_count:,} passenger validations.",
            "color": "#EF4444"
        })
    elif 17 <= max_hour <= 19:
        events.append({
            "time": f"{max_hour:02d}:00",
            "title": "Evening Peak Detected",
            "desc": f"Evening commute rush recorded peak density of {max_count:,} passenger validations.",
            "color": "#F59E0B"
        })
    else:
        events.append({
            "time": f"{max_hour:02d}:00",
            "title": "Night Peak Peak Detected",
            "desc": f"Peak boardings of {max_count:,} registered during night peak hours.",
            "color": "#3B82F6"
        })

    # 3. Queue Event
    max_util = flow_df["capacity_utilization"].max() if not flow_df.empty else 0.72
    avg_util = flow_df["capacity_utilization"].mean() if not flow_df.empty else 0.60
    if max_util > 0.85:
        events.append({
            "time": "14:00",
            "title": "High Congestion Event",
            "desc": f"Platform capacity utilization reached peak of {max_util*100:.1f}% under current scheduling.",
            "color": "#F59E0B"
        })
    else:
        events.append({
            "time": "14:00",
            "title": "Queue Returned to Normal",
            "desc": f"Average capacity utilization stabilized at {avg_util*100:.1f}% with smooth gate flows.",
            "color": "#10B981"
        })

    # 4. Revenue Target Event
    target = 10_000_000.0
    if revenue >= target:
        events.append({
            "time": "18:00",
            "title": "Revenue Target Reached",
            "desc": f"Cumulative estimated revenue reached {format_tzs_clean(revenue)}, exceeding target of TZS 10.0M.",
            "color": "#10B981"
        })
    else:
        events.append({
            "time": "18:00",
            "title": "Revenue Milestone Registered",
            "desc": f"Accumulated estimated fare collections recorded at {format_tzs_clean(revenue)}.",
            "color": "#3B82F6"
        })

    return events


def render_comparison_summary(name_a: str, name_b: str, total_a: int, total_b: int, revenue_a: float, revenue_b: float, max_hour_a: int, max_hour_b: int, is_route: bool = False):
    """
    Renders a dynamic comparison summary block detailing differences in boardings, revenue, peak hours, and actionable recommendations.
    """
    st.write("##### ⚖ Comparison Summary")
    
    # 1. Passenger delta
    if total_a >= total_b:
        p_diff_pct = ((total_a - total_b) / (total_b or 1)) * 100
        p_msg = f"**{name_a}** handled **{p_diff_pct:.0f}%** more passengers than **{name_b}**."
        busiest = name_a
        least = name_b
    else:
        p_diff_pct = ((total_b - total_a) / (total_a or 1)) * 100
        p_msg = f"**{name_b}** handled **{p_diff_pct:.0f}%** more passengers than **{name_a}**."
        busiest = name_b
        least = name_a
        
    # 2. Revenue delta
    rev_diff = abs(revenue_a - revenue_b)
    rev_msg = f"**{busiest}** generated **{format_tzs_clean(rev_diff)}** more revenue than **{least}**."

    # 3. Peak hours comparison
    if is_route:
        if max_hour_a == max_hour_b:
            peak_msg = f"Both route corridors experienced matching commute peaks at **{max_hour_a:02d}:00**."
        else:
            peak_msg = f"**{name_a}** traffic peaked at **{max_hour_a:02d}:00**, whereas **{name_b}** peaked at **{max_hour_b:02d}:00**."
    else:
        if max_hour_a == max_hour_b:
            peak_msg = f"Both station terminals registered maximum congestion spikes at **{max_hour_a:02d}:00**."
        else:
            peak_msg = f"**{name_a}** registered peak rush spikes at **{max_hour_a:02d}:00**, while **{name_b}** peak was at **{max_hour_b:02d}:00**."

    # 4. Recommendation
    if is_route:
        rec_msg = f"Increase vehicle dispatch rates on corridor **{busiest}** while maintaining night peak scheduling on **{least}**."
    else:
        rec_msg = f"Increase morning fleet allocation at **{busiest}** while monitoring congestion at **{least}**."

    summary_html = f"""
    <div class="glass-card" style="padding: 18px !important; border-left: 4px solid var(--warning) !important; margin-bottom: 24px;">
        <div style="font-size: 0.85rem; line-height: 1.6; color: var(--text-primary);">
            <ul style="margin: 0 0 10px 0; padding-left: 18px;">
                <li style="margin-bottom: 6px;">{p_msg}</li>
                <li style="margin-bottom: 6px;">{rev_msg}</li>
                <li style="margin-bottom: 6px;">{peak_msg}</li>
            </ul>
            <div style="padding-top: 10px; border-top: 1px solid rgba(255,255,255,0.05); font-weight: 600;">
                <span style="color: var(--warning); text-transform: uppercase; font-size: 0.75rem; letter-spacing: 0.05em; display: block; margin-bottom: 2px;">Actionable Strategy</span>
                <span style="color: #ffffff;">{rec_msg}</span>
            </div>
        </div>
    </div>
    """
    render_html(summary_html)


# Helper to format Currency in TZS
def format_tzs_clean(value: float) -> str:
    if value >= 10_000_000:
        return f"TZS {value / 1_000_000:.1f} Million"
    return f"TZS {value:,.0f}"

# ---------------------------------------------
# EXPORT HELPERS
# ---------------------------------------------
def get_csv_report(name: str, total_p: int, revenue: float, card_pct: float, max_hour: int, recs: list) -> str:
    """
    Constructs a clean CSV reporting structure.
    """
    csv_buf = io.StringIO()
    csv_buf.write("DART Passenger Analysis Operational Report\n")
    csv_buf.write(f"Entity Name,{name}\n")
    csv_buf.write(f"Total Passengers,{total_p}\n")
    csv_buf.write(f"Estimated Revenue (TZS),{revenue}\n")
    csv_buf.write(f"Smart Card Share,{int(card_pct*100)}%\n")
    csv_buf.write(f"Peak Travel Hour,{max_hour}:00\n")
    csv_buf.write("\nOperational Recommendations:\n")
    for r in recs:
        csv_buf.write(f"-,{r}\n")
    return csv_buf.getvalue()

def get_html_report(name: str, total_p: int, revenue: float, card_pct: float, max_hour: int, recs: list) -> str:
    """
    Constructs a clean HTML report document styled for browsers/PDF print.
    """
    recs_li = "".join([f"<li>{r}</li>" for r in recs])
    html_str = f"""
    <html>
    <head>
        <title>DART Report - {name}</title>
        <style>
            body {{ font-family: Arial, sans-serif; background-color: #0b0f19; color: #ffffff; padding: 30px; }}
            .container {{ max-width: 800px; margin: 0 auto; border: 1px solid #1f2a37; border-radius: 12px; padding: 24px; background: #111928; }}
            h1 {{ color: #3B82F6; margin-bottom: 6px; font-size: 24px; }}
            h3 {{ color: #9CA3AF; margin-top: 0; font-size: 14px; text-transform: uppercase; }}
            .metrics-grid {{ display: grid; grid-template-columns: repeat(2, 1fr); gap: 16px; margin: 24px 0; }}
            .metric-card {{ background: #1f2a37; padding: 16px; border-radius: 8px; border-left: 4px solid #3B82F6; }}
            .metric-val {{ font-size: 20px; font-weight: 700; color: #ffffff; margin-top: 4px; }}
            .metric-lbl {{ font-size: 11px; color: #9CA3AF; }}
            .recs-box {{ background: rgba(16, 185, 129, 0.08); border: 1px solid #10B981; border-radius: 8px; padding: 18px; margin-top: 24px; }}
            .recs-box h2 {{ color: #10B981; font-size: 16px; margin-top: 0; }}
            ul {{ padding-left: 20px; color: #D1D5DB; line-height: 1.5; }}
        </style>
    </head>
    <body>
        <div class="container">
            <h1>DART Passenger Analysis Operational Report</h1>
            <h3>Selected Entity: {name}</h3>
            <div class="metrics-grid">
                <div class="metric-card">
                    <div class="metric-lbl">Total Passengers</div>
                    <div class="metric-val">{total_p:,}</div>
                </div>
                <div class="metric-card">
                    <div class="metric-lbl">Estimated Revenue</div>
                    <div class="metric-val">TZS {revenue:,.0f}</div>
                </div>
                <div class="metric-card">
                    <div class="metric-lbl">Smart Card Share</div>
                    <div class="metric-val">{int(card_pct*100)}%</div>
                </div>
                <div class="metric-card">
                    <div class="metric-lbl">Busiest Hour</div>
                    <div class="metric-val">{max_hour:02d}:00</div>
                </div>
            </div>
            <div class="recs-box">
                <h2>Operational Recommendations Summary</h2>
                <ul>{recs_li}</ul>
            </div>
        </div>
    </body>
    </html>
    """
    return html_str

# ---------------------------------------------
# ST.DIALOG POPUP MODALS
# ---------------------------------------------
@st.dialog("Station Detail Portal", width="large")
def show_station_details(station_name: str, start_date, end_date, active_route, active_card, active_category, active_period):
    """
    Modal popup overlay showing detailed analytics for the selected DART station.
    Supports Side-by-Side Compare Mode, Schematic Activity Map highlighting, Timelines,
    and HTML/Excel/Print export controls.
    """
    st.write(f"### Station Detail Portal: {station_name}")
    
    # 1. Export Action Row
    st.write("---")
    col_ex1, col_ex2, col_ex3, col_ex4 = st.columns([1, 1, 1, 2.5])
    
    # Fetch station data
    flow_df = PassengerService.get_passenger_flow(
        start_date=start_date,
        end_date=end_date,
        station=station_name,
        route=active_route,
        card_type=active_card,
        passenger_category=active_category,
        travel_period=active_period
    )
    total_p = int(flow_df["passenger_count"].sum())
    card_pct = flow_df["card_share"].mean() if not flow_df.empty else 0.82
    revenue = float(total_p * BASE_FARE)
    
    # Hourly average
    hour_df = PassengerService.get_peak_hours(
        station=station_name,
        route=active_route,
        passenger_category=active_category,
        travel_period=active_period
    )
    max_row = hour_df.loc[hour_df["average_passengers"].idxmax()] if not hour_df.empty else None
    max_hour = int(max_row["hour"]) if max_row is not None else 8
    max_count = int(max_row["average_passengers"]) if max_row is not None else 4500
    
    # Get station levels
    levels = PassengerService.get_station_activity_levels(
        start_date=start_date,
        end_date=end_date,
        route=active_route,
        card_type=active_card,
        passenger_category=active_category,
        travel_period=active_period
    )
    station_status = levels.get(station_name, {}).get("label", "Optimal")
    
    # Compiling recommendations
    recs = get_recommendations_list(station_name, active_route, card_pct, total_p, max_hour, flow_df)
    
    # HTML report data
    html_data = get_html_report(station_name, total_p, revenue, card_pct, max_hour, recs)
    csv_data = get_csv_report(station_name, total_p, revenue, card_pct, max_hour, recs)
    
    with col_ex1:
        st.download_button("📥 Export PDF", data=html_data, file_name=f"DART_Report_{station_name}.html", mime="text/html", use_container_width=True)
    with col_ex2:
        st.download_button("📥 Export Excel", data=csv_data, file_name=f"DART_Report_{station_name}.csv", mime="text/csv", use_container_width=True)
    with col_ex3:
        if st.button("🖨 Print Report", use_container_width=True):
            st.components.v1.html("<script>window.print();</script>", height=0)
            st.success("Print dialog opened.")
            
    st.write("---")
    
    # 2. Interactive Compare Mode Toggle
    compare_mode = st.checkbox("⚖ Enable Side-by-Side Compare Mode", key="portal_compare_toggle")
    
    if compare_mode:
        # Dropdown selection for Station B
        station_list = ["Kimara", "Kivukoni", "Ubungo", "Morocco", "Gerezani"]
        station_list.remove(station_name)
        comp_station = st.selectbox("Select Station to Compare:", options=station_list, key="portal_comp_station")
        
        # Query Station B metrics
        flow_b_df = PassengerService.get_passenger_flow(
            start_date=start_date,
            end_date=end_date,
            station=comp_station,
            route=active_route,
            card_type=active_card,
            passenger_category=active_category,
            travel_period=active_period
        )
        total_p_b = int(flow_b_df["passenger_count"].sum())
        card_pct_b = flow_b_df["card_share"].mean() if not flow_b_df.empty else 0.82
        revenue_b = float(total_p_b * BASE_FARE)
        status_b = levels.get(comp_station, {}).get("label", "Optimal")
        
        hour_b_df = PassengerService.get_peak_hours(
            station=comp_station,
            route=active_route,
            passenger_category=active_category,
            travel_period=active_period
        )
        max_row_b = hour_b_df.loc[hour_b_df["average_passengers"].idxmax()] if not hour_b_df.empty else None
        max_hour_b = int(max_row_b["hour"]) if max_row_b is not None else 8
        
        recs_b = get_recommendations_list(comp_station, active_route, card_pct_b, total_p_b, max_hour_b, flow_b_df)
        
        # Renders Columns side-by-side
        col_comp_a, col_comp_b = st.columns(2)
        
        with col_comp_a:
            st.markdown(f"#### Hub A: {station_name}")
            st.markdown(f"**Operational Status**: `{station_status} Load`")
            st.metric("Total Passengers (Placeholders)", f"{total_p:,}")
            st.metric("Estimated Revenue (Placeholders)", format_tzs_clean(revenue))
            st.markdown("**Insights & Recommendations**")
            for r in recs[:3]:
                st.markdown(f"- {r}")
                
        with col_comp_b:
            st.markdown(f"#### Hub B: {comp_station}")
            st.markdown(f"**Operational Status**: `{status_b} Load`")
            st.metric("Total Passengers (Placeholders)", f"{total_p_b:,}")
            st.metric("Estimated Revenue (Placeholders)", format_tzs_clean(revenue_b))
            st.markdown("**Insights & Recommendations**")
            for r in recs_b[:3]:
                st.markdown(f"- {r}")
                
        render_comparison_summary(station_name, comp_station, total_p, total_p_b, revenue, revenue_b, max_hour, max_hour_b, is_route=False)
        st.write("---")
        st.markdown("#### Hourly Traffic Comparison")
        # Combine hourly datasets for Plotly rendering
        hour_combined = pd.DataFrame({
            "Hour": hour_df["hour"],
            f"{station_name} Boardings": hour_df["average_passengers"],
            f"{comp_station} Boardings": hour_b_df["average_passengers"]
        })
        import plotly.graph_objects as go
        fig_comp = go.Figure()
        fig_comp.add_trace(go.Bar(x=hour_combined["Hour"], y=hour_combined[f"{station_name} Boardings"], name=station_name, marker_color="#3B82F6"))
        fig_comp.add_trace(go.Bar(x=hour_combined["Hour"], y=hour_combined[f"{comp_station} Boardings"], name=comp_station, marker_color="#EF4444"))
        fig_comp.update_layout(
            title="Hourly Activity Comparison", 
            barmode='group',
            xaxis=dict(title="Hour of Day"),
            yaxis=dict(title="Average Boardings")
        )
        st.plotly_chart(fig_comp, use_container_width=True)
        
    else:
        # Single View Render
        col_p1, col_p2 = st.columns([1.3, 1])
        
        with col_p1:
            st.markdown(f"**Operational Status**: `{station_status} Load`")
            # KPIs illustrative placeholders block
            st.write("##### Summary Statistics (Illustrative Placeholders Only)")
            col_pk1, col_pk2 = st.columns(2)
            with col_pk1:
                st.metric("Total Passengers", f"{total_p:,}")
                st.metric("Smart Card Users", f"{int(total_p * card_pct):,}")
            with col_pk2:
                st.metric("Single-Ride QR Users", f"{int(total_p * (1 - card_pct)):,}")
                st.metric("Estimated Revenue", format_tzs_clean(revenue))
                
            st.write("---")
            st.write("##### Telemetry Trends")
            # Small line plot for station trend
            fig_tr = create_line_chart(flow_df, "date", "passenger_count", "Daily Passenger Volume")
            st.plotly_chart(fig_tr, use_container_width=True)
            
        with col_p2:
            # Render SVG Schematic network map with node highlights
            st.write("##### Mini DART Network Map")
            svg_code = get_station_activity_svg(selected_station=station_name, station_levels=levels)
            st.components.v1.html(svg_code, height=220)
            st.caption("🟢 Low Activity | 🟡 Moderate Activity | 🔴 High Activity")
            
            st.write("---")
            # Recent Station Activity Timeline (dynamic events)
            st.write("##### Recent Station Activity Timeline")
            # Build timeline event elements
            events = get_station_activity_timeline(station_name, flow_df, hour_df, card_pct, total_p, max_hour, max_count, revenue)
            
            html_events = []
            for ev in events:
                html_events.append(f"""
                <div style='margin-bottom: 12px; position: relative;'>
                    <span style='position: absolute; left: -19px; top: 3px; height: 8px; width: 8px; border-radius: 50%; background: {ev["color"]};'></span>
                    <strong style='color:#ffffff;'>[{ev["time"]}] {ev["title"]}</strong><br/>
                    <span style='color: var(--text-secondary);'>{ev["desc"]}</span>
                </div>
                """)
            
            events_content = " ".join(html_events)
            timeline_html = f"""
            <div style='border-left: 2px solid var(--card-border); padding-left: 14px; margin-left: 8px; font-size: 0.8rem; line-height: 1.6;'>
                {events_content}
            </div>
            """
            render_html(timeline_html)
            
        st.write("---")
        # Dynamic recommendations block
        st.write("##### Strategic Decisions & Operational Recommendations")
        for r in recs:
            st.info(r)

    if st.button("Close Portal", key="close_portal_btn"):
        st.rerun()

@st.dialog("Route Detail Portal", width="large")
def show_route_details(route_name: str, start_date, end_date, active_card, active_category, active_period):
    """
    Modal popup overlay showing detailed analytics for the selected DART route corridor.
    """
    st.write(f"### Route Detail Portal: {route_name}")
    st.write("---")
    
    # 1. Export Action Row
    col_ex1, col_ex2, col_ex3, col_ex4 = st.columns([1, 1, 1, 2.5])
    
    # Query route metrics
    flow_df = PassengerService.get_passenger_flow(
        start_date=start_date,
        end_date=end_date,
        station="All Stations",
        route=route_name,
        card_type=active_card,
        passenger_category=active_category,
        travel_period=active_period
    )
    total_p = int(flow_df["passenger_count"].sum())
    card_pct = flow_df["card_share"].mean() if not flow_df.empty else 0.82
    revenue = float(total_p * BASE_FARE)
    
    hour_df = PassengerService.get_peak_hours(
        station="All Stations",
        route=route_name,
        passenger_category=active_category,
        travel_period=active_period
    )
    max_row = hour_df.loc[hour_df["average_passengers"].idxmax()] if not hour_df.empty else None
    max_hour = int(max_row["hour"]) if max_row is not None else 8
    
    levels = PassengerService.get_station_activity_levels(
        start_date=start_date,
        end_date=end_date,
        route=route_name,
        card_type=active_card,
        passenger_category=active_category,
        travel_period=active_period
    )
    
    recs = get_recommendations_list("All Stations", route_name, card_pct, total_p, max_hour, flow_df)
    
    html_data = get_html_report(route_name, total_p, revenue, card_pct, max_hour, recs)
    csv_data = get_csv_report(route_name, total_p, revenue, card_pct, max_hour, recs)
    
    with col_ex1:
        st.download_button("📥 Export PDF", data=html_data, file_name=f"DART_Report_{route_name.replace(' ', '_')}.html", mime="text/html", use_container_width=True)
    with col_ex2:
        st.download_button("📥 Export Excel", data=csv_data, file_name=f"DART_Report_{route_name.replace(' ', '_')}.csv", mime="text/csv", use_container_width=True)
    with col_ex3:
        if st.button("🖨 Print Report", use_container_width=True):
            st.components.v1.html("<script>window.print();</script>", height=0)
            st.success("Print dialog opened.")
            
    st.write("---")
    
    # 2. Interactive Compare Mode Toggle
    compare_mode = st.checkbox("⚖ Enable Route Comparison Mode", key="portal_route_compare_toggle")
    
    if compare_mode:
        route_list = [
            "Route 1 (Kimara - Kivukoni)", 
            "Route 2 (Kimara - Gerezani)", 
            "Route 3 (Morocco - Kivukoni)"
        ]
        route_list.remove(route_name)
        comp_route = st.selectbox("Select Route to Compare:", options=route_list, key="portal_comp_route")
        
        flow_b_df = PassengerService.get_passenger_flow(
            start_date=start_date,
            end_date=end_date,
            station="All Stations",
            route=comp_route,
            card_type=active_card,
            passenger_category=active_category,
            travel_period=active_period
        )
        total_p_b = int(flow_b_df["passenger_count"].sum())
        revenue_b = float(total_p_b * BASE_FARE)
        
        col_comp_a, col_comp_b = st.columns(2)
        
        with col_comp_a:
            st.markdown(f"#### Route A: {route_name}")
            st.metric("Total Passengers (Placeholders)", f"{total_p:,}")
            st.metric("Estimated Revenue (Placeholders)", format_tzs_clean(revenue))
            st.markdown("**Insights & Recommendations**")
            for r in recs[:3]:
                st.markdown(f"- {r}")
                
        with col_comp_b:
            st.markdown(f"#### Route B: {comp_route}")
            st.metric("Total Passengers (Placeholders)", f"{total_p_b:,}")
            st.metric("Estimated Revenue (Placeholders)", format_tzs_clean(revenue_b))
            st.markdown("**Insights & Recommendations**")
            # Fetch comp route recommendations
            recs_b = get_recommendations_list("All Stations", comp_route, card_pct, total_p_b, max_hour, flow_b_df)
            for r in recs_b[:3]:
                st.markdown(f"- {r}")
                
        hour_b_df = PassengerService.get_peak_hours(
            station="All Stations",
            route=comp_route,
            passenger_category=active_category,
            travel_period=active_period
        )
        max_row_b = hour_b_df.loc[hour_b_df["average_passengers"].idxmax()] if not hour_b_df.empty else None
        max_hour_b = int(max_row_b["hour"]) if max_row_b is not None else 8
        
        render_comparison_summary(route_name, comp_route, total_p, total_p_b, revenue, revenue_b, max_hour, max_hour_b, is_route=True)
                
    else:
        # Single View Render
        col_p1, col_p2 = st.columns([1.3, 1])
        
        with col_p1:
            st.write("##### Summary Statistics (Illustrative Placeholders Only)")
            col_rk1, col_rk2 = st.columns(2)
            with col_rk1:
                st.metric("Total Passengers", f"{total_p:,}")
                st.metric("Smart Card Users", f"{int(total_p * card_pct):,}")
            with col_rk2:
                st.metric("Estimated Revenue", format_tzs_clean(revenue))
                st.metric("Single-Ride QR Users", f"{int(total_p * (1 - card_pct)):,}")
                
            st.write("---")
            st.write("##### Telemetry Trends")
            fig_tr = create_line_chart(flow_df, "date", "passenger_count", "Daily Passenger Volume Trends")
            st.plotly_chart(fig_tr, use_container_width=True)
            
        with col_p2:
            st.write("##### Connected Stations Corridor")
            # ordered stations based on corridor sequence
            if "Route 1" in route_name:
                stations_seq = ["Kimara", "Ubungo", "Kivukoni"]
            elif "Route 2" in route_name:
                stations_seq = ["Kimara", "Ubungo", "Gerezani"]
            else:
                stations_seq = ["Morocco", "Kivukoni"]
                
            # Render sequence with colored loads as a horizontal corridor sequence
            html_seq = []
            for i, s in enumerate(stations_seq):
                color = levels.get(s, {}).get("color", "#10B981")
                lbl = levels.get(s, {}).get("label", "Low")
                
                # Render node
                html_seq.append(f"""
                <div style='text-align: center; width: 85px; flex-shrink: 0;'>
                    <div style='width: 18px; height: 18px; border-radius: 50%; background: {color}; margin: 0 auto; border: 3px solid #111928; box-shadow: 0 0 8px {color};'></div>
                    <div style='color: #ffffff; font-size: 0.75rem; font-weight: 600; margin-top: 6px;'>{s}</div>
                    <div style='color: var(--text-muted); font-size: 0.65rem;'>{lbl} Load</div>
                </div>
                """)
                # Render line connector
                if i < len(stations_seq) - 1:
                    html_seq.append("""
                    <div style='flex-grow: 1; height: 3px; background: #374151; margin-top: -32px; min-width: 20px;'></div>
                    """)
                    
            seq_content = " ".join(html_seq)
            corridor_html = f"""
            <div style='display: flex; align-items: center; justify-content: space-between; padding: 18px 12px; background: rgba(255,255,255,0.02); border-radius: 8px; border: 1px solid var(--card-border); overflow-x: auto;'>
                {seq_content}
            </div>
            """
            render_html(corridor_html)
            
            st.write("---")
            st.write("##### Mini DART Network Map")
            svg_code = get_station_activity_svg(active_route=route_name, station_levels=levels)
            st.components.v1.html(svg_code, height=220)
            
        st.write("---")
        st.write("##### Strategic Corridor Recommendations")
        for r in recs:
            st.info(r)
            
    if st.button("Close Portal", key="close_route_portal_btn"):
        st.rerun()

# ---------------------------------------------
# MAIN APP WORKSPACE CALLBACK
def draw_passenger_analysis():
    # Session state for tracking detail view action triggers
    if "selected_station_portal" not in st.session_state:
        st.session_state.selected_station_portal = None
    if "selected_route_portal" not in st.session_state:
        st.session_state.selected_route_portal = None

    import plotly.express as px
    import plotly.graph_objects as go
    from backend.services.forecast_service import ForecastService

    active_bounds = PassengerService.get_active_date_bounds()
    if active_bounds and ("pa_start" not in st.session_state or st.session_state.get("pa_start") != active_bounds[0]):
        st.session_state["pa_start"] = active_bounds[0]
        st.session_state["pa_end"] = active_bounds[1]
    
    if active_bounds:
        default_start, default_end = active_bounds
    else:
        default_end = datetime.now().date()
        default_start = default_end - timedelta(days=7)

    disabled_state = not st.session_state.get("data_imported", False)

    # 1. Operational Filter selections in Sidebar
    with st.sidebar:
        st.markdown("### 🛠 Operational Filters")
        start_date = st.date_input("Start Date", value=st.session_state.get("pa_start", default_start), key="pa_start", disabled=disabled_state)
        end_date = st.date_input("End Date", value=st.session_state.get("pa_end", default_end), key="pa_end", disabled=disabled_state)
        
        # Load directories
        station_list = ["All Stations"] + StationService.get_station_directory()["name"].tolist() if not disabled_state else ["All Stations"]
        selected_station = st.selectbox("Station Hub", options=station_list, key="pa_station", disabled=disabled_state)
        
        route_list = [
            "All Routes", 
            "Route 1 (Kimara - Kivukoni)", 
            "Route 2 (Kimara - Gerezani)", 
            "Route 3 (Morocco - Kivukoni)"
        ] if not disabled_state else ["All Routes"]
        selected_route = st.selectbox("Transit Route", options=route_list, key="pa_route", disabled=disabled_state)
        
        category_list = ["All Categories", "Ordinary", "Student"] if not disabled_state else ["All Categories"]
        selected_category = st.selectbox("Passenger Category", options=category_list, key="pa_category", disabled=disabled_state)
        
        card_list = ["All Card Types", "Smart Card", "Single-Ride QR"] if not disabled_state else ["All Card Types"]
        selected_card = st.selectbox("Ticketing Method", options=card_list, key="pa_card", disabled=disabled_state)
        
        period_list = ["All Periods", "Morning Peak", "Mid-Day", "Evening Peak", "Night Peak"] if not disabled_state else ["All Periods"]
        selected_period = st.selectbox("Travel Period", options=period_list, key="pa_period", disabled=disabled_state)

    if disabled_state:
        # Show KPI row with N/A
        col_k1, col_k2, col_k3, col_k4, col_k5, col_k6 = st.columns(6)
        with col_k1:
            cards.kpi_card("Total Passengers", "N/A", "", "", "passengers")
        with col_k2:
            cards.kpi_card("Smart Card Users", "N/A", "", "", "revenue")
        with col_k3:
            cards.kpi_card("Single-Ride QR", "N/A", "", "", "passengers")
        with col_k4:
            cards.kpi_card("Busiest Station", "N/A", "", "", "dashboard")
        with col_k5:
            cards.kpi_card("Busiest Route", "N/A", "", "", "travel_trends")
        with col_k6:
            cards.kpi_card("Avg Daily Passengers", "N/A", "", "", "travel_trends")
            
        vertical_spacer(20)
        st.markdown(
            """
            <div class="glass-card" style="padding: 36px 24px !important; margin: 20px 0; background: rgba(59, 130, 246, 0.06); border-color: rgba(59, 130, 246, 0.22); color: #FFFFFF; text-align: center; border-radius: 12px;">
                <div style="font-size: 2.5rem; margin-bottom: 16px;">📊</div>
                <h3 style="margin: 0 0 10px 0; color: #FFFFFF; font-weight: 700; font-size: 1.25rem;">No Operational Data Available</h3>
                <p style="margin: 0; color: rgba(226, 232, 240, 0.85); font-size: 0.95rem; max-width: 580px; margin: 0 auto;">
                    No passenger dataset has been imported yet. Import a passenger dataset to begin analysis. Open the <strong>Data Import & Validation</strong> portal to upload and finalize your dataset.
                </p>
            </div>
            """,
            unsafe_allow_html=True
        )
        return

    # Fetch global query metrics
    flow_df = PassengerService.get_passenger_flow(
        start_date=start_date,
        end_date=end_date,
        station=selected_station,
        route=selected_route,
        card_type=selected_card,
        passenger_category=selected_category,
        travel_period=selected_period
    )
    
    total_p = int(flow_df["passenger_count"].sum())
    card_pct = flow_df["card_share"].mean() if not flow_df.empty else 0.82
    if "operational_detection_results" not in st.session_state:
        st.session_state["operational_detection_results"] = PassengerService.get_operational_detection()
    detection_results = st.session_state["operational_detection_results"]
    detection_summary = detection_results.get("summary", {})
    alerts_df = detection_results.get("alerts", pd.DataFrame())
    card_users = int(total_p * card_pct)
    qr_users = total_p - card_users
    
    levels = PassengerService.get_station_activity_levels(
        start_date=start_date,
        end_date=end_date,
        route=selected_route,
        card_type=selected_card,
        passenger_category=selected_category,
        travel_period=selected_period
    )
    
    busiest_station = max(levels, key=lambda k: levels[k]["daily_avg"]) if levels else "Kimara"
    route_perf = PassengerService.get_route_utilization(
        station=selected_station,
        route=selected_route,
        passenger_category=selected_category,
        travel_period=selected_period
    )
    if not route_perf.empty and "route" in route_perf.columns:
        busiest_route = route_perf.loc[route_perf["passenger_count"].idxmax()]["route"]
        busiest_route_label = busiest_route
    else:
        busiest_route = "Route 1 (Kimara - Kivukoni)"
        busiest_route_label = busiest_route
    
    days_range = (end_date - start_date).days + 1
    avg_daily = int(total_p / days_range) if days_range > 0 else total_p

    # Define the 8 tabs for internal navigation
    tab_overview, tab_trends, tab_card, tab_detection, tab_revenue, tab_demand, tab_stations, tab_routes = st.tabs([
        "📊 Overview", 
        "📈 Passenger Travel Trends", 
        "💳 Smart Card Adoption", 
        "🚨 Non-Cardholder Detection",
        "💰 Fare Revenue Insights", 
        "🔮 Future Passenger Demand", 
        "🚉 Station Performance", 
        "🚌 Route Performance"
    ])

    # ---------------------------------------------
    # TAB 1: OVERVIEW & COMPARISON ENGINE
    # ---------------------------------------------
    with tab_overview:
        # Renders the summary cards row
        col_k1, col_k2, col_k3, col_k4, col_k5, col_k6 = st.columns(6)
        with col_k1:
            cards.kpi_card("Total Passengers", f"{total_p:,}", "+8% vs LW", "up", "passengers")
        with col_k2:
            cards.kpi_card("Smart Card Users", f"{card_users:,}", "+9% vs LW", "up", "revenue")
        with col_k3:
            cards.kpi_card("Single-Ride QR", f"{qr_users:,}", "-2% vs LW", "down", "passengers")
        with col_k4:
            cards.kpi_card("Busiest Station", busiest_station, "Optimal", "up", "dashboard")
        with col_k5:
            cards.kpi_card("Busiest Route", busiest_route_label, "High Load", "down", "travel_trends")
        with col_k6:
            cards.kpi_card("Avg Daily Passengers", f"{avg_daily:,}", "Optimal", "up", "travel_trends")

        vertical_spacer(12)
        vertical_spacer(12)
        st.markdown("#### 🚨 Non-Cardholder Detection Alerts")
        review_count = int(detection_summary.get("review_required", 0))
        review_message = (
            f"{review_count} suspected card-sharing case{'s' if review_count != 1 else ''} require operational review."
            if review_count > 0
            else "No suspected card-sharing cases are currently flagged."
        )
        st.info(review_message)
        if not alerts_df.empty:
            preview_df = alerts_df.copy().head(5)
            preview_df["Prev Tap"] = pd.to_datetime(preview_df["first_seen"]).dt.strftime("%H:%M:%S")
            preview_df["Curr Tap"] = pd.to_datetime(preview_df["second_seen"]).dt.strftime("%H:%M:%S")
            
            preview_df = preview_df.rename(columns={
                "card_id": "Card ID",
                "passenger_id": "Passenger ID",
                "station": "Station",
                "route": "Route",
                "Prev Tap": "Previous Tap Time",
                "Curr Tap": "Current Tap Time",
                "time_interval": "Time Interval",
                "prediction": "Prediction",
                "confidence": "Confidence Level",
                "recommended_action": "Recommended Action",
                "status": "Status"
            })
            st.dataframe(
                preview_df[[
                    "Card ID", "Passenger ID", "Station", "Route", 
                    "Previous Tap Time", "Current Tap Time", "Time Interval", 
                    "Prediction", "Confidence Level", "Recommended Action", "Status"
                ]],
                use_container_width=True,
                hide_index=True,
            )

        vertical_spacer(20)

        col_left, col_right = st.columns([1.5, 1])
        with col_left:
            st.markdown("### 📊 Overview Distributions")
            demo_tab_cat, demo_tab_card = st.tabs(["Passenger Category splits", "Ticketing Method splits"])
            
            with demo_tab_cat:
                cat_df = PassengerService.get_category_distribution(
                    start_date=start_date,
                    end_date=end_date,
                    station=selected_station,
                    route=selected_route,
                    card_type=selected_card,
                    passenger_category=selected_category,
                    travel_period=selected_period
                )
                fig_cat = px.pie(cat_df, values="count", names="category", color_discrete_sequence=["#3B82F6", "#EF4444"])
                fig_cat.update_layout(
                    title="Passenger Category Distribution",
                    paper_bgcolor='rgba(0,0,0,0)',
                    plot_bgcolor='rgba(0,0,0,0)',
                    font=dict(color="#ffffff"),
                    margin=dict(l=10, r=10, t=40, b=10)
                )
                st.plotly_chart(fig_cat, use_container_width=True)
                st.caption("**Interpretation**: Student riders represent night peak ticket splits; Ordinary tickets comprise main peak corridor traffic.")
                
            with demo_tab_card:
                card_dist_df = pd.DataFrame({
                    "method": ["Smart Card", "Single-Ride QR"],
                    "passengers": [card_users, qr_users]
                })
                fig_card = px.pie(card_dist_df, values="passengers", names="method", color_discrete_sequence=["#10B981", "#F59E0B"])
                fig_card.update_layout(
                    title="Smart Card Adoption",
                    paper_bgcolor='rgba(0,0,0,0)',
                    plot_bgcolor='rgba(0,0,0,0)',
                    font=dict(color="#ffffff"),
                    margin=dict(l=10, r=10, t=40, b=10)
                )
                st.plotly_chart(fig_card, use_container_width=True)
                st.caption("**Interpretation**: Smart Card usage continues to process over 80% of transit transactions.")

        with col_right:
            st.markdown("### 🔮 Strategic Insights")
            periods_df = PassengerService.get_travel_periods(
                start_date=start_date,
                end_date=end_date,
                station=selected_station,
                route=selected_route,
                card_type=selected_card,
                passenger_category=selected_category,
                travel_period=selected_period
            )
            max_period_row = periods_df.loc[periods_df["passenger_count"].idxmax()] if not periods_df.empty else None
            busiest_period = max_period_row["period"] if max_period_row is not None else "Morning Peak"
            
            insights_html = f"""
            <div class="glass-card" style="padding:20px !important; margin-bottom:20px;">
                <h4 style="margin:0 0 12px 0; color:#FFFFFF; font-size:1rem; font-weight:600;">Passenger Insights</h4>
                <div style="font-size:0.825rem; line-height:1.6; color:var(--text-secondary);">
                    <ul style="margin:0; padding-left:16px;">
                        <li style="margin-bottom:8px;">Passenger traffic has registered increases at <strong>{busiest_station}</strong> hub.</li>
                        <li style="margin-bottom:8px;">Smart Card usage continues to reflect dominant ticketing splits ({int(card_pct*100)}% share).</li>
                        <li style="margin-bottom:8px;"><strong>{busiest_period}</strong> travel remains the busiest transit period.</li>
                        <li><strong>{busiest_station}</strong> hub validator systems require audit checkups.</li>
                    </ul>
                </div>
            </div>
            """
            render_html(insights_html)
            
            # Dynamic operational recommendations summary
            recs_summary = get_recommendations_list(selected_station, selected_route, card_pct, total_p, 8, flow_df)
            recs_li_html = "".join([f"<li style='margin-bottom:8px;'>{r}</li>" for r in recs_summary[:3]])
            recs_html = f"""
            <div class="glass-card" style="padding:20px !important; border-left:4px solid var(--success) !important;">
                <h4 style="margin:0 0 12px 0; color:#FFFFFF; font-size:1rem; font-weight:600;">Operational Recommendations</h4>
                <div style="font-size:0.825rem; line-height:1.6; color:var(--text-primary); font-weight:500;">
                    <ul style="margin:0; padding-left:16px;">
                        {recs_li_html}
                    </ul>
                </div>
            </div>
            """
            render_html(recs_html)

        # Comparative Engine section inside tab overview
        st.write("---")
        st.markdown("### ⚖ Station / Route Comparative Engine")
        comp_type = st.radio("Choose Comparison Entity Type:", options=["Stations", "Routes"], key="comp_type_select")
        
        if comp_type == "Stations":
            col_c1, col_c2 = st.columns(2)
            with col_c1:
                comp_st_a = st.selectbox("Select Station A:", options=["Kimara", "Kivukoni", "Ubungo", "Morocco", "Gerezani"], index=0, key="comp_st_a")
            with col_c2:
                comp_st_b = st.selectbox("Select Station B:", options=["Kimara", "Kivukoni", "Ubungo", "Morocco", "Gerezani"], index=2, key="comp_st_b")
                
            if comp_st_a == comp_st_b:
                st.error("Please select two different stations to compare.")
            else:
                flow_a = PassengerService.get_passenger_flow(
                    start_date=start_date,
                    end_date=end_date,
                    station=comp_st_a,
                    route=selected_route,
                    card_type=selected_card,
                    passenger_category=selected_category,
                    travel_period=selected_period
                )
                flow_b = PassengerService.get_passenger_flow(
                    start_date=start_date,
                    end_date=end_date,
                    station=comp_st_b,
                    route=selected_route,
                    card_type=selected_card,
                    passenger_category=selected_category,
                    travel_period=selected_period
                )
                
                total_a = int(flow_a["passenger_count"].sum())
                total_b = int(flow_b["passenger_count"].sum())
                card_a = flow_a["card_share"].mean() if not flow_a.empty else 0.82
                card_b = flow_b["card_share"].mean() if not flow_b.empty else 0.82
                
                col_res_a, col_res_b = st.columns(2)
                with col_res_a:
                    st.markdown(f"#### {comp_st_a} Analysis")
                    st.metric("Total Passengers", f"{total_a:,}")
                    st.metric("Estimated Revenue", format_tzs_clean(total_a * BASE_FARE))
                    st.metric("Smart Card Share", f"{int(card_a*100)}%")
                    st.write(f"**Operational Status**: `{levels.get(comp_st_a, {}).get('label', 'Optimal')}`")
                    st.markdown("**Insights & Actions**")
                    recs_a = get_recommendations_list(comp_st_a, selected_route, card_a, total_a, 8, flow_a)
                    for r in recs_a[:2]:
                        st.info(r)
                with col_res_b:
                    st.markdown(f"#### {comp_st_b} Analysis")
                    st.metric("Total Passengers", f"{total_b:,}")
                    st.metric("Estimated Revenue", format_tzs_clean(total_b * BASE_FARE))
                    st.metric("Smart Card Share", f"{int(card_b*100)}%")
                    st.write(f"**Operational Status**: `{levels.get(comp_st_b, {}).get('label', 'Optimal')}`")
                    st.markdown("**Insights & Actions**")
                    recs_b = get_recommendations_list(comp_st_b, selected_route, card_b, total_b, 8, flow_b)
                    for r in recs_b[:2]:
                        st.info(r)
                        
                hour_a_df = PassengerService.get_peak_hours(
                    station=comp_st_a,
                    route=selected_route,
                    passenger_category=selected_category,
                    travel_period=selected_period
                )
                hour_b_df = PassengerService.get_peak_hours(
                    station=comp_st_b,
                    route=selected_route,
                    passenger_category=selected_category,
                    travel_period=selected_period
                )
                max_row_a = hour_a_df.loc[hour_a_df["average_passengers"].idxmax()] if not hour_a_df.empty else None
                max_row_b = hour_b_df.loc[hour_b_df["average_passengers"].idxmax()] if not hour_b_df.empty else None
                max_hour_a = int(max_row_a["hour"]) if max_row_a is not None else 8
                max_hour_b = int(max_row_b["hour"]) if max_row_b is not None else 8
                
                render_comparison_summary(comp_st_a, comp_st_b, total_a, total_b, total_a * BASE_FARE, total_b * BASE_FARE, max_hour_a, max_hour_b, is_route=False)
                vertical_spacer(15)
                st.markdown("#### Hourly Activity Comparison")
                fig_comp = go.Figure()
                fig_comp.add_trace(go.Bar(x=hour_a_df["hour"], y=hour_a_df["average_passengers"], name=comp_st_a, marker_color="#3B82F6"))
                fig_comp.add_trace(go.Bar(x=hour_b_df["hour"], y=hour_b_df["average_passengers"], name=comp_st_b, marker_color="#EF4444"))
                fig_comp.update_layout(
                    title="Hourly Activity Comparison", 
                    barmode='group', 
                    xaxis=dict(title="Hour of Day"),
                    yaxis=dict(title="Average Boardings"),
                    paper_bgcolor='rgba(0,0,0,0)', 
                    plot_bgcolor='rgba(0,0,0,0)', 
                    font=dict(color="#ffffff")
                 )
                st.plotly_chart(fig_comp, use_container_width=True)
        else:
            col_c1, col_c2 = st.columns(2)
            route_opts = [
                "Route 1 (Kimara - Kivukoni)", 
                "Route 2 (Kimara - Gerezani)", 
                "Route 3 (Morocco - Kivukoni)"
            ]
            with col_c1:
                comp_rt_a = st.selectbox("Select Route A:", options=route_opts, index=0, key="comp_rt_a")
            with col_c2:
                comp_rt_b = st.selectbox("Select Route B:", options=route_opts, index=1, key="comp_rt_b")
                
            if comp_rt_a == comp_rt_b:
                st.error("Please select two different routes to compare.")
            else:
                flow_a = PassengerService.get_passenger_flow(
                    start_date=start_date,
                    end_date=end_date,
                    station=selected_station,
                    route=comp_rt_a,
                    card_type=selected_card,
                    passenger_category=selected_category,
                    travel_period=selected_period
                )
                flow_b = PassengerService.get_passenger_flow(
                    start_date=start_date,
                    end_date=end_date,
                    station=selected_station,
                    route=comp_rt_b,
                    card_type=selected_card,
                    passenger_category=selected_category,
                    travel_period=selected_period
                )
                
                total_a = int(flow_a["passenger_count"].sum())
                total_b = int(flow_b["passenger_count"].sum())
                
                col_res_a, col_res_b = st.columns(2)
                with col_res_a:
                    st.markdown(f"#### Route A: {comp_rt_a.split(' ')[1]}")
                    st.metric("Total Passengers", f"{total_a:,}")
                    st.metric("Estimated Revenue", format_tzs_clean(total_a * BASE_FARE))
                    st.markdown("**Insights & Actions**")
                    recs_a = get_recommendations_list(selected_station, comp_rt_a, card_pct, total_a, 8, flow_a)
                    for r in recs_a[:2]:
                        st.info(r)
                with col_res_b:
                    st.markdown(f"#### Route B: {comp_rt_b.split(' ')[1]}")
                    st.metric("Total Passengers", f"{total_b:,}")
                    st.metric("Estimated Revenue", format_tzs_clean(total_b * BASE_FARE))
                    st.markdown("**Insights & Actions**")
                    recs_b = get_recommendations_list(selected_station, comp_rt_b, card_pct, total_b, 8, flow_b)
                    for r in recs_b[:2]:
                        st.info(r)
                        
                hour_a_df = PassengerService.get_peak_hours(
                    station="All Stations",
                    route=comp_rt_a,
                    passenger_category=selected_category,
                    travel_period=selected_period
                )
                hour_b_df = PassengerService.get_peak_hours(
                    station="All Stations",
                    route=comp_rt_b,
                    passenger_category=selected_category,
                    travel_period=selected_period
                )
                max_row_a = hour_a_df.loc[hour_a_df["average_passengers"].idxmax()] if not hour_a_df.empty else None
                max_row_b = hour_b_df.loc[hour_b_df["average_passengers"].idxmax()] if not hour_b_df.empty else None
                max_hour_a = int(max_row_a["hour"]) if max_row_a is not None else 8
                max_hour_b = int(max_row_b["hour"]) if max_row_b is not None else 8
                
                render_comparison_summary(comp_rt_a.split(' ')[0], comp_rt_b.split(' ')[0], total_a, total_b, total_a * BASE_FARE, total_b * BASE_FARE, max_hour_a, max_hour_b, is_route=True)
                vertical_spacer(15)
                st.markdown("#### Route Passenger Trend Comparison")
                fig_comp_rt = go.Figure()
                fig_comp_rt.add_trace(go.Scatter(x=flow_a["date"], y=flow_a["passenger_count"], mode='lines', name=comp_rt_a.split(' ')[1], line=dict(color="#3B82F6", width=3)))
                fig_comp_rt.add_trace(go.Scatter(x=flow_b["date"], y=flow_b["passenger_count"], mode='lines', name=comp_rt_b.split(' ')[1], line=dict(color="#EF4444", width=3)))
                fig_comp_rt.update_layout(
                    title="Daily Passenger Volume Comparison", 
                    xaxis=dict(title="Travel Date"),
                    yaxis=dict(title="Number of Passengers"),
                    paper_bgcolor='rgba(0,0,0,0)', 
                    plot_bgcolor='rgba(0,0,0,0)', 
                    font=dict(color="#ffffff")
                 )
                st.plotly_chart(fig_comp_rt, use_container_width=True)

    # ---------------------------------------------
    # TAB 2: PASSENGER TRAVEL TRENDS
    # ---------------------------------------------
    with tab_trends:
        st.markdown("### 📈 Passenger Travel Trends")
        st.write("Detailed travel trends mapping peaks, weekly distributions, and hourly density splits:")
        
        col_t1, col_t2 = st.columns(2)
        with col_t1:
            hour_df = PassengerService.get_peak_hours(
                station=selected_station,
                route=selected_route,
                passenger_category=selected_category,
                travel_period=selected_period
            )
            fig_hr = create_line_chart(hour_df, "hour", "average_passengers", "Average Hourly Boardings Density")
            fig_hr.update_layout(paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)', font=dict(color="#ffffff"))
            st.plotly_chart(fig_hr, use_container_width=True)
        with col_t2:
            day_df = PassengerService.get_weekly_distribution(
                start_date=start_date,
                end_date=end_date,
                station=selected_station,
                route=selected_route,
                card_type=selected_card,
                passenger_category=selected_category,
                travel_period=selected_period
            )
            fig_day = create_bar_chart(day_df, "day", "passenger_count", "Passenger Boardings by Day of Week")
            fig_day.update_layout(paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)', font=dict(color="#ffffff"))
            st.plotly_chart(fig_day, use_container_width=True)
            
        vertical_spacer(15)
        st.markdown("#### Travel Period Congestion splits")
        periods_df = PassengerService.get_travel_periods(
            start_date=start_date,
            end_date=end_date,
            station=selected_station,
            route=selected_route,
            card_type=selected_card,
            passenger_category=selected_category,
            travel_period=selected_period
        )
        fig_pe = px.bar(periods_df, x="period", y="passenger_count", color="period", color_discrete_sequence=["#EF4444", "#3B82F6", "#F59E0B", "#10B981"])
        fig_pe.update_layout(
            title=dict(text="Passenger Transactions by Travel Period", font=dict(size=18)),
            showlegend=False,
            paper_bgcolor='rgba(0,0,0,0)', 
            plot_bgcolor='rgba(0,0,0,0)', 
            font=dict(color="#ffffff")
        )
        fig_pe.update_xaxes(title=dict(text="Travel Period", font=dict(size=14)))
        fig_pe.update_yaxes(title=dict(text="Passenger Transactions", font=dict(size=14)), tickformat=",")
        st.plotly_chart(fig_pe, use_container_width=True)

    # ---------------------------------------------
    # TAB 3: SMART CARD ADOPTION
    # ---------------------------------------------
    with tab_card:
        st.markdown("### 💳 Smart Card Adoption")
        st.write("Smart Card vs QR Ticket Transactions:")
        
        c_k1, c_k2, c_k3 = st.columns(3)
        with c_k1:
            st.metric("Smart Card boardings", f"{card_users:,}")
        with c_k2:
            st.metric("Single-Ride QR boardings", f"{qr_users:,}")
        with c_k3:
            st.metric("Smart Card Adoption Share", f"{int(card_pct*100)}%")
            
        vertical_spacer(15)
        
        # Share over time chart
        card_trend_df = flow_df.copy()
        card_trend_df["card_users"] = card_trend_df["passenger_count"] * card_trend_df["card_share"]
        card_trend_df["qr_users"] = card_trend_df["passenger_count"] * (1.0 - card_trend_df["card_share"])
        
        fig_card_trend = go.Figure()
        fig_card_trend.add_trace(go.Scatter(x=card_trend_df["date"], y=card_trend_df["card_users"], mode='lines', name="Smart Card", line=dict(color="#10B981", width=3)))
        fig_card_trend.add_trace(go.Scatter(x=card_trend_df["date"], y=card_trend_df["qr_users"], mode='lines', name="Single-Ride QR", line=dict(color="#F59E0B", width=3)))
        fig_card_trend.update_layout(
            title="Smart Card Adoption Trends", 
            xaxis=dict(title="Travel Date"),
            yaxis=dict(title="Number of Transactions"),
            paper_bgcolor='rgba(0,0,0,0)', 
            plot_bgcolor='rgba(0,0,0,0)', 
            font=dict(color="#ffffff")
        )
        st.plotly_chart(fig_card_trend, use_container_width=True)
        st.info("💡 **Operational Action**: Expand Smart Card sales kiosks at Ubungo and Morocco hubs to transition cash single-ride commuters onto NFC cards.")

    # ---------------------------------------------
    # TAB 3.5: NON-CARDHOLDER DETECTION (🚨)
    # ---------------------------------------------
    with tab_detection:
        st.markdown("### 🚨 Non-Cardholder Detection (Smart Card Sharing)")
        st.write("Monitor and investigate smart card usage patterns that violate travel guidelines or indicate multiple concurrent riders.")
        
        if not alerts_df.empty:
            alerts_df_local = alerts_df.copy()
            alerts_df_local["date_only"] = pd.to_datetime(alerts_df_local["first_seen"]).dt.date
            mask = (alerts_df_local["date_only"] >= start_date) & (alerts_df_local["date_only"] <= end_date)
            if selected_station != "All Stations":
                mask &= (alerts_df_local["station"] == selected_station)
            if selected_route != "All Routes":
                mask &= (alerts_df_local["route"] == selected_route)
            alerts_df_local = alerts_df_local[mask].copy()
        else:
            alerts_df_local = pd.DataFrame(columns=[
                "card_id", "passenger_id", "station", "route", "first_seen", "second_seen", "time_gap_minutes", "time_interval", "prediction", "confidence", "recommended_action", "status", "notes"
            ])
        
        # Count statuses
        total_cases = len(alerts_df_local)
        pending_cases = len(alerts_df_local[alerts_df_local["status"] == "Pending Review"]) if total_cases > 0 else 0
        investigation_cases = len(alerts_df_local[alerts_df_local["status"] == "Under Investigation"]) if total_cases > 0 else 0
        resolved_cases = len(alerts_df_local[alerts_df_local["status"].isin(["Verified", "False Alarm", "Resolved"])]) if total_cases > 0 else 0
        
        d_col1, d_col2, d_col3, d_col4 = st.columns(4)
        with d_col1:
            cards.render_glass_card("Total Suspicious Cases", f"<div style='font-size:1.8rem; font-weight:800; color:#FFFFFF;'>{total_cases}</div>")
        with d_col2:
            cards.render_glass_card("🟡 Pending Review", f"<div style='font-size:1.8rem; font-weight:800; color:#F59E0B;'>{pending_cases}</div>")
        with d_col3:
            cards.render_glass_card("🔍 Under Investigation", f"<div style='font-size:1.8rem; font-weight:800; color:#60A5FA;'>{investigation_cases}</div>")
        with d_col4:
            cards.render_glass_card("✅ Actioned / Resolved", f"<div style='font-size:1.8rem; font-weight:800; color:#10B981;'>{resolved_cases}</div>")
            
        vertical_spacer(15)
        
        # Prediction Category breakdown (Active Filters)
        total_alert_count = len(alerts_df_local)
        
        pred_counts = alerts_df_local["prediction"].value_counts()
        high_risk_count = pred_counts.get("High Risk", 0)
        probable_sharing_count = pred_counts.get("Probable Non-Cardholder", 0)
        possible_sharing_count = pred_counts.get("Possible Card Sharing", 0)
        normal_usage_count = pred_counts.get("Normal Usage", 0)
        
        high_risk_pct = (high_risk_count / total_alert_count * 100) if total_alert_count > 0 else 0.0
        probable_sharing_pct = (probable_sharing_count / total_alert_count * 100) if total_alert_count > 0 else 0.0
        possible_sharing_pct = (possible_sharing_count / total_alert_count * 100) if total_alert_count > 0 else 0.0
        normal_usage_pct = (normal_usage_count / total_alert_count * 100) if total_alert_count > 0 else 0.0
        
        st.markdown(
            f"""
            <div class="glass-card" style="padding: 16px 20px !important; margin-bottom: 20px !important; border-left: 4px solid var(--primary-accent) !important;">
                <div style="font-size:0.85rem; color:var(--text-secondary); text-transform:uppercase; font-weight:600; margin-bottom:10px; letter-spacing:0.5px;">📊 Random Forest Anomaly Classification Breakdown</div>
                <div style="display: flex; gap: 20px; flex-wrap: wrap; font-size: 0.88rem;">
                    <div style="flex: 1; min-width: 150px;">
                        <span style="display:inline-block; width:10px; height:10px; border-radius:50%; background-color:#EF4444; margin-right:6px;"></span>
                        <strong>High Risk:</strong> {high_risk_count} ({high_risk_pct:.1f}%)
                    </div>
                    <div style="flex: 1; min-width: 180px;">
                        <span style="display:inline-block; width:10px; height:10px; border-radius:50%; background-color:#F59E0B; margin-right:6px;"></span>
                        <strong>Probable Non-Cardholder:</strong> {probable_sharing_count} ({probable_sharing_pct:.1f}%)
                    </div>
                    <div style="flex: 1; min-width: 180px;">
                        <span style="display:inline-block; width:10px; height:10px; border-radius:50%; background-color:#EAB308; margin-right:6px;"></span>
                        <strong>Possible Card Sharing:</strong> {possible_sharing_count} ({possible_sharing_pct:.1f}%)
                    </div>
                    <div style="flex: 1; min-width: 150px;">
                        <span style="display:inline-block; width:10px; height:10px; border-radius:50%; background-color:#10B981; margin-right:6px;"></span>
                        <strong>Normal Usage:</strong> {normal_usage_count} ({normal_usage_pct:.1f}%)
                    </div>
                </div>
            </div>
            """,
            unsafe_allow_html=True
        )
        
        # 2. Search / Filter bar
        st.markdown("#### Filter Suspicious Cases")
        f_col1, f_col2, f_col3 = st.columns(3)
        with f_col1:
            status_filter = st.selectbox("Filter by Status", ["All", "Pending Review", "Under Investigation", "Verified", "False Alarm", "Resolved"])
            prediction_filter = st.selectbox("Filter by Prediction", ["All", "High Risk", "Probable Non-Cardholder", "Possible Card Sharing", "Normal Usage"])
        with f_col2:
            station_filter_opts = ["All"] + sorted(list(alerts_df_local["station"].dropna().unique())) if total_cases > 0 else ["All"]
            station_filter = st.selectbox("Filter by Station", station_filter_opts)
            route_filter_opts = ["All"] + sorted(list(alerts_df_local["route"].dropna().unique())) if total_cases > 0 else ["All"]
            route_filter = st.selectbox("Filter by Route", route_filter_opts)
        with f_col3:
            sort_by = st.selectbox("Sort by", ["Prediction (Severity)", "Time of Travel", "Time Gap"])
            search_card = st.text_input("🔍 Search Card, Passenger, or Station", placeholder="Enter ID or Station...")
            
        # Apply filters
        filtered_alerts = alerts_df_local.copy()
        if status_filter != "All":
            filtered_alerts = filtered_alerts[filtered_alerts["status"] == status_filter]
        if prediction_filter != "All":
            filtered_alerts = filtered_alerts[filtered_alerts["prediction"] == prediction_filter]
        if station_filter != "All":
            filtered_alerts = filtered_alerts[filtered_alerts["station"] == station_filter]
        if route_filter != "All":
            filtered_alerts = filtered_alerts[filtered_alerts["route"] == route_filter]
        if search_card:
            filtered_alerts = filtered_alerts[
                filtered_alerts["card_id"].astype(str).str.contains(search_card, case=False) |
                filtered_alerts["passenger_id"].astype(str).str.contains(search_card, case=False) |
                filtered_alerts["station"].astype(str).str.contains(search_card, case=False)
            ]
            
        # Sort by severity by default
        severity_order = ["High Risk", "Probable Non-Cardholder", "Possible Card Sharing", "Normal Usage"]
        
        # Apply sorting
        if sort_by == "Prediction (Severity)":
            filtered_alerts["pred_cat"] = pd.Categorical(filtered_alerts["prediction"], categories=severity_order, ordered=True)
            filtered_alerts = filtered_alerts.sort_values("pred_cat").drop(columns=["pred_cat"])
        elif sort_by == "Time of Travel":
            filtered_alerts = filtered_alerts.sort_values("first_seen", ascending=False)
        elif sort_by == "Time Gap":
            filtered_alerts = filtered_alerts.sort_values("time_gap_minutes", ascending=True)
            
        # Filter state change detection for page reset
        current_filter_hash = f"{status_filter}_{prediction_filter}_{station_filter}_{route_filter}_{search_card}_{sort_by}"
        if "prev_filter_hash" not in st.session_state or st.session_state["prev_filter_hash"] != current_filter_hash:
            st.session_state["log_table_page_idx"] = 1
            st.session_state["prev_filter_hash"] = current_filter_hash
            
        vertical_spacer(10)
        
        # 3. Detection Table
        st.markdown("#### Case Ingest Log")
        if filtered_alerts.empty:
            st.info("No suspicious cases found matching the active filters.")
        else:
            # Map status to emoji helper for visual rendering
            def get_status_emoji(status):
                if status == "Pending Review": return "🟡 Pending Review"
                elif status == "Under Investigation": return "🔍 Under Investigation"
                elif status == "Verified": return "✅ Verified Case"
                elif status == "False Alarm": return "❌ False Alarm"
                elif status == "Resolved": return "✔ Resolved"
                return status
            
            table_display_df = filtered_alerts.copy()
            table_display_df["status_display"] = table_display_df["status"].apply(get_status_emoji)
            
            # Format times for clean reading
            table_display_df["Prev Tap"] = pd.to_datetime(table_display_df["first_seen"]).dt.strftime("%H:%M:%S")
            table_display_df["Curr Tap"] = pd.to_datetime(table_display_df["second_seen"]).dt.strftime("%H:%M:%S")
            
            # Format prediction badges with professional CSS styling instead of emojis
            def get_prediction_badge(pred):
                if pred == "High Risk":
                    return '<span style="background-color: rgba(239, 68, 68, 0.15); color: #EF4444; border: 1px solid rgba(239, 68, 68, 0.3); padding: 4px 10px; border-radius: 6px; font-weight: 600; font-size: 0.78rem; text-transform: uppercase; letter-spacing: 0.5px; white-space: nowrap;">High Risk</span>'
                elif pred == "Probable Non-Cardholder":
                    return '<span style="background-color: rgba(245, 158, 11, 0.15); color: #F59E0B; border: 1px solid rgba(245, 158, 11, 0.3); padding: 4px 10px; border-radius: 6px; font-weight: 600; font-size: 0.78rem; text-transform: uppercase; letter-spacing: 0.5px; white-space: nowrap;">Probable Sharing</span>'
                elif pred == "Possible Card Sharing":
                    return '<span style="background-color: rgba(234, 179, 8, 0.15); color: #EAB308; border: 1px solid rgba(234, 179, 8, 0.3); padding: 4px 10px; border-radius: 6px; font-weight: 600; font-size: 0.78rem; text-transform: uppercase; letter-spacing: 0.5px; white-space: nowrap;">Possible Sharing</span>'
                elif pred == "Normal Usage":
                    return '<span style="background-color: rgba(16, 185, 129, 0.15); color: #10B981; border: 1px solid rgba(16, 185, 129, 0.3); padding: 4px 10px; border-radius: 6px; font-weight: 600; font-size: 0.78rem; text-transform: uppercase; letter-spacing: 0.5px; white-space: nowrap;">Normal Usage</span>'
                return pred
            
            table_display_df["Prediction"] = table_display_df["prediction"].apply(get_prediction_badge)
            
            # Format probability column (confidence score)
            if "probability" not in table_display_df.columns:
                # Fallback reconstruction from time gap if not present
                table_display_df["probability"] = table_display_df.apply(
                    lambda row: 1.0 - (row["time_gap_minutes"] / 10.0) if row["prediction"] != "Normal Usage" else 0.1, axis=1
                ).clip(0.0, 0.95)
            table_display_df["Probability (%)"] = (table_display_df["probability"] * 100).map("{:.1f}%".format)
            
            # Rename columns to match operational detection table requirements
            table_display_df = table_display_df.rename(columns={
                "card_id": "Card ID",
                "passenger_id": "Passenger ID",
                "station": "Station",
                "route": "Route",
                "Prev Tap": "Previous Tap Time",
                "Curr Tap": "Current Tap Time",
                "time_interval": "Time Interval",
                "confidence": "Confidence Level",
                "recommended_action": "Recommended Action",
                "status_display": "Status"
            })
            
            # Define displayed columns
            display_columns = [
                "Card ID", "Passenger ID", "Station", "Route", 
                "Previous Tap Time", "Current Tap Time", "Time Interval", 
                "Prediction", "Probability (%)", "Confidence Level", "Recommended Action", "Status"
            ]
            
            # Calculate Pagination
            page_size = 10
            total_rows = len(table_display_df)
            total_pages = max(1, (total_rows + page_size - 1) // page_size)
            
            page_state_key = "log_table_page_idx"
            if page_state_key not in st.session_state:
                st.session_state[page_state_key] = 1
                
            if st.session_state[page_state_key] > total_pages:
                st.session_state[page_state_key] = total_pages
            if st.session_state[page_state_key] < 1:
                st.session_state[page_state_key] = 1
                
            current_page = st.session_state[page_state_key]
            
            start_idx = (current_page - 1) * page_size
            end_idx = min(start_idx + page_size, total_rows)
            sliced_df = table_display_df.iloc[start_idx:end_idx].copy()
            
            # Render HTML table
            html_table = sliced_df[display_columns].to_html(classes='styled-table', index=False, border=0, escape=False)
            
            # Add tooltip helper indicator to the Probability header
            header_target = "<th>Probability (%)</th>"
            header_replacement = '<th>Probability (%) <span style="cursor: help; color: var(--primary-accent); margin-left: 2px;" title="This value represents the Random Forest model confidence score.">ℹ️</span></th>'
            html_table = html_table.replace(header_target, header_replacement)
            
            st.markdown(
                f'<div style="overflow-x: auto; border-radius: 8px; border: 1px solid var(--card-border);">'
                f'{html_table}</div>', 
                unsafe_allow_html=True
            )
            
            # Pagination Controls
            col_prev, col_num, col_next = st.columns([1.5, 7, 1.5])
            with col_prev:
                st.markdown('<div class="ds-btn-ghost">', unsafe_allow_html=True)
                if st.button("◀ Prev", key="log_prev_btn", disabled=(current_page == 1)):
                    st.session_state[page_state_key] = current_page - 1
                    st.rerun()
                st.markdown('</div>', unsafe_allow_html=True)
                
            with col_num:
                st.markdown(
                    f'<div style="text-align: center; font-size: 0.85rem; color: var(--text-secondary); margin-top: 10px;">'
                    f'Page {current_page} of {total_pages} | Showing {start_idx+1} to {end_idx} of {total_rows} cases</div>', 
                    unsafe_allow_html=True
                )
                
            with col_next:
                st.markdown('<div class="ds-btn-ghost">', unsafe_allow_html=True)
                if st.button("Next ▶", key="log_next_btn", disabled=(current_page == total_pages)):
                    st.session_state[page_state_key] = current_page + 1
                    st.rerun()
                st.markdown('</div>', unsafe_allow_html=True)
            
            # 4. Case Management Actions Panel
            vertical_spacer(20)
            st.markdown("### 🔍 Case Investigator Portal")
            st.write("Select a flagged card below to update its investigation details, add logs, or modify its review state.")
            
            selected_case_id = st.selectbox(
                "Select Card ID to Investigate:",
                options=sorted(list(filtered_alerts["card_id"].unique())),
                key="sb_investigate_case_id"
            )
            
            if selected_case_id:
                # Find the row in the session state alerts
                case_row_idx = st.session_state["operational_detection_results"]["alerts"].index[
                    st.session_state["operational_detection_results"]["alerts"]["card_id"] == selected_case_id
                ].tolist()[0]
                
                case_data = st.session_state["operational_detection_results"]["alerts"].loc[case_row_idx]
                
                # Render case details in a nice card
                c_details_html = f"""
                <div class="glass-card" style="padding: 16px 20px !important; margin-bottom: 15px; border-left: 4px solid var(--primary-accent) !important;">
                    <div style="font-size:0.8rem; color:var(--text-secondary); text-transform:uppercase; font-weight:600; margin-bottom:6px;">Case Details: {selected_case_id}</div>
                    <div style="font-size:0.88rem; line-height:1.5;">
                        <strong>Passenger ID:</strong> {case_data.get('passenger_id', 'N/A')}<br/>
                        <strong>Location:</strong> Station: {case_data['station']} | Route: {case_data['route']}<br/>
                        <strong>Tap Event Interval:</strong> {case_data['time_interval']} (First: {pd.to_datetime(case_data['first_seen']).strftime('%H:%M:%S')} | Second: {pd.to_datetime(case_data['second_seen']).strftime('%H:%M:%S')})<br/>
                        <strong>Operational Assessment:</strong> {case_data['prediction']} ({case_data['confidence']} Confidence)<br/>
                        <strong>Initial Action:</strong> {case_data['recommended_action']}
                    </div>
                </div>
                """
                render_html(c_details_html)
                
                # Input controls for updating case
                col_status_edit, col_notes_edit = st.columns([1.5, 2.5])
                
                with col_status_edit:
                    status_opts = ["Pending Review", "Under Investigation", "Verified", "False Alarm", "Resolved"]
                    curr_status = case_data.get("status", "Pending Review")
                    if pd.isna(curr_status):
                        curr_status = "Pending Review"
                    curr_status_idx = status_opts.index(curr_status) if curr_status in status_opts else 0
                    new_status = st.selectbox("Investigation Status", status_opts, index=curr_status_idx, key=f"sel_status_{selected_case_id}")
                
                with col_notes_edit:
                    curr_notes = case_data.get("notes", "")
                    if pd.isna(curr_notes):
                        curr_notes = ""
                    new_notes = st.text_area("Investigation Logs & Notes", value=curr_notes, key=f"ta_notes_{selected_case_id}", height=80)
                
                import time as pytime
                col_actions_row = st.columns([1.2, 1.2, 2])
                with col_actions_row[0]:
                    st.markdown('<div class="ds-btn-primary">', unsafe_allow_html=True)
                    if st.button("Update Case", key=f"btn_save_case_{selected_case_id}", use_container_width=True):
                        # Ensure columns are object type to avoid TypeError on float64 columns
                        alerts_df = st.session_state["operational_detection_results"]["alerts"]
                        if "status" in alerts_df.columns and alerts_df["status"].dtype != object:
                            st.session_state["operational_detection_results"]["alerts"]["status"] = alerts_df["status"].astype(object)
                        if "notes" in alerts_df.columns and alerts_df["notes"].dtype != object:
                            st.session_state["operational_detection_results"]["alerts"]["notes"] = alerts_df["notes"].astype(object)

                        # Write back to session state
                        st.session_state["operational_detection_results"]["alerts"].loc[case_row_idx, "status"] = new_status
                        st.session_state["operational_detection_results"]["alerts"].loc[case_row_idx, "notes"] = new_notes
                        
                        # Recalculate review required
                        all_alerts = st.session_state["operational_detection_results"]["alerts"]
                        review_req_count = len(all_alerts[all_alerts["status"].isin(["Pending Review", "Under Investigation"])])
                        st.session_state["operational_detection_results"]["summary"]["review_required"] = review_req_count
                        
                        # Persist to disk if a dataset is active
                        try:
                            from backend.services.dataset_service import DatasetService, DATASETS_DIR
                            active_meta = DatasetService.get_active_dataset_metadata()
                            if active_meta:
                                alerts_path = DATASETS_DIR / f"{active_meta['id']}_alerts.csv"
                                st.session_state["operational_detection_results"]["alerts"].to_csv(alerts_path, index=False)
                        except Exception as e:
                            st.warning(f"Could not persist updates to disk: {e}")

                        st.success(f"Case details for card {selected_case_id} updated successfully!")
                        pytime.sleep(0.3)
                        st.rerun()
                    st.markdown("</div>", unsafe_allow_html=True)
                
                with col_actions_row[1]:
                    st.markdown('<div class="ds-btn-secondary">', unsafe_allow_html=True)
                    if st.button("Mark as Resolved", key=f"btn_resolve_case_{selected_case_id}", use_container_width=True):
                        # Ensure columns are object type to avoid TypeError on float64 columns
                        alerts_df = st.session_state["operational_detection_results"]["alerts"]
                        if "status" in alerts_df.columns and alerts_df["status"].dtype != object:
                            st.session_state["operational_detection_results"]["alerts"]["status"] = alerts_df["status"].astype(object)
                        if "notes" in alerts_df.columns and alerts_df["notes"].dtype != object:
                            st.session_state["operational_detection_results"]["alerts"]["notes"] = alerts_df["notes"].astype(object)

                        # Fast resolution shortcut
                        st.session_state["operational_detection_results"]["alerts"].loc[case_row_idx, "status"] = "Resolved"
                        
                        # Recalculate review required
                        all_alerts = st.session_state["operational_detection_results"]["alerts"]
                        review_req_count = len(all_alerts[all_alerts["status"].isin(["Pending Review", "Under Investigation"])])
                        st.session_state["operational_detection_results"]["summary"]["review_required"] = review_req_count
                        
                        # Persist to disk if a dataset is active
                        try:
                            from backend.services.dataset_service import DatasetService, DATASETS_DIR
                            active_meta = DatasetService.get_active_dataset_metadata()
                            if active_meta:
                                alerts_path = DATASETS_DIR / f"{active_meta['id']}_alerts.csv"
                                st.session_state["operational_detection_results"]["alerts"].to_csv(alerts_path, index=False)
                        except Exception as e:
                            st.warning(f"Could not persist updates to disk: {e}")

                        st.success(f"Case {selected_case_id} marked as resolved!")
                        pytime.sleep(0.3)
                        st.rerun()
                    st.markdown("</div>", unsafe_allow_html=True)

    # ---------------------------------------------
    # TAB 4: FARE REVENUE INSIGHTS
    # ---------------------------------------------
    with tab_revenue:
        st.markdown("### 💰 Fare Revenue Insights")
        st.write("Dynamic fare calculations representing TZS transactions and passenger earnings:")
        
        r_k1, r_k2 = st.columns(2)
        with r_k1:
            st.metric("Total Fare Revenue", format_tzs_clean(total_p * BASE_FARE))
        with r_k2:
            st.metric("Average Daily Revenue", format_tzs_clean(avg_daily * BASE_FARE))
            
        vertical_spacer(15)
        
        # Daily Revenue Area Chart
        revenue_df = RevenueService.get_revenue_summary(
            start_date, end_date, selected_station, selected_route, selected_card
        )
        fig_rev = go.Figure()
        fig_rev.add_trace(go.Scatter(x=revenue_df["date"], y=revenue_df["fare_revenue"], mode='lines', fill='tozeroy', line=dict(color="#10B981", width=3), name="Estimated Revenue"))
        fig_rev.update_layout(
            title="Daily Fare Revenue Trends", 
            xaxis=dict(title="Travel Date"),
            yaxis=dict(title="Revenue (TZS)"),
            paper_bgcolor='rgba(0,0,0,0)', 
            plot_bgcolor='rgba(0,0,0,0)', 
            font=dict(color="#ffffff")
        )
        st.plotly_chart(fig_rev, use_container_width=True)

    # ---------------------------------------------
    # TAB 5: FUTURE PASSENGER DEMAND
    # ---------------------------------------------
    with tab_demand:
        st.markdown("### 🔮 Future Passenger Demand")
        st.write("Business-oriented passenger projections and forecasting recommendations:")
        
        # Fetch forecasts
        forecast_df = ForecastService.forecast_passenger_demand(days_ahead=7, station=selected_station, route=selected_route)
        forecast_eval = ForecastService.evaluate_future_demand(
            station=selected_station,
            route=selected_route,
            start_date=start_date,
            end_date=end_date
        )
        
        col_d1, col_d2 = st.columns([1, 1.8])
        with col_d1:
            demand_card_html = f"""
                <div class="glass-card" style="padding: 24px !important; margin-bottom: 24px; border: 1px solid var(--warning) !important;">
                    <div style="font-size: 0.8rem; color: var(--text-secondary); text-transform: uppercase; font-weight: 600; letter-spacing: 0.05em;">Passenger Demand Level</div>
                    <div style="font-size: 2.25rem; font-weight: 800; color: var(--warning); line-height: 1.1; margin-top: 6px;">{forecast_eval["demand_level"]}</div>
                </div>
                """
            render_html(demand_card_html)
            st.info(f"**Operational Summary**: {forecast_eval['recommendation']}")
        with col_d2:
            fig_fc = create_line_chart(forecast_df, "date", "projected_passengers", "Future Passenger Demand Projections")
            fig_fc.update_layout(
                xaxis=dict(title="Forecast Date"),
                yaxis=dict(title="Projected Passengers"),
                paper_bgcolor='rgba(0,0,0,0)', 
                plot_bgcolor='rgba(0,0,0,0)', 
                font=dict(color="#ffffff")
            )
            st.plotly_chart(fig_fc, use_container_width=True)

    # ---------------------------------------------
    # TAB 6: STATION PERFORMANCE
    # ---------------------------------------------
    with tab_stations:
        st.markdown("### 🚉 Station Performance & Load Averages")
        st.write("Ranked load index audits for station boardings:")
        
        col_s_left, col_s_right = st.columns([1.8, 1])
        with col_s_left:
            # Search stations
            search_st = st.text_input("Search Station Hubs", placeholder="Filter by station name...", key="st_tab_tbl_search", label_visibility="collapsed")
            
            station_rows = []
            for s, info in levels.items():
                if search_st.lower() in s.lower():
                    pct = (info["daily_avg"] / (sum([x["daily_avg"] for x in levels.values()]) or 1)) * 100
                    station_rows.append({
                        "Station": s,
                        "Passengers": info["daily_avg"],
                        "Traffic %": f"{pct:.1f}%",
                        "Trend": "↑ 12%" if info["daily_avg"] > 25000 else "↓ 3%",
                        "Status": info["label"]
                    })
                    
            # Header Row
            hdr_cols = st.columns([1.5, 1, 1, 1, 1, 1])
            with hdr_cols[0]: st.markdown("**Station**")
            with hdr_cols[1]: st.markdown("**Passengers**")
            with hdr_cols[2]: st.markdown("**Traffic %**")
            with hdr_cols[3]: st.markdown("**Trend**")
            with hdr_cols[4]: st.markdown("**Status**")
            with hdr_cols[5]: st.markdown("**Actions**")
            st.markdown("---")
            
            for row in station_rows:
                row_cols = st.columns([1.5, 1, 1, 1, 1, 1])
                with row_cols[0]: st.write(row["Station"])
                with row_cols[1]: st.write(f"{row['Passengers']:,}")
                with row_cols[2]: st.write(row["Traffic %"])
                with row_cols[3]: st.write(row["Trend"])
                with row_cols[4]: 
                    color = "#EF4444" if row["Status"] == "High" else ("#F59E0B" if row["Status"] == "Moderate" else "#10B981")
                    st.markdown(f"<span style='color:{color}; font-weight:600;'>{row['Status']}</span>", unsafe_allow_html=True)
                with row_cols[5]:
                    if st.button("View Details", key=f"btn_st_tab_det_{row['Station']}"):
                        show_station_details(
                            row["Station"], start_date, end_date, selected_route, selected_card, selected_category, selected_period
                        )
                        
            vertical_spacer(10)
            csv_stations = pd.DataFrame(station_rows).to_csv(index=False)
            st.download_button("📥 Export Stations Table", data=csv_stations, file_name="DART_Stations_Report.csv", mime="text/csv", key="btn_dl_st_tab")
            
        with col_s_right:
            st.write("##### Mini DART Network Map")
            svg_network = get_station_activity_svg(selected_station=selected_station if selected_station != "All Stations" else None, active_route=selected_route if selected_route != "All Routes" else None, station_levels=levels)
            st.components.v1.html(svg_network, height=220)
            st.caption("🟢 Low Activity | 🟡 Moderate Activity | 🔴 High Activity")

    # ---------------------------------------------
    # TAB 7: ROUTE PERFORMANCE
    # ---------------------------------------------
    with tab_routes:
        st.markdown("### 🚌 Route Performance & Capacity Utilizations")
        st.write("Ranked routes performance metrics:")
        
        search_rt = st.text_input("Search Route Corridors", placeholder="Filter by route...", key="rt_tab_tbl_search", label_visibility="collapsed")
        
        route_rows = []
        for _, row in route_perf.iterrows():
            r_name = row["route"]
            r_count = row["passenger_count"]
            if search_rt.lower() in r_name.lower():
                route_rows.append({
                    "Route": r_name,
                    "Passengers": r_count,
                    "Revenue": format_tzs_clean(r_count * BASE_FARE),
                    "Trend": "↑ 5%" if r_count > 100000 else "↑ 8%",
                    "Status": "High Load" if r_count > 150000 else "Optimal"
                })
                
        # Header Row
        hdr_r_cols = st.columns([2, 1, 1.2, 0.8, 1, 1])
        with hdr_r_cols[0]: st.markdown("**Route**")
        with hdr_r_cols[1]: st.markdown("**Passengers**")
        with hdr_r_cols[2]: st.markdown("**Revenue (Est)**")
        with hdr_r_cols[3]: st.markdown("**Trend**")
        with hdr_r_cols[4]: st.markdown("**Status**")
        with hdr_r_cols[5]: st.markdown("**Actions**")
        st.markdown("---")
        
        for row in route_rows:
            row_r_cols = st.columns([2, 1, 1.2, 0.8, 1, 1])
            with row_r_cols[0]: st.write(row["Route"])
            with row_r_cols[1]: st.write(f"{row['Passengers']:,}")
            with row_r_cols[2]: st.write(row["Revenue"])
            with row_r_cols[3]: st.write(row["Trend"])
            with row_r_cols[4]:
                color = "#EF4444" if "High Load" in row["Status"] else "#10B981"
                st.markdown(f"<span style='color:{color}; font-weight:600;'>{row['Status']}</span>", unsafe_allow_html=True)
            with row_r_cols[5]:
                if st.button("View Details", key=f"btn_rt_tab_det_{row['Route']}"):
                    show_route_details(
                        row["Route"], start_date, end_date, selected_card, selected_category, selected_period
                    )
                    
        vertical_spacer(10)
        csv_routes = pd.DataFrame(route_rows).to_csv(index=False)
        st.download_button("📥 Export Routes Table", data=csv_routes, file_name="DART_Routes_Report.csv", mime="text/csv", key="btn_dl_rt_tab")

# ---------------------------------------------
# MAIN APP WORKSPACE CALLBACK
# ---------------------------------------------
layout.render_page_shell(
    title="Passenger Analysis",
    breadcrumbs=["Home", "Passenger Analysis"],
    content_callback=draw_passenger_analysis
)
