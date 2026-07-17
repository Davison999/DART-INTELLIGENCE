import streamlit as st
from config.constants import APP_NAME
from datetime import datetime

def render_header(title: str, subtitle: str = None):
    """
    Renders the unified application header at the top of a page.
    """
    current_time = datetime.now().strftime("%H:%M")
    
    subtitle_html = f'<p style="margin: 4px 0 0 0; font-size: 1rem; color: var(--text-secondary);">{subtitle}</p>' if subtitle else ''
    
    st.markdown(
        f"""
        <div style="display: flex; justify-content: space-between; align-items: flex-start; padding: 10px 0 20px 0;">
            <div>
                <h1 style="margin: 0; font-size: 2rem; font-weight: 700; background: linear-gradient(135deg, #FFFFFF 0%, var(--secondary-accent) 100%); -webkit-background-clip: text; -webkit-text-fill-color: transparent;">{title}</h1>
                {subtitle_html}
            </div>
            <div style="text-align: right; font-size: 0.75rem; color: var(--text-muted);">
                <div style="font-weight: 600; color: var(--text-secondary);">{APP_NAME} Platform</div>
                <div>System Time: {current_time}</div>
            </div>
        </div>
        <hr style="border-color: var(--card-border); margin: 0 0 24px 0;" />
        """,
        unsafe_allow_html=True
    )
