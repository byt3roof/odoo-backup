"""
Database dump module.
Handles PostgreSQL database dumps from Docker containers.
"""

import subprocess
from pathlib import Path
from typing import Tuple

from ..utils import OdooInstance, BackupLogger


class DatabaseDumpError(Exception):
    """Raised when database dump fails."""
    pass


def dump_database(instance: OdooInstance, output_path: Path) -> Tuple[bool, str]:
    """
    Create a PostgreSQL dump from a Docker container.
    
    Args:
        instance: Odoo instance configuration
        output_path: Path where dump.sql will be written
        
    Returns:
        Tuple of (success: bool, message: str)
    """
    logger = BackupLogger.get_logger()
    dump_file = output_path / 'dump.sql'
    
    logger.info(f"Starting database dump for {instance.name}")
    logger.debug(f"Container: {instance.db_container}, Database: {instance.db_name}")
    
    try:
        command = _build_pg_dump_command(instance)
        result = _execute_pg_dump(command, dump_file)
        
        if not _validate_dump_file(dump_file):
            raise DatabaseDumpError("Dump file is empty or too small")
        
        size_mb = dump_file.stat().st_size / (1024 * 1024)
        message = f"Database dump completed: {size_mb:.2f} MB"
        logger.info(message)
        
        return True, message
        
    except subprocess.CalledProcessError as e:
        error_msg = f"pg_dump failed with exit code {e.returncode}: {e.stderr}"
        logger.error(error_msg)
        return False, error_msg
        
    except DatabaseDumpError as e:
        logger.error(str(e))
        return False, str(e)
        
    except Exception as e:
        error_msg = f"Unexpected error during database dump: {str(e)}"
        logger.error(error_msg)
        return False, error_msg


def _build_pg_dump_command(instance: OdooInstance) -> list:
    """
    Build the pg_dump command for Docker execution.
    
    Args:
        instance: Odoo instance configuration
        
    Returns:
        List of command arguments
    """
    return [
        'docker', 'exec', instance.db_container,
        'pg_dump',
        '-U', instance.db_user,
        '-d', instance.db_name,
        '--no-owner',
        '--no-acl',
        '-F', 'p'
    ]


def _execute_pg_dump(command: list, output_file: Path) -> subprocess.CompletedProcess:
    """
    Execute pg_dump command and write output to file.
    
    Args:
        command: Command arguments list
        output_file: Path to write the dump
        
    Returns:
        CompletedProcess instance
        
    Raises:
        subprocess.CalledProcessError: If command fails
    """
    env = {'PGPASSWORD': ''}
    
    with open(output_file, 'w') as f:
        result = subprocess.run(
            command,
            stdout=f,
            stderr=subprocess.PIPE,
            text=True,
            check=True,
            timeout=3600
        )
    
    return result


def _validate_dump_file(dump_file: Path) -> bool:
    """
    Validate that the dump file exists and has reasonable content.
    
    Args:
        dump_file: Path to the dump file
        
    Returns:
        True if valid, False otherwise
    """
    if not dump_file.exists():
        return False
    
    size = dump_file.stat().st_size
    if size < 1000:
        return False
    
    with open(dump_file, 'r') as f:
        header = f.read(1000)
        return 'PostgreSQL' in header or 'pg_dump' in header
