import streamlit as st
from config.settings import APP_VERSION, RELEASE_STAGE
from config.constants import COMPANY_NAME

def render_footer():
    """
    Renders the unified application footer.
    """
    st.markdown(
        f"""
        <div style="margin-top: 60px;">
            <hr style="border-color: var(--card-border); margin: 0 0 16px 0;" />
            <div style="display: flex; justify-content: space-between; align-items: center; font-size: 0.75rem; color: var(--text-muted); padding-bottom: 20px;">
                <div>
                    &copy; {COMPANY_NAME}. All rights reserved.
                </div>
                <div style="display: flex; gap: 16px;">
                    <span>Version: {APP_VERSION}</span>
                    <span>•</span>
                    <span>Stage: {RELEASE_STAGE}</span>
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )
