"""
Retention policy manager module.
Handles backup rotation and cleanup according to retention rules.
"""

from datetime import datetime, timedelta
from typing import List, Dict, Tuple
from dataclasses import dataclass

from ..utils import R2Config, RetentionPolicy, BackupLogger
from ..backup.archive_creator import get_backup_filename_info
from .r2_uploader import R2Uploader


@dataclass
class BackupInfo:
    """Information about a backup file."""
    key: str
    instance_name: str
    backup_date: datetime
    size_bytes: int
    is_weekly: bool


class RetentionManager:
    """Manages backup retention and cleanup in R2."""
    
    def __init__(self, r2_config: R2Config, retention_policy: RetentionPolicy):
        """
        Initialize the retention manager.
        
        Args:
            r2_config: R2 configuration
            retention_policy: Retention policy settings
        """
        self.r2_config = r2_config
        self.policy = retention_policy
        self.logger = BackupLogger.get_logger()
        self.uploader = R2Uploader(r2_config)
    
    def apply_retention_policy(self) -> Tuple[int, int]:
        """
        Apply retention policy to all backups in the bucket.
        
        Returns:
            Tuple of (deleted_count, kept_count)
        """
        self.logger.info("Applying retention policy to R2 bucket")
        
        try:
            all_backups = self._list_all_backups()
            backups_by_instance = self._group_by_instance(all_backups)
            
            total_deleted = 0
            total_kept = 0
            
            for instance_name, backups in backups_by_instance.items():
                deleted, kept = self._apply_policy_to_instance(instance_name, backups)
                total_deleted += deleted
                total_kept += kept
            
            self.logger.info(
                f"Retention policy applied: {total_deleted} deleted, {total_kept} kept"
            )
            
            return total_deleted, total_kept
            
        except Exception as e:
            self.logger.error(f"Failed to apply retention policy: {e}")
            raise
    
    def _list_all_backups(self) -> List[BackupInfo]:
        """List all backup files in the R2 bucket."""
        backups = []
        
        paginator = self.uploader.client.get_paginator('list_objects_v2')
        pages = paginator.paginate(Bucket=self.r2_config.bucket_name)
        
        for page in pages:
            for obj in page.get('Contents', []):
                key = obj['Key']
                
                if not key.endswith('.zip'):
                    continue
                
                try:
                    instance_name, backup_date = get_backup_filename_info(key)
                    is_weekly = backup_date.weekday() == 6
                    
                    backups.append(BackupInfo(
                        key=key,
                        instance_name=instance_name,
                        backup_date=backup_date,
                        size_bytes=obj['Size'],
                        is_weekly=is_weekly
                    ))
                except ValueError:
                    self.logger.warning(f"Skipping unrecognized backup file: {key}")
        
        return backups
    
    def _group_by_instance(self, backups: List[BackupInfo]) -> Dict[str, List[BackupInfo]]:
        """Group backups by instance name."""
        grouped = {}
        
        for backup in backups:
            if backup.instance_name not in grouped:
                grouped[backup.instance_name] = []
            grouped[backup.instance_name].append(backup)
        
        for instance_backups in grouped.values():
            instance_backups.sort(key=lambda b: b.backup_date, reverse=True)
        
        return grouped
    
    def _apply_policy_to_instance(self, instance_name: str, 
                                   backups: List[BackupInfo]) -> Tuple[int, int]:
        """Apply retention policy to a single instance's backups."""
        now = datetime.utcnow()
        daily_cutoff = now - timedelta(days=self.policy.daily_days)
        weekly_cutoff = now - timedelta(weeks=self.policy.weekly_weeks)
        
        to_keep = set()
        to_delete = set()
        
        for backup in backups:
            if backup.backup_date >= daily_cutoff:
                to_keep.add(backup.key)
                continue
            
            if backup.is_weekly and backup.backup_date >= weekly_cutoff:
                to_keep.add(backup.key)
                continue
            
            to_delete.add(backup.key)
        
        deleted_count = self._delete_backups(list(to_delete))
        
        self.logger.info(
            f"Instance {instance_name}: kept {len(to_keep)}, deleted {deleted_count}"
        )
        
        return deleted_count, len(to_keep)
    
    def _delete_backups(self, keys: List[str]) -> int:
        """Delete backup files from R2."""
        deleted = 0
        
        for key in keys:
            try:
                self.uploader.client.delete_object(
                    Bucket=self.r2_config.bucket_name,
                    Key=key
                )
                self.logger.debug(f"Deleted: {key}")
                deleted += 1
            except Exception as e:
                self.logger.error(f"Failed to delete {key}: {e}")
        
        return deleted
