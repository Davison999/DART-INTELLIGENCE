"""
Enterprise Design System: Notifications Component

Usage Example:
--------------
from frontend.components.notifications import render_notification

# Render inline notifications:
render_notification("Passenger data imported successfully.", type="success")
render_notification("Unable to connect to the database.", type="error")
"""

import streamlit as st
from frontend.design_system.colors import SUCCESS, WARNING, DANGER, INFO
from frontend.design_system.icons import get_icon

def render_notification(message: str, type: str = "info"):
    """
    Renders an animated, styled toast-like notification card.
    Types: 'success', 'info', 'warning', 'error'
    """
    configs = {
        "success": {
            "border_color": SUCCESS,
            "bg_color": "rgba(16, 185, 129, 0.08)",
            "icon": get_icon("success_check")
        },
        "info": {
            "border_color": INFO,
            "bg_color": "rgba(59, 130, 246, 0.08)",
            "icon": get_icon("info_alert")
        },
        "warning": {
            "border_color": WARNING,
            "bg_color": "rgba(245, 158, 11, 0.08)",
            "icon": get_icon("warning_alert")
        },
        "error": {
            "border_color": DANGER,
            "bg_color": "rgba(239, 68, 68, 0.08)",
            "icon": get_icon("error_cross")
        }
    }
    
    selected = configs.get(type.lower(), configs["info"])
    
    import re
    if message.startswith("File loaded successfully:"):
        match = re.search(r"File loaded successfully:\s*(.*?)\s*\((.*?)\)", message)
        if match:
            filename = match.group(1).strip()
            records = match.group(2).strip()
            message_html = f"""
            <div style="font-weight: 700; color: #10B981; margin-bottom: 4px; font-size: 0.95rem;">✅ File loaded successfully</div>
            <div style="font-size: 0.85rem; color: #FFFFFF; font-weight: 600; margin-bottom: 2px;">{filename}</div>
            <div style="font-size: 0.8rem; color: var(--text-secondary);">{records}</div>
            """
        else:
            message_html = message
    else:
        message_html = message

    html_raw = f"""
    <div class="ds-notification-container" style="border-left: 4px solid {selected["border_color"]}; background-color: {selected["bg_color"]}; padding: 16px !important; border-radius: 8px; margin-bottom: 16px; display: flex; align-items: flex-start; gap: 12px;">
        <div style="display: flex; align-items: center; justify-content: center; min-width: 24px; margin-top: 2px;">
            {selected["icon"]}
        </div>
        <div style="flex-grow: 1; font-size: 0.9rem; font-weight: 500; color: var(--text-primary); line-height: 1.4;">
            {message_html}
        </div>
    </div>
    """
    
    cleaned = " ".join([line.strip() for line in html_raw.split("\n") if line.strip()])
    st.markdown(cleaned, unsafe_allow_html=True)
