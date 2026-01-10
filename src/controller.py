"""
Backup controller module.
Main controller that orchestrates the complete backup process.
"""

from datetime import datetime
from pathlib import Path
from typing import List, Optional

from .utils import (
    load_config_from_env,
    BackupLogger,
    OdooInstance
)
from .backup import BackupOrchestrator, BackupResult
from .storage import R2Uploader, RetentionManager, LocalCleanup
from .notification import DiscordNotifier, EmailNotifier


class BackupController:
    """Main controller for the backup process."""
    
    def __init__(self, env_path: Optional[str] = None):
        """
        Initialize the backup controller.
        
        Args:
            env_path: Optional path to .env file
        """
        self.env_path = env_path
        self._load_configuration()
        self._initialize_components()
    
    def _load_configuration(self) -> None:
        """Load all configuration from environment."""
        (
            self.instances,
            self.r2_config,
            self.retention_policy,
            self.discord_config,
            self.smtp_config,
            self.backup_config
        ) = load_config_from_env(self.env_path)
        
        self.logger = BackupLogger.get_logger(
            self.backup_config.log_file,
            self.backup_config.log_level
        )
    
    def _initialize_components(self) -> None:
        """Initialize all backup components."""
        self.orchestrator = BackupOrchestrator(self.backup_config)
        self.r2_uploader = R2Uploader(self.r2_config)
        self.retention_manager = RetentionManager(self.r2_config, self.retention_policy)
        self.local_cleanup = LocalCleanup(self.backup_config.temp_dir)
        self.discord_notifier = DiscordNotifier(self.discord_config)
        self.email_notifier = EmailNotifier(self.smtp_config)
    
    def run_backup(self, instance_filter: Optional[str] = None, 
                   dry_run: bool = False) -> List[BackupResult]:
        """
        Run the complete backup process.
        
        Args:
            instance_filter: Optional instance name to backup only that instance
            dry_run: If True, simulate without making changes
            
        Returns:
            List of backup results
        """
        start_time = datetime.utcnow()
        self.logger.info(f"Starting backup run at {start_time.isoformat()}")
        
        instances = self._filter_instances(instance_filter)
        results = []
        
        for instance in instances:
            result = self._backup_single_instance(instance, dry_run)
            results.append(result)
        
        if not dry_run:
            self._apply_retention_policy()
            self._cleanup_old_local_files()
        
        self._send_notifications(results)
        
        duration = (datetime.utcnow() - start_time).total_seconds()
        self.logger.info(f"Backup run completed in {duration:.1f}s")
        
        return results
    
    def _filter_instances(self, instance_filter: Optional[str]) -> List[OdooInstance]:
        """Filter instances based on the provided filter."""
        if instance_filter is None:
            return self.instances
        
        filtered = [i for i in self.instances if i.name == instance_filter]
        
        if not filtered:
            available = [i.name for i in self.instances]
            raise ValueError(
                f"Instance '{instance_filter}' not found. "
                f"Available: {', '.join(available)}"
            )
        
        return filtered
    
    def _backup_single_instance(self, instance: OdooInstance, 
                                 dry_run: bool) -> BackupResult:
        """Backup a single instance."""
        self.logger.info(f"Processing instance: {instance.name}")
        
        if dry_run:
            self.logger.info(f"[DRY RUN] Would backup {instance.name}")
            return BackupResult(
                success=True,
                instance_name=instance.name,
                archive_path=None,
                archive_size_mb=0.0,
                duration_seconds=0.0,
                error_message=None,
                step_messages={'dry_run': 'Simulated backup'}
            )
        
        result = self.orchestrator.execute_backup(instance)
        
        if result.success and result.archive_path:
            upload_success = self._upload_to_r2(result.archive_path)
            
            if upload_success:
                self.local_cleanup.cleanup_file(result.archive_path)
            else:
                result = BackupResult(
                    success=False,
                    instance_name=result.instance_name,
                    archive_path=result.archive_path,
                    archive_size_mb=result.archive_size_mb,
                    duration_seconds=result.duration_seconds,
                    error_message="Upload to R2 failed",
                    step_messages=result.step_messages
                )
        
        return result
    
    def _upload_to_r2(self, archive_path: Path) -> bool:
        """Upload backup archive to R2."""
        success, message = self.r2_uploader.upload_file(archive_path)
        
        if success:
            verified = self.r2_uploader.verify_upload(archive_path.name)
            if not verified:
                self.logger.error("Upload verification failed")
                return False
        
        return success
    
    def _apply_retention_policy(self) -> None:
        """Apply retention policy to R2 bucket."""
        try:
            self.retention_manager.apply_retention_policy()
        except Exception as e:
            self.logger.error(f"Retention policy failed: {e}")
    
    def _cleanup_old_local_files(self) -> None:
        """Clean up old local backup files."""
        self.local_cleanup.cleanup_old_files(max_age_hours=24)
    
    def _send_notifications(self, results: List[BackupResult]) -> None:
        """Send notifications based on backup results."""
        failures = [r for r in results if not r.success]
        
        for failure in failures:
            self.discord_notifier.send_failure_alert(
                failure.instance_name,
                failure.error_message or "Unknown error",
                failure.step_messages
            )
            self.email_notifier.send_failure_email(
                failure.instance_name,
                failure.error_message or "Unknown error"
            )
        
        if not failures:
            self.discord_notifier.send_summary(results)
            self.email_notifier.send_success_email(results)
    
    def run_retention_only(self) -> None:
        """Run only the retention policy."""
        self.logger.info("Running retention policy only")
        self._apply_retention_policy()
