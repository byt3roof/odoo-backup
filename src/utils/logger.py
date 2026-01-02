"""
Logging utility module.
Provides consistent logging across the backup system.
"""

import logging
import sys
from pathlib import Path
from typing import Optional


class BackupLogger:
    """Centralized logger for the backup system."""
    
    _instance: Optional[logging.Logger] = None
    
    @classmethod
    def get_logger(cls, log_file: str = '/var/log/odoo_backup.log', 
                   log_level: str = 'INFO') -> logging.Logger:
        """
        Get or create the backup system logger.
        
        Args:
            log_file: Path to the log file
            log_level: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
            
        Returns:
            Configured logger instance
        """
        if cls._instance is not None:
            return cls._instance
        
        cls._instance = cls._create_logger(log_file, log_level)
        return cls._instance
    
    @classmethod
    def _create_logger(cls, log_file: str, log_level: str) -> logging.Logger:
        """Create and configure the logger."""
        logger = logging.getLogger('odoo_backup')
        logger.setLevel(getattr(logging, log_level.upper(), logging.INFO))
        
        formatter = logging.Formatter(
            '%(asctime)s - %(levelname)s - %(name)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setFormatter(formatter)
        logger.addHandler(console_handler)
        
        try:
            log_path = Path(log_file)
            log_path.parent.mkdir(parents=True, exist_ok=True)
            file_handler = logging.FileHandler(log_file)
            file_handler.setFormatter(formatter)
            logger.addHandler(file_handler)
        except PermissionError:
            logger.warning(f"Cannot write to {log_file}, using console only")
        
        return logger
    
    @classmethod
    def reset(cls):
        """Reset the logger instance (useful for testing)."""
        cls._instance = None
