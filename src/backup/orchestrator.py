"""
Backup orchestrator module.
Coordinates the complete backup process for an Odoo instance.
"""

import shutil
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Optional

from ..utils import OdooInstance, BackupConfig, BackupLogger
from .database_dump import dump_database
from .filestore_copy import copy_filestore
from .manifest_generator import generate_manifest
from .archive_creator import create_backup_archive


@dataclass
class BackupResult:
    """Result of a backup operation."""
    success: bool
    instance_name: str
    archive_path: Optional[Path]
    archive_size_mb: float
    duration_seconds: float
    error_message: Optional[str]
    step_messages: dict


class BackupOrchestrator:
    """Orchestrates the complete backup process for Odoo instances."""
    
    def __init__(self, backup_config: BackupConfig):
        """
        Initialize the orchestrator.
        
        Args:
            backup_config: General backup settings
        """
        self.backup_config = backup_config
        self.logger = BackupLogger.get_logger(
            backup_config.log_file,
            backup_config.log_level
        )
        self.temp_dir = Path(backup_config.temp_dir)
    
    def execute_backup(self, instance: OdooInstance) -> BackupResult:
        """
        Execute a complete backup for an Odoo instance.
        
        Args:
            instance: Odoo instance to backup
            
        Returns:
            BackupResult with details of the operation
        """
        start_time = datetime.utcnow()
        step_messages = {}
        
        self.logger.info(f"Starting backup for instance: {instance.name}")
        
        work_dir = self._prepare_work_directory(instance.name)
        
        try:
            success, msg = dump_database(instance, work_dir)
            step_messages['database'] = msg
            if not success:
                return self._create_failure_result(
                    instance, start_time, f"Database dump failed: {msg}", step_messages
                )
            
            success, msg = copy_filestore(instance, work_dir)
            step_messages['filestore'] = msg
            if not success:
                return self._create_failure_result(
                    instance, start_time, f"Filestore copy failed: {msg}", step_messages
                )
            
            success, msg = generate_manifest(instance, work_dir)
            step_messages['manifest'] = msg
            if not success:
                return self._create_failure_result(
                    instance, start_time, f"Manifest generation failed: {msg}", step_messages
                )
            
            success, msg, archive_path = create_backup_archive(
                instance, work_dir, self.temp_dir
            )
            step_messages['archive'] = msg
            if not success:
                return self._create_failure_result(
                    instance, start_time, f"Archive creation failed: {msg}", step_messages
                )
            
            return self._create_success_result(
                instance, start_time, archive_path, step_messages
            )
            
        finally:
            self._cleanup_work_directory(work_dir)
    
    def _prepare_work_directory(self, instance_name: str) -> Path:
        """Create a clean working directory for the backup."""
        self.temp_dir.mkdir(parents=True, exist_ok=True)
        
        timestamp = datetime.utcnow().strftime('%Y%m%d_%H%M%S')
        work_dir = self.temp_dir / f"work_{instance_name}_{timestamp}"
        
        if work_dir.exists():
            shutil.rmtree(work_dir)
        
        work_dir.mkdir(parents=True)
        self.logger.debug(f"Created work directory: {work_dir}")
        
        return work_dir
    
    def _cleanup_work_directory(self, work_dir: Path) -> None:
        """Remove the working directory after backup."""
        try:
            if work_dir.exists():
                shutil.rmtree(work_dir)
                self.logger.debug(f"Cleaned up work directory: {work_dir}")
        except Exception as e:
            self.logger.warning(f"Failed to cleanup work directory: {e}")
    
    def _create_success_result(self, instance: OdooInstance, 
                                start_time: datetime,
                                archive_path: Path,
                                step_messages: dict) -> BackupResult:
        """Create a successful backup result."""
        duration = (datetime.utcnow() - start_time).total_seconds()
        size_mb = archive_path.stat().st_size / (1024 * 1024)
        
        self.logger.info(
            f"Backup completed for {instance.name}: "
            f"{size_mb:.2f} MB in {duration:.1f}s"
        )
        
        return BackupResult(
            success=True,
            instance_name=instance.name,
            archive_path=archive_path,
            archive_size_mb=size_mb,
            duration_seconds=duration,
            error_message=None,
            step_messages=step_messages
        )
    
    def _create_failure_result(self, instance: OdooInstance,
                                start_time: datetime,
                                error_message: str,
                                step_messages: dict) -> BackupResult:
        """Create a failed backup result."""
        duration = (datetime.utcnow() - start_time).total_seconds()
        
        self.logger.error(f"Backup failed for {instance.name}: {error_message}")
        
        return BackupResult(
            success=False,
            instance_name=instance.name,
            archive_path=None,
            archive_size_mb=0.0,
            duration_seconds=duration,
            error_message=error_message,
            step_messages=step_messages
        )
