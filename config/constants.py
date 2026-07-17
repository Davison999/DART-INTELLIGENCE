"""
Global constants for DART Intelligence v2 application.
"""

# Branding Constants
APP_NAME = "DART Intelligence"
TAGLINE = "Turning Passenger Data into Smarter Transport Decisions"
COMPANY_NAME = "DART Management"

# Session State Keys
SESSION_AUTH_KEY = "authenticated"
SESSION_USER_KEY = "user_info"
SESSION_PAGE_KEY = "current_page"
SESSION_ROLE_KEY = "user_role"

# System Roles
ROLE_ADMIN = "Admin"
ROLE_ANALYST = "Analyst"
ROLE_OPERATOR = "Operator"

# Default System Configs
DEFAULT_CACHE_TTL = 3600  # 1 hour cache duration
DEFAULT_MAX_RECORDS = 5000

# Fare Configs
BASE_FARE = 1000

# Capacity Configs
SYSTEM_CAPACITY_THRESHOLD = 35000
