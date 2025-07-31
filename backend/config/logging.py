import os
import sys
from pathlib import Path
from loguru import logger

def setup_logging():
    """Configure logging for the application"""
    
    # Remove default logger
    logger.remove()
    
    # Get configuration from environment
    log_level = os.getenv("LOG_LEVEL", "INFO").upper()
    log_file_path = os.getenv("LOG_FILE_PATH", "/app/data/logs/app.log")
    log_max_size = f"{os.getenv('LOG_MAX_SIZE_MB', '100')} MB"
    log_backup_count = int(os.getenv("LOG_BACKUP_COUNT", "5"))
    
    # Ensure log directory exists
    log_dir = Path(log_file_path).parent
    log_dir.mkdir(parents=True, exist_ok=True)
    
    # Console logging with colors
    logger.add(
        sys.stdout,
        level=log_level,
        format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>",
        colorize=True
    )
    
    # File logging with rotation
    logger.add(
        log_file_path,
        level=log_level,
        format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} - {message}",
        rotation=log_max_size,
        retention=log_backup_count,
        compression="zip",
        serialize=False
    )
    
    # Log configuration
    logger.info(f"Logging configured - Level: {log_level}, File: {log_file_path}")
    
    return logger 