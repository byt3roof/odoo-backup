"""
Local cleanup module.
Handles cleanup of local backup files after upload.
"""

import os
from pathlib import Path
from typing import List

from ..utils import BackupLogger


class LocalCleanup:
    """Handles cleanup of local backup files."""
    
    def __init__(self, temp_dir: str):
        """
        Initialize the cleanup handler.
        
        Args:
            temp_dir: Temporary directory path
        """
        self.temp_dir = Path(temp_dir)
        self.logger = BackupLogger.get_logger()
    
    def cleanup_file(self, file_path: Path) -> bool:
        """
        Remove a specific file.
        
        Args:
            file_path: Path to the file to remove
            
        Returns:
            True if successful, False otherwise
        """
        try:
            if file_path.exists():
                file_path.unlink()
                self.logger.debug(f"Cleaned up local file: {file_path}")
                return True
            return False
        except Exception as e:
            self.logger.warning(f"Failed to cleanup {file_path}: {e}")
            return False
    
    def cleanup_old_files(self, max_age_hours: int = 24) -> int:
        """
        Remove old files from the temp directory.
        
        Args:
            max_age_hours: Maximum age of files to keep
            
        Returns:
            Number of files removed
        """
        import time
        
        removed = 0
        cutoff = time.time() - (max_age_hours * 3600)
        
        if not self.temp_dir.exists():
            return 0
        
        for file_path in self.temp_dir.glob('*.zip'):
            try:
                if file_path.stat().st_mtime < cutoff:
                    file_path.unlink()
                    removed += 1
                    self.logger.debug(f"Removed old file: {file_path}")
            except Exception as e:
                self.logger.warning(f"Failed to remove {file_path}: {e}")
        
        if removed > 0:
            self.logger.info(f"Cleaned up {removed} old local backup files")
        
        return removed
    
    def get_local_backups(self) -> List[Path]:
        """
        List all backup files in the temp directory.
        
        Returns:
            List of backup file paths
        """
        if not self.temp_dir.exists():
            return []
        
        return sorted(self.temp_dir.glob('*.zip'), reverse=True)
