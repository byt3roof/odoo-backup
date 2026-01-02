"""
Archive creator module.
Handles creating the final backup ZIP archive.
"""

import zipfile
from datetime import datetime
from pathlib import Path
from typing import Tuple

from ..utils import OdooInstance, BackupLogger


class ArchiveCreationError(Exception):
    """Raised when archive creation fails."""
    pass


def create_backup_archive(instance: OdooInstance, 
                          backup_dir: Path, 
                          output_dir: Path) -> Tuple[bool, str, Path]:
    """
    Create a ZIP archive from the backup directory.
    
    Args:
        instance: Odoo instance configuration
        backup_dir: Directory containing dump.sql, filestore/, manifest.json
        output_dir: Directory where the ZIP file will be created
        
    Returns:
        Tuple of (success: bool, message: str, archive_path: Path)
    """
    logger = BackupLogger.get_logger()
    
    timestamp = datetime.utcnow().strftime('%Y%m%d_%H%M%S')
    archive_name = f"{instance.name}_{timestamp}.zip"
    archive_path = output_dir / archive_name
    
    logger.info(f"Creating backup archive: {archive_name}")
    
    try:
        _validate_backup_contents(backup_dir)
        file_count = _create_zip_archive(backup_dir, archive_path)
        
        size_mb = archive_path.stat().st_size / (1024 * 1024)
        message = f"Archive created: {archive_name} ({size_mb:.2f} MB, {file_count} files)"
        logger.info(message)
        
        return True, message, archive_path
        
    except ArchiveCreationError as e:
        logger.error(str(e))
        return False, str(e), archive_path
        
    except Exception as e:
        error_msg = f"Unexpected error creating archive: {str(e)}"
        logger.error(error_msg)
        return False, error_msg, archive_path


def _validate_backup_contents(backup_dir: Path) -> None:
    """
    Validate that all required backup components exist.
    
    Args:
        backup_dir: Path to the backup directory
        
    Raises:
        ArchiveCreationError: If validation fails
    """
    required_items = [
        ('dump.sql', False),
        ('filestore', True),
        ('manifest.json', False)
    ]
    
    for item_name, is_dir in required_items:
        item_path = backup_dir / item_name
        
        if not item_path.exists():
            raise ArchiveCreationError(f"Required backup component missing: {item_name}")
        
        if is_dir and not item_path.is_dir():
            raise ArchiveCreationError(f"Expected directory but found file: {item_name}")
        
        if not is_dir and not item_path.is_file():
            raise ArchiveCreationError(f"Expected file but found directory: {item_name}")


def _create_zip_archive(source_dir: Path, archive_path: Path) -> int:
    """
    Create a ZIP archive from the source directory.
    
    Args:
        source_dir: Source directory to archive
        archive_path: Path for the output ZIP file
        
    Returns:
        Number of files added to the archive
    """
    file_count = 0
    
    with zipfile.ZipFile(archive_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
        for item in source_dir.rglob('*'):
            if item.is_file():
                arcname = item.relative_to(source_dir)
                zipf.write(item, arcname)
                file_count += 1
    
    return file_count


def get_backup_filename_info(filename: str) -> Tuple[str, datetime]:
    """
    Parse backup filename to extract instance name and timestamp.
    
    Args:
        filename: Backup filename (e.g., "odoo18-production_20250115_020000.zip")
        
    Returns:
        Tuple of (instance_name, backup_datetime)
    """
    name_without_ext = filename.replace('.zip', '')
    parts = name_without_ext.rsplit('_', 2)
    
    if len(parts) >= 3:
        instance_name = parts[0]
        date_str = parts[1]
        time_str = parts[2]
        
        backup_datetime = datetime.strptime(f"{date_str}_{time_str}", '%Y%m%d_%H%M%S')
        return instance_name, backup_datetime
    
    raise ValueError(f"Invalid backup filename format: {filename}")
