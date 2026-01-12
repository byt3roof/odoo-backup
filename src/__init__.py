"""Odoo Backup System - Automated backup to Cloudflare R2."""

from .controller import BackupController
from .cli import parse_arguments

__version__ = '1.0.0'

__all__ = [
    'BackupController',
    'parse_arguments',
    '__version__'
]
