"""
System Log Configurator
"""
import logging
import sys

def setup_logger(name: str = "DART") -> logging.Logger:
    """
    Initializes a standard console logger with clean formatting.
    """
    logger = logging.getLogger(name)
    
    # Avoid duplicate handlers if logger is re-initialized
    if logger.handlers:
        return logger
        
    logger.setLevel(logging.INFO)
    
    formatter = logging.Formatter(
        "[%(asctime)s] [%(levelname)s] [%(name)s]: %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    )
    
    # Console Handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)
    
    return logger

# Create main app log instance
logger = setup_logger()
