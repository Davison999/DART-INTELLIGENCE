"""
Enterprise Design System: Empty State Component

Usage Example:
--------------
from frontend.components.empty_state import render_empty_state

def handle_data_import():
    st.session_state["data_loaded"] = True

render_empty_state(
    title="No Passenger Data Available",
    description="Import passenger data to begin analysis and generate operational insights.",
    action_label="Import Passenger Data",
    action_callback=handle_data_import,
    key_suffix="passenger_import"
)
"""

import streamlit as st
from frontend.design_system.icons import get_icon

def render_empty_state(title: str, description: str, action_label: str = None, action_callback = None, key_suffix: str = "") -> bool:
    """
    Renders a unified, professional data-absent layout block.
    Returns True if the action button was clicked.
    """
    st.markdown(
        f"""
        <div class="glass-card" style="text-align: center; padding: 48px 24px !important;">
            <div style="margin-bottom: 20px; display: inline-block;">
                {get_icon("empty_folder")}
            </div>
            <h3 style="margin: 0 0 10px 0; color: #FFFFFF; font-size: 1.35rem; font-weight: 700;">{title}</h3>
            <p style="margin: 0 auto 24px auto; color: var(--text-secondary); max-width: 480px; font-size: 0.95rem; line-height: 1.5;">
                {description}
            </p>
        </div>
        """,
        unsafe_allow_html=True
    )
    
    if action_label and action_callback:
        # We need to overlay a Streamlit button. We use custom CSS to center the button row.
        st.markdown(
            f'<div class="ds-btn-primary" style="display: flex; justify-content: center; margin-top: -30px; margin-bottom: 20px;">', 
            unsafe_allow_html=True
        )
        clicked = st.button(action_label, key=f"empty_btn_{key_suffix}")
        st.markdown('</div>', unsafe_allow_html=True)
        
        if clicked:
            action_callback()
            return True
            
    return False
