"""
Corporate Blue and Dark Theme Design Tokens: Spacing
"""
import streamlit as st

# Padding & Margin Sizes
SPACE_XS = "4px"
SPACE_SM = "8px"
SPACE_MD = "16px"
SPACE_LG = "24px"
SPACE_XL = "32px"
SPACE_2XL = "48px"
SPACE_3XL = "64px"

# CSS spacing variables
SPACING_CSS_VARS = f"""
:root {{
    --space-xs: {SPACE_XS};
    --space-sm: {SPACE_SM};
    --space-md: {SPACE_MD};
    --space-lg: {SPACE_LG};
    --space-xl: {SPACE_XL};
    --space-2xl: {SPACE_2XL};
    --space-3xl: {SPACE_3XL};
}}
"""

def vertical_spacer(height_px: int = 16):
    """
    Renders a vertical spacer component with precise pixel height.
    This guarantees exact layouts across pages.
    """
    st.markdown(
        f'<div style="height: {height_px}px; margin: 0; padding: 0;"></div>',
        unsafe_allow_html=True
    )
