import os
from pathlib import Path

try:
    from dotenv import load_dotenv
except ModuleNotFoundError:
    def load_dotenv(dotenv_path=None):
        return False

# Load env variables from a .env file if it exists
env_path = Path(__file__).resolve().parent.parent / '.env'
load_dotenv(dotenv_path=env_path)

# App Environment
ENV = os.getenv("APP_ENV", "development")
DEBUG = os.getenv("APP_DEBUG", "True").lower() == "true"

# Secret key for hashing & sessions
SECRET_KEY = os.getenv("SECRET_KEY", "dart-intelligence-secure-key-2026")

# Database Configuration
DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = os.getenv("DB_PORT", "5432")
DB_NAME = os.getenv("DB_NAME", "dart_db")
DB_USER = os.getenv("DB_USER", "postgres")
DB_PASSWORD = os.getenv("DB_PASSWORD", "postgres")

# Database URL for SQLAlchemy or psycopg2
DATABASE_URL = os.getenv(
    "DATABASE_URL", 
    f"postgresql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
)

# Application Metadata
APP_VERSION = "2.0.0"
RELEASE_STAGE = "Phase 1 - Base Architecture"

# Operational Configurations
DEFAULT_REUSE_WINDOW_MINUTES = 5

