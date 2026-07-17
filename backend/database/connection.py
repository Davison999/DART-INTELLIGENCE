"""
Database Connection and Session Manager
"""
import logging
from config.settings import DATABASE_URL

# Set up local logger
logger = logging.getLogger("DART.Database")

class DatabaseManager:
    _instance = None
    _engine = None
    _session_factory = None

    def __new__(cls, *args, **kwargs):
        if not cls._instance:
            cls._instance = super(DatabaseManager, cls).__new__(cls, *args, **kwargs)
        return cls._instance

    def __init__(self):
        # Prevent re-initialization
        if self._engine is not None:
            return
            
        try:
            from sqlalchemy import create_engine
            from sqlalchemy.orm import sessionmaker
            
            logger.info("Initializing SQLAlchemy Database Engine...")
            self._engine = create_engine(
                DATABASE_URL,
                pool_size=5,
                max_overflow=10,
                pool_timeout=30,
                pool_recycle=1800
            )
            self._session_factory = sessionmaker(bind=self._engine)
            logger.info("Database connection engine successfully established.")
        except Exception as e:
            logger.warning(
                f"Failed to initialize database engine: {e}. "
                "Application will fallback to memory-based operations or service mocks."
            )
            self._engine = None
            self._session_factory = None

    def get_session(self):
        """
        Returns a context session.
        Usage: 
            with db.get_session() as session:
                session.query(...)
        """
        if not self._session_factory:
            raise ConnectionError("Database session factory is not configured.")
        return self._session_factory()

    def check_connection(self) -> bool:
        """
        Validates connection status. Returns True if DB is responsive.
        """
        import os
        use_postgres = os.getenv("USE_POSTGRES", "false").lower() == "true" or os.getenv("DB_TYPE") == "postgres"
        if not use_postgres:
            return True
            
        if not self._engine:
            return False
        try:
            from sqlalchemy import text
            with self._engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            return True
        except Exception as e:
            logger.error(f"Connection status check failed: {e}")
            return False

# Initialize Global connection manager
db_manager = DatabaseManager()
