"""
Enterprise Design System: Reusable Cards

Usage Example:
--------------
from frontend.components import cards

cards.kpi_card("Total Boardings", "42,150", "+12.4%", "up", icon_name="passengers")

cards.success_card("System Status", "All lines are currently operating at optimal capacity.")

with st.container():
    cards.render_glass_card("Interactive Card Header", "<p>Standard card body HTML goes here.</p>")
"""

import streamlit as st
from frontend.design_system.colors import SUCCESS, WARNING, DANGER, INFO
from frontend.design_system.icons import get_icon

def _render_html(html_str: str):
    cleaned = " ".join([line.strip() for line in html_str.split("\n") if line.strip()])
    st.markdown(cleaned, unsafe_allow_html=True)

def render_glass_card(title: str, content_html: str):
    """
    Renders a standard glassmorphic container card.
    """
    _render_html(
        f"""
        <div class="glass-card">
            <div class="glass-card-title">{title}</div>
            <div style="font-size: 0.95rem; line-height: 1.6; color: var(--text-secondary);">
                {content_html}
            </div>
        </div>
        """
    )

def kpi_card(label: str, value: str, delta: str = None, delta_type: str = None, icon_name: str = None):
    """
    Renders an analytical KPI card with an icon and comparative trend offsets.
    delta_type: 'up' (green), 'down' (red), or None.
    """
    icon_html = f'<div style="opacity: 0.85;">{get_icon(icon_name)}</div>' if icon_name else ''
    
    delta_html = ""
    if delta and delta_type:
        color = SUCCESS if delta_type == "up" else DANGER
        arrow = "↗" if delta_type == "up" else "↘"
        delta_html = f"""
        <div style="display: flex; align-items: center; gap: 4px; font-size: 0.8rem; font-weight: 600; color: {color}; margin-top: 8px;">
            <span>{arrow} {delta}</span>
            <span style="color: var(--text-muted); font-weight: 400;">vs last period</span>
        </div>
        """

    _render_html(
        f"""
        <div class="glass-card" style="padding: 20px !important;">
            <div style="display: flex; justify-content: space-between; align-items: flex-start; margin-bottom: 8px;">
                <div style="font-size: 0.8rem; text-transform: uppercase; letter-spacing: 0.05em; color: var(--text-secondary); font-weight: 500;">
                    {label}
                </div>
                {icon_html}
            </div>
            <div style="font-size: 1.85rem; font-weight: 700; color: #FFFFFF; line-height: 1.1;">
                {value}
            </div>
            {delta_html}
        </div>
        """
    )

def info_card(title: str, message: str):
    """
    Renders an inline informational card with blue highlight border.
    """
    _render_html(
        f"""
        <div class="glass-card" style="border-left: 4px solid {INFO} !important; padding: 20px !important;">
            <h4 style="margin: 0 0 8px 0; color: #FFFFFF; font-size: 1.05rem; font-weight: 600;">{title}</h4>
            <p style="margin: 0; color: var(--text-secondary); font-size: 0.9rem; line-height: 1.5;">{message}</p>
        </div>
        """
    )

def warning_card(title: str, message: str):
    """
    Renders an inline warning card with amber highlight border.
    """
    _render_html(
        f"""
        <div class="glass-card" style="border-left: 4px solid {WARNING} !important; padding: 20px !important;">
            <h4 style="margin: 0 0 8px 0; color: #FFFFFF; font-size: 1.05rem; font-weight: 600;">{title}</h4>
            <p style="margin: 0; color: var(--text-secondary); font-size: 0.9rem; line-height: 1.5;">{message}</p>
        </div>
        """
    )

def success_card(title: str, message: str):
    """
    Renders an inline success card with green highlight border.
    """
    _render_html(
        f"""
        <div class="glass-card" style="border-left: 4px solid {SUCCESS} !important; padding: 20px !important;">
            <h4 style="margin: 0 0 8px 0; color: #FFFFFF; font-size: 1.05rem; font-weight: 600;">{title}</h4>
            <p style="margin: 0; color: var(--text-secondary); font-size: 0.9rem; line-height: 1.5;">{message}</p>
        </div>
        """
    )
