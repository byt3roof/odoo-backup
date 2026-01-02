"""Backup modules for the Odoo backup system."""

from .database_dump import dump_database, DatabaseDumpError
from .filestore_copy import copy_filestore, FilestoreCopyError
from .manifest_generator import generate_manifest, ManifestGenerationError
from .archive_creator import create_backup_archive, get_backup_filename_info, ArchiveCreationError
from .orchestrator import BackupOrchestrator, BackupResult

__all__ = [
    'dump_database',
    'DatabaseDumpError',
    'copy_filestore',
    'FilestoreCopyError',
    'generate_manifest',
    'ManifestGenerationError',
    'create_backup_archive',
    'get_backup_filename_info',
    'ArchiveCreationError',
    'BackupOrchestrator',
    'BackupResult'
]
