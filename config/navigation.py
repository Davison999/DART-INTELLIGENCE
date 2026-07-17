import streamlit as st
import os

def get_navigation_pages(is_authenticated: bool):
    """
    Defines the navigation hierarchy.
    Maps business-friendly pages with icons to the DART application shell.
    """
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    
    def resolve_path(rel_path: str) -> str:
        return os.path.join(base_dir, rel_path.replace("/", os.sep))

    if not is_authenticated:
        return [
            st.Page(resolve_path("frontend/pages/login.py"), title="DART Sign-In", icon="🔒", default=True)
        ]
    
    # Authenticated user navigation maps all requested pages modularly
    return {
        "DART Workspace": [
            st.Page(resolve_path("frontend/pages/overview.py"), title="Executive Dashboard", icon="🏠", default=True),
            st.Page(resolve_path("frontend/pages/passenger_analysis.py"), title="Passenger Analysis", icon="👥"),
            st.Page(resolve_path("frontend/pages/reports.py"), title="Executive Reporting Center", icon="📄"),
            st.Page(resolve_path("frontend/pages/data_import.py"), title="Data Import & Validation", icon="📥"),
        ],
        "Administration": [
            st.Page(resolve_path("frontend/pages/user_management.py"), title="User Management", icon="👤"),
            st.Page(resolve_path("frontend/pages/settings.py"), title="Settings", icon="⚙"),
        ],
        "Account": [
            st.Page(resolve_path("frontend/pages/logout.py"), title="Logout", icon="🚪")
        ]
    }
