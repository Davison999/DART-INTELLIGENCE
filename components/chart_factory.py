"""
Enterprise Design System: Unified Plotly Charts Theme

Usage Example:
--------------
from frontend.components import chart_factory
import plotly.graph_objects as go
import streamlit as st

# Setup the theme globally
chart_factory.initialize_plotly_theme()

# Creating a chart - it automatically inherits the registered theme layout
fig = go.Figure()
fig.add_trace(go.Scatter(x=[1, 2, 3], y=[10, 15, 12], name="Passengers"))
st.plotly_chart(fig, use_container_width=True)
"""

import plotly.io as pio
import plotly.graph_objects as go
import pandas as pd
from frontend.design_system.colors import CHART_COLORS, CARD_BORDER, TEXT_PRIMARY, TEXT_MUTED
from frontend.design_system.typography import FONT_FAMILY

def initialize_plotly_theme():
    """
    Registers 'dart_theme' in plotly and sets it as the application default.
    This guarantees that every plotly figure inherits the colors and typography.
    """
    # Create the template object
    theme = go.layout.Template()
    
    # Configure default layouts
    theme.layout = go.Layout(
        paper_bgcolor="rgba(0,0,0,0)", # Transparent background for glassmorphic containers
        plot_bgcolor="rgba(0,0,0,0)",  # Transparent grid plot background
        font=dict(
            family=FONT_FAMILY,
            color=TEXT_PRIMARY,
            size=13
        ),
        # Color sequence matching Corporate Blue, Green, Orange, and Muted Gray
        colorway=CHART_COLORS,
        margin=dict(l=40, r=20, t=50, b=40),
        legend=dict(
            font=dict(size=11, color=TEXT_PRIMARY),
            bgcolor="rgba(17, 25, 40, 0.7)",
            bordercolor=CARD_BORDER,
            borderwidth=1
        ),
        xaxis=dict(
            gridcolor=CARD_BORDER,
            linecolor=CARD_BORDER,
            tickfont=dict(color=TEXT_MUTED, size=11),
            title=dict(font=dict(color=TEXT_PRIMARY, size=12)),
            zerolinecolor=CARD_BORDER
        ),
        yaxis=dict(
            gridcolor=CARD_BORDER,
            linecolor=CARD_BORDER,
            tickfont=dict(color=TEXT_MUTED, size=11),
            title=dict(font=dict(color=TEXT_PRIMARY, size=12)),
            zerolinecolor=CARD_BORDER
        )
    )
    
    # Register and make default
    pio.templates["dart_theme"] = theme
    pio.templates.default = "dart_theme"

# Initialize theme immediately upon module import
initialize_plotly_theme()

def get_clean_axis_label(col: str) -> str:
    mapping = {
        "date": "Travel Date",
        "passenger_count": "Number of Passengers",
        "fare_revenue": "Revenue (TZS)",
        "station": "Station",
        "route": "Route",
        "period": "Travel Period",
        "capacity_utilization": "Capacity Utilization (%)",
        "card_share": "Percentage (%)",
        "hour": "Hour of Day",
        "average_passengers": "Average Passengers",
        "day": "Day of Week",
        "day_of_week": "Day of Week",
    }
    return mapping.get(col, col.replace("_", " ").title())

def create_line_chart(df: pd.DataFrame, x_col: str, y_col: str, title: str) -> go.Figure:
    """
    Constructs a line chart using the default corporate Plotly theme.
    """
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=df[x_col] if df is not None else [],
        y=df[y_col] if df is not None else [],
        mode='lines+markers',
        line=dict(width=3),
        marker=dict(size=6),
        name=get_clean_axis_label(y_col)
    ))
    fig.update_layout(
        title=dict(text=title, x=0.01),
        xaxis=dict(title=get_clean_axis_label(x_col)),
        yaxis=dict(title=get_clean_axis_label(y_col))
    )
    return fig

def create_bar_chart(df: pd.DataFrame, x_col: str, y_col: str, title: str) -> go.Figure:
    """
    Constructs a bar chart using the default corporate Plotly theme.
    """
    fig = go.Figure()
    fig.add_trace(go.Bar(
        x=df[x_col] if df is not None else [],
        y=df[y_col] if df is not None else [],
        name=get_clean_axis_label(y_col)
    ))
    fig.update_layout(
        title=dict(text=title, x=0.01),
        xaxis=dict(title=get_clean_axis_label(x_col)),
        yaxis=dict(title=get_clean_axis_label(y_col))
    )
    return fig
