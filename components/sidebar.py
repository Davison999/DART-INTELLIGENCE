"""
Enterprise Design System: Sidebar Header

Usage Example:
--------------
from frontend.components.sidebar import render_sidebar
# sidebar is executed in app.py to configure global navigation menus
render_sidebar()
"""

import streamlit as st
import textwrap
from config.constants import APP_NAME
from frontend.design_system.icons import get_icon

def render_sidebar():
    """
    Renders the custom sidebar header.
    Page links are handled dynamically by st.navigation.
    """
    with st.sidebar:
        # Branded Sidebar Header (DART Logo + App Name + Subtitle)
        html_content = f"""
        <div style="display: flex; align-items: flex-start; gap: 12px; margin-top: 10px; margin-bottom: 20px; padding: 0 4px;">
            <div style="margin-top: 2px;">
                {get_icon("logo")}
            </div>
            <div>
                <h2 style="margin: 0; font-size: 1.15rem; font-weight: 700; color: #FFFFFF; line-height: 1.2;">
                    {APP_NAME}
                </h2>
                <p style="margin: 4px 0 0 0; font-size: 0.65rem; color: var(--text-muted); line-height: 1.3; font-weight: 500;">
                    Passenger Analysis and Operational Insights
                </p>
            </div>
        </div>
        <hr style="border-color: var(--card-border); margin: 0 0 16px 0;" />
        """
        cleaned_html = " ".join([line.strip() for line in html_content.split("\n") if line.strip()])
        st.markdown(cleaned_html, unsafe_allow_html=True)
        
        # Spacer before navigation link list
        st.markdown("<div style='height: 4px;'></div>", unsafe_allow_html=True)
