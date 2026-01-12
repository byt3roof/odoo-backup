"""
Argument parser module.
Handles command line argument parsing.
"""

import argparse


def parse_arguments() -> argparse.Namespace:
    """
    Parse command line arguments.
    
    Returns:
        Parsed arguments namespace
    """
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
