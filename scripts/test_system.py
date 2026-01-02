#!/usr/bin/env python3
"""
Test runner for the Odoo Backup System.
Validates configuration and performs connectivity tests.
"""

import sys
import subprocess
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))


def test_configuration() -> bool:
    """Test that configuration loads correctly."""
    print("Testing configuration...")
    
    try:
        from src.utils import load_config_from_env, ConfigurationError
        
        (
            instances,
            r2_config,
            retention_policy,
            discord_config,
            smtp_config,
            backup_config
        ) = load_config_from_env()
        
        print(f"  - Loaded {len(instances)} Odoo instance(s)")
        for instance in instances:
            print(f"    * {instance.name}: {instance.db_name}")
        
        print(f"  - R2 bucket: {r2_config.bucket_name}")
        print(f"  - Retention: {retention_policy.daily_days} daily, {retention_policy.weekly_weeks} weekly")
        print(f"  - Discord webhook: {'Configured' if discord_config.webhook_url else 'Not configured'}")
        print(f"  - Email: {'Enabled' if smtp_config.enabled else 'Disabled'}")
        
        return True
        
    except Exception as e:
        print(f"  ERROR: {e}")
        return False


def test_docker_connection() -> bool:
    """Test Docker connectivity."""
    print("Testing Docker connection...")
    
    try:
        result = subprocess.run(
            ['docker', 'ps', '--format', '{{.Names}}'],
            capture_output=True,
            text=True,
            timeout=10
        )
        
        if result.returncode != 0:
            print(f"  ERROR: Docker command failed: {result.stderr}")
            return False
        
        containers = [c for c in result.stdout.strip().split('\n') if c]
        print(f"  - Found {len(containers)} running container(s)")
        
        return True
        
    except Exception as e:
        print(f"  ERROR: {e}")
        return False


def test_r2_connection() -> bool:
    """Test R2 connectivity."""
    print("Testing R2 connection...")
    
    try:
        from src.utils import load_config_from_env
        from src.storage import R2Uploader
        
        _, r2_config, _, _, _, _ = load_config_from_env()
        uploader = R2Uploader(r2_config)
        
        uploader.client.head_bucket(Bucket=r2_config.bucket_name)
        print(f"  - Successfully connected to bucket: {r2_config.bucket_name}")
        
        return True
        
    except Exception as e:
        print(f"  ERROR: {e}")
        return False


def test_discord_webhook() -> bool:
    """Test Discord webhook connectivity."""
    print("Testing Discord webhook...")
    
    try:
        from src.utils import load_config_from_env
        from src.notification import DiscordNotifier
        
        _, _, _, discord_config, _, _ = load_config_from_env()
        
        if not discord_config.webhook_url:
            print("  - SKIPPED: No webhook configured")
            return True
        
        notifier = DiscordNotifier(discord_config)
        
        print("  - Webhook URL is configured")
        print("  - (Skipping actual send to avoid spam)")
        
        return True
        
    except Exception as e:
        print(f"  ERROR: {e}")
        return False


def test_database_connectivity() -> bool:
    """Test database connectivity for configured instances."""
    print("Testing database connectivity...")
    
    try:
        from src.utils import load_config_from_env
        
        instances, _, _, _, _, _ = load_config_from_env()
        
        all_ok = True
        for instance in instances:
            print(f"  - Testing {instance.name}...")
            
            result = subprocess.run(
                [
                    'docker', 'exec', instance.db_container,
                    'psql', '-U', instance.db_user, '-d', instance.db_name,
                    '-c', 'SELECT 1;'
                ],
                capture_output=True,
                text=True,
                timeout=30
            )
            
            if result.returncode == 0:
                print(f"    OK: Connected to {instance.db_name}")
            else:
                print(f"    ERROR: {result.stderr.strip()}")
                all_ok = False
        
        return all_ok
        
    except Exception as e:
        print(f"  ERROR: {e}")
        return False


def test_filestore_access() -> bool:
    """Test filestore path accessibility."""
    print("Testing filestore access...")
    
    try:
        from src.utils import load_config_from_env
        
        instances, _, _, _, _, _ = load_config_from_env()
        
        all_ok = True
        for instance in instances:
            path = Path(instance.filestore_path)
            
            if path.exists() and path.is_dir():
                file_count = sum(1 for _ in path.rglob('*') if _.is_file())
                print(f"  - {instance.name}: OK ({file_count} files)")
            else:
                print(f"  - {instance.name}: ERROR - Path not accessible: {path}")
                all_ok = False
        
        return all_ok
        
    except Exception as e:
        print(f"  ERROR: {e}")
        return False


def run_all_tests() -> int:
    """Run all tests and return exit code."""
    print("=" * 50)
    print("Odoo Backup System - Test Suite")
    print("=" * 50)
    print()
    
    tests = [
        ("Configuration", test_configuration),
        ("Docker Connection", test_docker_connection),
        ("Database Connectivity", test_database_connectivity),
        ("Filestore Access", test_filestore_access),
        ("R2 Connection", test_r2_connection),
        ("Discord Webhook", test_discord_webhook),
    ]
    
    results = []
    for name, test_func in tests:
        try:
            result = test_func()
        except Exception as e:
            print(f"  EXCEPTION: {e}")
            result = False
        
        results.append((name, result))
        print()
    
    print("=" * 50)
    print("Test Results Summary")
    print("=" * 50)
    
    passed = 0
    failed = 0
    
    for name, result in results:
        status = "PASS" if result else "FAIL"
        print(f"  {name}: {status}")
        if result:
            passed += 1
        else:
            failed += 1
    
    print()
    print(f"Total: {passed} passed, {failed} failed")
    
    return 0 if failed == 0 else 1


if __name__ == '__main__':
    sys.exit(run_all_tests())
