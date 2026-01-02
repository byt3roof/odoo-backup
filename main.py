#!/usr/bin/env python3
"""
Odoo Backup System - Main Entry Point

This script orchestrates the complete backup process:
1. Load configuration from environment
2. Create backups for all configured Odoo instances
3. Upload backups to Cloudflare R2
4. Apply retention policy
5. Cleanup local files
6. Send notifications

Usage:
    python main.py                  # Run full backup
    python main.py --instance NAME  # Backup specific instance
    python main.py --dry-run        # Preview without changes
    python main.py --retention-only # Only apply retention policy
"""

import sys
import argparse
from pathlib import Path
from datetime import datetime
from typing import List, Optional

sys.path.insert(0, str(Path(__file__).parent))

from src.utils import (
    load_config_from_env,
    BackupLogger,
    ConfigurationError,
    OdooInstance
)
from src.backup import BackupOrchestrator, BackupResult
from src.storage import R2Uploader, RetentionManager, LocalCleanup
from src.notification import DiscordNotifier, EmailNotifier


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


def parse_arguments() -> argparse.Namespace:
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(
        description='Odoo Backup System - Automated backup to Cloudflare R2'
    )
    
    parser.add_argument(
        '--instance',
        type=str,
        help='Backup only the specified instance'
    )
    
    parser.add_argument(
        '--dry-run',
        action='store_true',
        help='Simulate backup without making changes'
    )
    
    parser.add_argument(
        '--retention-only',
        action='store_true',
        help='Only apply retention policy, skip backup'
    )
    
    parser.add_argument(
        '--env-file',
        type=str,
        default=None,
        help='Path to .env file (default: auto-detect)'
    )
    
    return parser.parse_args()


def main() -> int:
    """Main entry point."""
    args = parse_arguments()
    
    try:
        controller = BackupController(args.env_file)
        
        if args.retention_only:
            controller.run_retention_only()
        else:
            results = controller.run_backup(
                instance_filter=args.instance,
                dry_run=args.dry_run
            )
            
            failures = sum(1 for r in results if not r.success)
            if failures > 0:
                return 1
        
        return 0
        
    except ConfigurationError as e:
        print(f"Configuration error: {e}", file=sys.stderr)
        return 2
        
    except Exception as e:
        print(f"Unexpected error: {e}", file=sys.stderr)
        return 3


if __name__ == '__main__':
    sys.exit(main())
