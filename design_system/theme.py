import streamlit as st
from frontend.design_system.colors import GLOBAL_CSS_VARS
from frontend.design_system.typography import TYPOGRAPHY_CSS_VARS
from frontend.design_system.spacing import SPACING_CSS_VARS

# Aggregated Theme Style Sheets
THEME_CSS = f"""
{GLOBAL_CSS_VARS}
{TYPOGRAPHY_CSS_VARS}
{SPACING_CSS_VARS}

/* Global Animations */
@keyframes fadeIn {{
    from {{ opacity: 0; transform: translateY(6px); }}
    to {{ opacity: 1; transform: translateY(0); }}
}}

@keyframes slideInRight {{
    from {{ transform: translateX(100%); opacity: 0; }}
    to {{ transform: translateX(0); opacity: 1; }}
}}

@keyframes spin {{
    0% {{ transform: rotate(0deg); }}
    100% {{ transform: rotate(360deg); }}
}}

.ds-fade-in {{
    animation: fadeIn 0.4s ease-out forwards;
}}

/* Global Container Styles */
.stApp, [data-testid="stAppViewContainer"] {{
    background-color: var(--bg-primary) !important;
}}

/* Top Streamlit Header */
[data-testid="stHeader"] {{
    background-color: rgba(11, 15, 25, 0.8) !important;
    backdrop-filter: blur(8px);
    border-bottom: 1px solid var(--card-border);
    height: 3.5rem;
}}

/* Sidebar Container Styles */
[data-testid="stSidebar"] {{
    background-color: var(--bg-sidebar) !important;
    border-right: 1px solid var(--card-border) !important;
}}

/* Sidebar navigation links styling overrides */
[data-testid="stSidebarNav"] li a {{
    border-radius: 8px !important;
    padding: 8px 12px !important;
    margin: 2px 0 !important;
    transition: all 0.2s ease-in-out !important;
    color: var(--text-secondary) !important;
    text-decoration: none !important;
}}

[data-testid="stSidebarNav"] li a:hover {{
    background-color: rgba(59, 130, 246, 0.1) !important;
    color: #FFFFFF !important;
}}

[data-testid="stSidebarNav"] li a[aria-current="page"] {{
    background: linear-gradient(135deg, var(--gradient-start) 0%, var(--gradient-end) 100%) !important;
    color: #FFFFFF !important;
    font-weight: 600 !important;
    box-shadow: 0 4px 12px rgba(0, 114, 255, 0.25) !important;
}}

[data-testid="stSidebarNav"] li a[aria-current="page"] svg {{
    color: #FFFFFF !important;
}}

/* Standardized Glassmorphic Cards */
.glass-card {{
    background: var(--card-bg) !important;
    backdrop-filter: blur(var(--card-blur));
    -webkit-backdrop-filter: blur(var(--card-blur));
    border: 1px solid var(--card-border) !important;
    border-radius: 12px !important;
    padding: 24px !important;
    box-shadow: 0 8px 32px 0 rgba(0, 0, 0, 0.3) !important;
    margin-bottom: var(--space-md) !important;
    color: var(--text-primary);
    animation: fadeIn 0.4s ease-out;
}}

.glass-card-title {{
    font-size: 1.125rem !important;
    font-weight: 600 !important;
    color: #FFFFFF !important;
    margin-bottom: 12px !important;
    border-bottom: 1px solid rgba(255, 255, 255, 0.05);
    padding-bottom: 8px;
}}

/* Reusable Nested Button Styling Wrapper overrides */
/* Primary Button */
.ds-btn-primary div.stButton > button {{
    background: linear-gradient(135deg, var(--gradient-start) 0%, var(--gradient-end) 100%) !important;
    color: white !important;
    border: none !important;
    border-radius: 8px !important;
    padding: 10px 24px !important;
    font-weight: 600 !important;
    box-shadow: 0 4px 15px rgba(0, 114, 255, 0.3) !important;
    transition: all 0.2s cubic-bezier(0.4, 0, 0.2, 1) !important;
}}
.ds-btn-primary div.stButton > button:hover {{
    transform: translateY(-2px) !important;
    box-shadow: 0 6px 20px rgba(0, 114, 255, 0.5) !important;
    opacity: 0.95;
}}
.ds-btn-primary div.stButton > button:active {{
    transform: translateY(1px) !important;
}}

/* Secondary Button */
.ds-btn-secondary div.stButton > button {{
    background: rgba(255, 255, 255, 0.05) !important;
    color: var(--text-primary) !important;
    border: 1px solid var(--card-border) !important;
    border-radius: 8px !important;
    padding: 10px 24px !important;
    font-weight: 500 !important;
    transition: all 0.2s ease !important;
}}
.ds-btn-secondary div.stButton > button:hover {{
    background: rgba(255, 255, 255, 0.1) !important;
    transform: translateY(-1px) !important;
}}
.ds-btn-secondary div.stButton > button:active {{
    transform: translateY(1px) !important;
}}

/* Outline Button */
.ds-btn-outline div.stButton > button {{
    background: transparent !important;
    color: var(--primary-accent) !important;
    border: 2px solid var(--primary-accent) !important;
    border-radius: 8px !important;
    padding: 8px 24px !important;
    font-weight: 600 !important;
    transition: all 0.2s ease !important;
}}
.ds-btn-outline div.stButton > button:hover {{
    background: rgba(59, 130, 246, 0.1) !important;
    transform: translateY(-1px) !important;
}}
.ds-btn-outline div.stButton > button:active {{
    transform: translateY(1px) !important;
}}

/* Danger Button */
.ds-btn-danger div.stButton > button {{
    background: linear-gradient(135deg, #EF4444 0%, #B91C1C 100%) !important;
    color: white !important;
    border: none !important;
    border-radius: 8px !important;
    padding: 10px 24px !important;
    font-weight: 600 !important;
    box-shadow: 0 4px 15px rgba(239, 68, 68, 0.3) !important;
    transition: all 0.2s ease !important;
}}
.ds-btn-danger div.stButton > button:hover {{
    transform: translateY(-2px) !important;
    box-shadow: 0 6px 20px rgba(239, 68, 68, 0.5) !important;
}}
.ds-btn-danger div.stButton > button:active {{
    transform: translateY(1px) !important;
}}

/* Ghost Button */
.ds-btn-ghost div.stButton > button {{
    background: transparent !important;
    color: var(--text-secondary) !important;
    border: none !important;
    border-radius: 8px !important;
    padding: 10px 24px !important;
    font-weight: 500 !important;
    transition: all 0.2s ease !important;
}}
.ds-btn-ghost div.stButton > button:hover {{
    background: rgba(255, 255, 255, 0.03) !important;
    color: white !important;
}}

/* Form inputs styling override */
div[data-baseweb="input"], div[data-baseweb="select"] {{
    background-color: rgba(17, 25, 40, 0.6) !important;
    border: 1px solid var(--card-border) !important;
    border-radius: 8px !important;
    color: white !important;
}}

div[data-baseweb="input"]:focus-within, div[data-baseweb="select"]:focus-within {{
    border-color: var(--primary-accent) !important;
}}

/* Custom file uploader styling */
div[data-testid="stFileUploader"] {{
    background-color: rgba(17, 25, 40, 0.4) !important;
    border: 1px dashed var(--card-border) !important;
    border-radius: 12px !important;
    padding: 20px !important;
}}

/* Checkbox & Radio Button Overrides */
span[data-testid="stWidgetLabel"] {{
    color: var(--text-primary) !important;
    font-weight: 500 !important;
}}

label[data-testid="stCheckbox"] span:first-child, label[data-testid="stRadioButton"] span:first-child {{
    border-color: var(--card-border) !important;
}}

label[data-testid="stCheckbox"]:hover span:first-child, label[data-testid="stRadioButton"]:hover span:first-child {{
    border-color: var(--primary-accent) !important;
}}

/* Reusable Styled HTML Tables */
.styled-table {{
    width: 100%;
    border-collapse: collapse;
    margin: 10px 0;
    font-size: var(--space-md);
    text-align: left;
    border-radius: 8px;
    overflow: hidden;
}}

.styled-table th {{
    background-color: rgba(59, 130, 246, 0.12);
    color: var(--secondary-accent);
    font-weight: 600;
    padding: 12px 16px;
    border-bottom: 2px solid var(--card-border);
}}

.styled-table td {{
    padding: 12px 16px;
    border-bottom: 1px solid var(--card-border);
    color: var(--text-primary);
    transition: background-color 0.15s ease;
}}

.styled-table tr:hover td {{
    background-color: rgba(255, 255, 255, 0.03);
}}

/* Custom Notification Toast Alerts styling */
.ds-notification-container {{
    display: flex;
    align-items: center;
    gap: 12px;
    background: rgba(17, 25, 40, 0.85);
    backdrop-filter: blur(12px);
    border-radius: 8px;
    padding: 14px 20px;
    margin-bottom: 12px;
    box-shadow: 0 4px 15px rgba(0, 0, 0, 0.2);
    animation: slideInRight 0.3s ease-out forwards;
    border-left: 5px solid var(--primary-accent);
}}

/* Style Streamlit dialogs globally to use DART dark glassmorphic theme */
div[data-testid="stDialog"] {{
    background-color: #0B1329 !important;
    backdrop-filter: blur(20px) !important;
    border: 1px solid var(--card-border) !important;
    border-radius: 16px !important;
    box-shadow: 0 12px 40px rgba(0,0,0,0.5) !important;
    color: #FFFFFF !important;
    animation: fadeIn 0.3s ease-out;
}}
div[data-testid="stDialog"] div[data-testid="stHeader"] {{
    background-color: transparent !important;
    border-bottom: none !important;
}}
div[data-testid="stDialog"] button[aria-label="Close"] {{
    color: #FFFFFF !important;
}}

/* Loader Spinner animations */
.ds-loader-spinner {{
    border: 3px solid rgba(255, 255, 255, 0.05);
    border-top: 3px solid var(--primary-accent);
    border-radius: 50%;
    width: 40px;
    height: 40px;
    animation: spin 1s linear infinite;
    margin: 20px auto;
}}

.ds-loader-text {{
    font-size: 0.875rem;
    color: var(--text-secondary);
    text-align: center;
    font-weight: 500;
}}
"""

def apply_theme():
    """
    Applies the global custom styles to the current Streamlit page.
    Should be called at the start of every page file.
    """
    st.markdown(f"<style>{THEME_CSS}</style>", unsafe_allow_html=True)
