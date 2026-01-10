#!/usr/bin/env python3
"""
Odoo Backup System - Main Entry Point

Usage:
    python main.py                  # Run full backup
    python main.py --instance NAME  # Backup specific instance
    python main.py --dry-run        # Preview without changes
    python main.py --retention-only # Only apply retention policy
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from src import BackupController, parse_arguments
from src.utils import ConfigurationError


def main() -> int:
    """Main entry point."""
    args = parse_arguments()
    
    try:
        controller = BackupController(args.env_file)
        
        if args.retention_only:
            controller.run_retention_only()
        else:
            results = controller.run_backup(
                instance_filter=args.instance,
                dry_run=args.dry_run
            )
            
            failures = sum(1 for r in results if not r.success)
            if failures > 0:
                return 1
        
        return 0
        
    except ConfigurationError as e:
        print(f"Configuration error: {e}", file=sys.stderr)
        return 2
        
    except Exception as e:
        print(f"Unexpected error: {e}", file=sys.stderr)
        return 3


if __name__ == '__main__':
    sys.exit(main())
