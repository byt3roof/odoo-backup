"""
Manifest generator module.
Creates backup metadata in Odoo-compatible format.
"""

import json
import subprocess
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Tuple, Any

from ..utils import OdooInstance, BackupLogger


class ManifestGenerationError(Exception):
    """Raised when manifest generation fails."""
    pass


def generate_manifest(instance: OdooInstance, output_path: Path) -> Tuple[bool, str]:
    """
    Generate a manifest.json file compatible with Odoo backup format.
    
    Args:
        instance: Odoo instance configuration
        output_path: Path where manifest.json will be written
        
    Returns:
        Tuple of (success: bool, message: str)
    """
    logger = BackupLogger.get_logger()
    manifest_file = output_path / 'manifest.json'
    
    logger.info(f"Generating manifest for {instance.name}")
    
    try:
        manifest_data = _build_manifest_data(instance)
        _write_manifest_file(manifest_file, manifest_data)
        
        message = f"Manifest generated with {len(manifest_data.get('modules', []))} modules"
        logger.info(message)
        
        return True, message
        
    except ManifestGenerationError as e:
        logger.error(str(e))
        return False, str(e)
        
    except Exception as e:
        error_msg = f"Unexpected error generating manifest: {str(e)}"
        logger.error(error_msg)
        return False, error_msg


def _build_manifest_data(instance: OdooInstance) -> Dict[str, Any]:
    """
    Build the manifest data structure.
    
    Args:
        instance: Odoo instance configuration
        
    Returns:
        Dictionary containing manifest data
    """
    odoo_version = _get_odoo_version(instance)
    installed_modules = _get_installed_modules(instance)
    
    return {
        'odoo_dump': '1',
        'db_name': instance.db_name,
        'version': odoo_version,
        'version_info': _parse_version_info(odoo_version),
        'major_version': _extract_major_version(odoo_version),
        'pg_version': _get_postgres_version(instance),
        'modules': installed_modules,
        'backup_timestamp': datetime.utcnow().isoformat() + 'Z',
        'backup_tool': 'odoo-backup-system',
        'instance_name': instance.name
    }


def _get_odoo_version(instance: OdooInstance) -> str:
    """
    Get Odoo version from the database.
    
    Args:
        instance: Odoo instance configuration
        
    Returns:
        Odoo version string
    """
    query = "SELECT latest_version FROM ir_module_module WHERE name = 'base' LIMIT 1;"
    
    try:
        result = _execute_db_query(instance, query)
        return result.strip() if result else 'unknown'
    except Exception:
        return 'unknown'


def _get_installed_modules(instance: OdooInstance) -> List[str]:
    """
    Get list of installed Odoo modules.
    
    Args:
        instance: Odoo instance configuration
        
    Returns:
        List of installed module names
    """
    query = "SELECT name FROM ir_module_module WHERE state = 'installed' ORDER BY name;"
    
    try:
        result = _execute_db_query(instance, query)
        return [line.strip() for line in result.strip().split('\n') if line.strip()]
    except Exception:
        return []


def _get_postgres_version(instance: OdooInstance) -> str:
    """
    Get PostgreSQL version.
    
    Args:
        instance: Odoo instance configuration
        
    Returns:
        PostgreSQL version string
    """
    query = "SELECT version();"
    
    try:
        result = _execute_db_query(instance, query)
        return result.strip().split()[1] if result else 'unknown'
    except Exception:
        return 'unknown'


def _execute_db_query(instance: OdooInstance, query: str) -> str:
    """
    Execute a SQL query in the Docker container.
    
    Args:
        instance: Odoo instance configuration
        query: SQL query to execute
        
    Returns:
        Query result as string
    """
    command = [
        'docker', 'exec', instance.db_container,
        'psql', '-U', instance.db_user, '-d', instance.db_name,
        '-t', '-c', query
    ]
    
    result = subprocess.run(
        command,
        capture_output=True,
        text=True,
        timeout=30
    )
    
    if result.returncode != 0:
        raise ManifestGenerationError(f"Query failed: {result.stderr}")
    
    return result.stdout


def _parse_version_info(version: str) -> List:
    """Parse version string into version info list."""
    try:
        parts = version.split('.')
        major = int(parts[0]) if len(parts) > 0 else 0
        minor = int(parts[1]) if len(parts) > 1 else 0
        patch = int(parts[2].split('-')[0]) if len(parts) > 2 else 0
        return [major, minor, patch, 'final', 0]
    except (ValueError, IndexError):
        return [0, 0, 0, 'final', 0]


def _extract_major_version(version: str) -> str:
    """Extract major version from version string."""
    try:
        return version.split('.')[0] + '.0'
    except (ValueError, IndexError):
        return 'unknown'


def _write_manifest_file(manifest_file: Path, data: Dict[str, Any]) -> None:
    """Write manifest data to JSON file."""
    with open(manifest_file, 'w') as f:
        json.dump(data, f, indent=2)
