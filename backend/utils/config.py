"""
Legacy configuration wrapper pointing to the central config folder.
"""
from config.settings import *
import logging

logger = logging.getLogger("DART.Config")
logger.debug("Config module redirected to root config folder.")
