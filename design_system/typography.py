"""
Corporate Blue and Dark Theme Design Tokens: Typography
"""
import streamlit as st

FONT_FAMILY = "'Poppins', 'Inter', -apple-system, BlinkMacSystemFont, sans-serif"
FONT_IMPORT = "@import url('https://fonts.googleapis.com/css2?family=Poppins:wght@300;400;500;600;700;800&display=swap');"

# Font Sizes
SIZE_XS = "0.75rem"
SIZE_SM = "0.875rem"
SIZE_BASE = "1rem"
SIZE_MD = "1.125rem"
SIZE_LG = "1.25rem"
SIZE_XL = "1.5rem"
SIZE_2XL = "1.875rem"
SIZE_3XL = "2.25rem"
SIZE_4XL = "3.25rem"

# Font Weights
WEIGHT_LIGHT = "300"
WEIGHT_REGULAR = "400"
WEIGHT_MEDIUM = "500"
WEIGHT_SEMIBOLD = "600"
WEIGHT_BOLD = "700"

# Component Documentation Usage Example:
# ---------------------------------------------
# from frontend.design_system import typography as ty
# ty.display_title("Big Hero Metric")
# ty.page_title("Operational Summary")
# ty.section_title("Monthly Boardings")
# ty.card_title("Daily Flow")
# ty.body_text("This text represents standard system body details.")
# ty.caption("Updated 5 minutes ago")

# Python wrappers for Typography
def display_title(text: str, key: str = None):
    st.markdown(f'<h1 class="ds-display-title" {f"id={key}" if key else ""}>{text}</h1>', unsafe_allow_html=True)

def page_title(text: str, key: str = None):
    st.markdown(f'<h2 class="ds-page-title" {f"id={key}" if key else ""}>{text}</h2>', unsafe_allow_html=True)

def section_title(text: str, key: str = None):
    st.markdown(f'<h3 class="ds-section-title" {f"id={key}" if key else ""}>{text}</h3>', unsafe_allow_html=True)

def card_title(text: str, key: str = None):
    st.markdown(f'<h4 class="ds-card-title" {f"id={key}" if key else ""}>{text}</h4>', unsafe_allow_html=True)

def body_text(text: str, key: str = None):
    st.markdown(f'<p class="ds-body" {f"id={key}" if key else ""}>{text}</p>', unsafe_allow_html=True)

def caption(text: str, key: str = None):
    st.markdown(f'<span class="ds-caption" {f"id={key}" if key else ""}>{text}</span>', unsafe_allow_html=True)

# CSS rules for typography injection
TYPOGRAPHY_CSS_VARS = f"""
{FONT_IMPORT}

body, html, [data-testid="stAppViewContainer"] {{
    font-family: {FONT_FAMILY};
    color: var(--text-primary);
    -webkit-font-smoothing: antialiased;
}}

h1, h2, h3, h4, h5, h6 {{
    font-family: {FONT_FAMILY};
    font-weight: {WEIGHT_SEMIBOLD};
    color: #FFFFFF;
    letter-spacing: -0.02em;
    margin: 0;
}}

.ds-display-title {{
    font-family: {FONT_FAMILY};
    font-size: {SIZE_4XL};
    font-weight: 800;
    line-height: 1.2;
    background: linear-gradient(135deg, #FFFFFF 30%, var(--secondary-accent) 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    margin-bottom: var(--space-md);
    letter-spacing: -0.03em;
}}

.ds-page-title {{
    font-family: {FONT_FAMILY};
    font-size: {SIZE_2XL};
    font-weight: 700;
    line-height: 1.3;
    color: #FFFFFF;
    margin-bottom: var(--space-sm);
}}

.ds-section-title {{
    font-family: {FONT_FAMILY};
    font-size: {SIZE_XL};
    font-weight: 600;
    line-height: 1.4;
    color: var(--secondary-accent);
    margin-bottom: var(--space-xs);
}}

.ds-card-title {{
    font-family: {FONT_FAMILY};
    font-size: {SIZE_MD};
    font-weight: 600;
    line-height: 1.4;
    color: #FFFFFF;
    margin-bottom: var(--space-xs);
}}

.ds-body {{
    font-family: {FONT_FAMILY};
    font-size: {SIZE_BASE};
    font-weight: {WEIGHT_REGULAR};
    line-height: 1.6;
    color: var(--text-secondary);
}}

.ds-caption {{
    font-family: {FONT_FAMILY};
    font-size: {SIZE_XS};
    font-weight: {WEIGHT_LIGHT};
    line-height: 1.4;
    color: var(--text-muted);
}}
"""
