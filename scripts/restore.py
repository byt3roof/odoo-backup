#!/usr/bin/env python3
"""
Odoo Backup Restore Script

This script restores an Odoo backup created by the backup system.
It can be used to verify backups or restore to a different environment.

Usage:
    python restore.py backup.zip --db-container <container> --db-name <name> --db-user <user>
    python restore.py backup.zip --validate-only
"""

import sys
import argparse
import subprocess
import zipfile
import json
import shutil
import tempfile
from pathlib import Path


def validate_backup(backup_path: Path) -> dict:
    """
    Validate a backup file and return its manifest.
    
    Args:
        backup_path: Path to the backup ZIP file
        
    Returns:
        Manifest dictionary
        
    Raises:
        ValueError: If backup is invalid
    """
    print(f"Validating backup: {backup_path}")
    
    if not backup_path.exists():
        raise ValueError(f"Backup file not found: {backup_path}")
    
    if not zipfile.is_zipfile(backup_path):
        raise ValueError("File is not a valid ZIP archive")
    
    with zipfile.ZipFile(backup_path, 'r') as zf:
        names = zf.namelist()
        
        if 'dump.sql' not in names:
            raise ValueError("Backup missing dump.sql")
        
        has_filestore = any(n.startswith('filestore/') for n in names)
        if not has_filestore:
            raise ValueError("Backup missing filestore directory")
        
        if 'manifest.json' not in names:
            raise ValueError("Backup missing manifest.json")
        
        manifest_data = zf.read('manifest.json')
        manifest = json.loads(manifest_data)
        
        dump_info = zf.getinfo('dump.sql')
        filestore_count = sum(1 for n in names if n.startswith('filestore/'))
        
        print(f"  - Database dump: {dump_info.file_size / (1024*1024):.2f} MB")
        print(f"  - Filestore files: {filestore_count}")
        print(f"  - Odoo version: {manifest.get('version', 'unknown')}")
        print(f"  - Database: {manifest.get('db_name', 'unknown')}")
        print(f"  - Modules: {len(manifest.get('modules', []))}")
        print(f"  - Backup time: {manifest.get('backup_timestamp', 'unknown')}")
        
        return manifest


def restore_backup(backup_path: Path, db_container: str, db_name: str,
                   db_user: str, db_password: str, filestore_path: str) -> bool:
    """
    Restore a backup to an Odoo instance.
    
    Args:
        backup_path: Path to the backup ZIP file
        db_container: Docker container name for PostgreSQL
        db_name: Target database name
        db_user: Database user
        db_password: Database password
        filestore_path: Path to restore filestore
        
    Returns:
        True if successful
    """
    print(f"Restoring backup to {db_name}...")
    
    manifest = validate_backup(backup_path)
    
    with tempfile.TemporaryDirectory() as temp_dir:
        temp_path = Path(temp_dir)
        
        print("Extracting backup...")
        with zipfile.ZipFile(backup_path, 'r') as zf:
            zf.extractall(temp_path)
        
        print("Dropping existing database (if exists)...")
        drop_cmd = [
            'docker', 'exec', db_container,
            'psql', '-U', db_user, '-d', 'postgres',
            '-c', f"DROP DATABASE IF EXISTS {db_name};"
        ]
        subprocess.run(drop_cmd, capture_output=True)
        
        print("Creating database...")
        create_cmd = [
            'docker', 'exec', db_container,
            'psql', '-U', db_user, '-d', 'postgres',
            '-c', f"CREATE DATABASE {db_name} OWNER {db_user};"
        ]
        result = subprocess.run(create_cmd, capture_output=True, text=True)
        if result.returncode != 0:
            raise RuntimeError(f"Failed to create database: {result.stderr}")
        
        print("Restoring database dump...")
        dump_file = temp_path / 'dump.sql'
        
        copy_cmd = ['docker', 'cp', str(dump_file), f'{db_container}:/tmp/dump.sql']
        subprocess.run(copy_cmd, check=True)
        
        restore_cmd = [
            'docker', 'exec', db_container,
            'psql', '-U', db_user, '-d', db_name, '-f', '/tmp/dump.sql'
        ]
        result = subprocess.run(restore_cmd, capture_output=True, text=True)
        if result.returncode != 0:
            print(f"Warning during restore: {result.stderr}")
        
        cleanup_cmd = ['docker', 'exec', db_container, 'rm', '/tmp/dump.sql']
        subprocess.run(cleanup_cmd, capture_output=True)
        
        print("Restoring filestore...")
        source_filestore = temp_path / 'filestore'
        dest_filestore = Path(filestore_path)
        
        if dest_filestore.exists():
            print("  Backing up existing filestore...")
            backup_dest = dest_filestore.parent / f"{dest_filestore.name}.bak"
            if backup_dest.exists():
                shutil.rmtree(backup_dest)
            shutil.move(str(dest_filestore), str(backup_dest))
        
        shutil.copytree(source_filestore, dest_filestore)
        
        print("Restore completed successfully!")
        print(f"  - Database: {db_name}")
        print(f"  - Filestore: {filestore_path}")
        
        return True


def parse_arguments() -> argparse.Namespace:
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(
        description='Restore an Odoo backup'
    )
    
    parser.add_argument(
        'backup_file',
        type=str,
        help='Path to the backup ZIP file'
    )
    
    parser.add_argument(
        '--validate-only',
        action='store_true',
        help='Only validate the backup, do not restore'
    )
    
    parser.add_argument(
        '--db-container',
        type=str,
        help='Docker container name for PostgreSQL'
    )
    
    parser.add_argument(
        '--db-name',
        type=str,
        help='Target database name'
    )
    
    parser.add_argument(
        '--db-user',
        type=str,
        default='odoo',
        help='Database user (default: odoo)'
    )
    
    parser.add_argument(
        '--db-password',
        type=str,
        default='',
        help='Database password'
    )
    
    parser.add_argument(
        '--filestore-path',
        type=str,
        help='Path to restore filestore'
    )
    
    return parser.parse_args()


def main() -> int:
    """Main entry point."""
    args = parse_arguments()
    backup_path = Path(args.backup_file)
    
    try:
        if args.validate_only:
            validate_backup(backup_path)
            print("\nBackup validation successful!")
            return 0
        
        required = ['db_container', 'db_name', 'filestore_path']
        missing = [r for r in required if not getattr(args, r.replace('-', '_'))]
        if missing:
            print(f"Error: Missing required arguments: {', '.join(missing)}")
            print("Use --validate-only to just check the backup file")
            return 1
        
        restore_backup(
            backup_path,
            args.db_container,
            args.db_name,
            args.db_user,
            args.db_password,
            args.filestore_path
        )
        
        return 0
        
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
