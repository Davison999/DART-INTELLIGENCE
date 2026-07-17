import streamlit as st
from backend.authentication.auth import AuthenticationManager
from config.navigation import get_navigation_pages
from frontend.design_system.theme import apply_theme
from frontend.components.sidebar import render_sidebar

# 1. Page Configuration MUST be the first Streamlit command
st.set_page_config(
    page_title="DART Intelligence",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# 2. Initialize authentication and session state keys
AuthenticationManager.initialize_session()

# 3. Compile and inject the Design System CSS styles (Dark + Glassmorphism)
apply_theme()

# 4. Fetch the dynamic navigation map based on auth state
is_auth = AuthenticationManager.is_authenticated()
pages = get_navigation_pages(is_auth)

# 5. Initialize the dynamic navigation routing
nav = st.navigation(pages, position="sidebar")

# 6. Render DART custom branding and user profile cards in the sidebar
render_sidebar()

# 7. Execute the selected routed page script
nav.run()
