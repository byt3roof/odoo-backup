"""Storage modules for the Odoo backup system."""

from .r2_uploader import R2Uploader, R2UploadError
from .retention_manager import RetentionManager, BackupInfo
from .local_cleanup import LocalCleanup

__all__ = [
    'R2Uploader',
    'R2UploadError',
    'RetentionManager',
    'BackupInfo',
    'LocalCleanup'
]
