"""
Filestore copy module.
Handles copying Odoo filestore directory.
"""

import shutil
from pathlib import Path
from typing import Tuple

from ..utils import OdooInstance, BackupLogger


class FilestoreCopyError(Exception):
    """Raised when filestore copy fails."""
    pass


def copy_filestore(instance: OdooInstance, output_path: Path) -> Tuple[bool, str]:
    """
    Copy the Odoo filestore directory to the backup location.
    
    Args:
        instance: Odoo instance configuration
        output_path: Path where filestore will be copied
        
    Returns:
        Tuple of (success: bool, message: str)
    """
    logger = BackupLogger.get_logger()
    source_path = Path(instance.filestore_path)
    dest_path = output_path / 'filestore'
    
    logger.info(f"Starting filestore copy for {instance.name}")
    logger.debug(f"Source: {source_path}, Destination: {dest_path}")
    
    try:
        _validate_source_filestore(source_path)
        file_count, total_size = _copy_filestore_directory(source_path, dest_path)
        
        size_mb = total_size / (1024 * 1024)
        message = f"Filestore copied: {file_count} files, {size_mb:.2f} MB"
        logger.info(message)
        
        return True, message
        
    except FilestoreCopyError as e:
        logger.error(str(e))
        return False, str(e)
        
    except Exception as e:
        error_msg = f"Unexpected error during filestore copy: {str(e)}"
        logger.error(error_msg)
        return False, error_msg


def _validate_source_filestore(source_path: Path) -> None:
    """
    Validate that the source filestore exists and is accessible.
    
    Args:
        source_path: Path to the filestore
        
    Raises:
        FilestoreCopyError: If validation fails
    """
    if not source_path.exists():
        raise FilestoreCopyError(f"Filestore path does not exist: {source_path}")
    
    if not source_path.is_dir():
        raise FilestoreCopyError(f"Filestore path is not a directory: {source_path}")


def _copy_filestore_directory(source: Path, dest: Path) -> Tuple[int, int]:
    """
    Copy the filestore directory recursively.
    
    Args:
        source: Source directory path
        dest: Destination directory path
        
    Returns:
        Tuple of (file_count, total_size_bytes)
    """
    if dest.exists():
        shutil.rmtree(dest)
    
    shutil.copytree(source, dest, dirs_exist_ok=True)
    
    return _calculate_directory_stats(dest)


def _calculate_directory_stats(directory: Path) -> Tuple[int, int]:
    """
    Calculate statistics for a directory.
    
    Args:
        directory: Path to the directory
        
    Returns:
        Tuple of (file_count, total_size_bytes)
    """
    file_count = 0
    total_size = 0
    
    for item in directory.rglob('*'):
        if item.is_file():
            file_count += 1
            total_size += item.stat().st_size
    
    return file_count, total_size
