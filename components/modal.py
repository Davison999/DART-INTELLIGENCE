import streamlit as st

def modal_dialog(title: str):
    """
    Decorator that creates a centered Streamlit dialog modal.
    """
    return st.dialog(title)

def drawer_dialog(title: str):
    """
    Decorator that creates a Streamlit dialog modal and styles it
    as a right-side slide-over drawer.
    """
    def decorator(func):
        @st.dialog(title)
        def wrapper(*args, **kwargs):
            # Inject a marker element and CSS to transform this dialog into a right-aligned drawer
            st.markdown('<div class="st-drawer-marker" style="display:none;"></div>', unsafe_allow_html=True)
            st.markdown(
                """
                <style>
                div[data-testid="stDialog"]:has(.st-drawer-marker) {
                    position: fixed !important;
                    top: 0 !important;
                    right: 0 !important;
                    left: auto !important;
                    transform: none !important;
                    width: 480px !important;
                    max-width: 100vw !important;
                    height: 100vh !important;
                    border-radius: 0 !important;
                    border-left: 1px solid rgba(255, 255, 255, 0.1) !important;
                    box-shadow: -10px 0 35px rgba(0,0,0,0.6) !important;
                    background-color: #0B1329 !important;
                    animation: slideInRight 0.25s ease-out !important;
                    margin: 0 !important;
                }
                </style>
                """,
                unsafe_allow_html=True
            )
            return func(*args, **kwargs)
        return wrapper
    return decorator

