"""
Corporate Blue and Dark Theme Design Tokens: Colors
"""

# Base Backgrounds
BG_PRIMARY = "#0B0F19"       # Deep navy-blue background
BG_SIDEBAR = "#090C15"       # Slightly darker sidebar background

# Card Styles (Glassmorphism values)
CARD_BG = "rgba(17, 25, 40, 0.65)"
CARD_BORDER = "rgba(255, 255, 255, 0.08)"
CARD_BLUR = "16px"
CARD_SHADOW = "0 8px 32px 0 rgba(0, 0, 0, 0.37)"

# Corporate Blue Accents
PRIMARY_ACCENT = "#3B82F6"   # Electric corporate blue
SECONDARY_ACCENT = "#60A5FA" # Light blue highlight
GRADIENT_START = "#0072FF"   # Electric blue gradient start
GRADIENT_END = "#00C6FF"     # Cyan gradient end

# Status Colors
SUCCESS = "#10B981"          # Emerald green
WARNING = "#F59E0B"          # Amber yellow
DANGER = "#EF4444"           # Red error
INFO = "#3B82F6"             # Blue indicator

# Chart Palette (Phase 2 Specifics)
CHART_BLUE = "#3B82F6"
CHART_GREEN = "#10B981"
CHART_ORANGE = "#F59E0B"
CHART_GRAY = "#6B7280"
CHART_COLORS = [CHART_BLUE, CHART_GREEN, CHART_ORANGE, CHART_GRAY]

# Text Colors
TEXT_PRIMARY = "#F3F4F6"     # Off-white
TEXT_SECONDARY = "#9CA3AF"   # Muted gray
TEXT_MUTED = "#6B7280"       # Dark gray
TEXT_ON_ACCENT = "#FFFFFF"

# Raw styles for CSS Injection
GLOBAL_CSS_VARS = f"""
:root {{
    --bg-primary: {BG_PRIMARY};
    --bg-sidebar: {BG_SIDEBAR};
    --card-bg: {CARD_BG};
    --card-border: {CARD_BORDER};
    --card-blur: {CARD_BLUR};
    --primary-accent: {PRIMARY_ACCENT};
    --secondary-accent: {SECONDARY_ACCENT};
    --gradient-start: {GRADIENT_START};
    --gradient-end: {GRADIENT_END};
    --text-primary: {TEXT_PRIMARY};
    --text-secondary: {TEXT_SECONDARY};
    --text-muted: {TEXT_MUTED};
    --success: {SUCCESS};
    --warning: {WARNING};
    --danger: {DANGER};
    --info: {INFO};
}}
"""
