"""
Configuration loader module.
Handles loading and validation of environment variables.
"""

import os
import json
from dataclasses import dataclass
from typing import List, Optional
from dotenv import load_dotenv


@dataclass
class OdooInstance:
    """Represents a single Odoo instance configuration."""
    name: str
    db_container: str
    db_name: str
    db_user: str
    db_password: str
    filestore_path: str


@dataclass
class R2Config:
    """Cloudflare R2 storage configuration."""
    account_id: str
    access_key_id: str
    secret_access_key: str
    bucket_name: str
    endpoint_url: str


@dataclass
class RetentionPolicy:
    """Backup retention policy configuration."""
    daily_days: int
    weekly_weeks: int


@dataclass
class DiscordConfig:
    """Discord notification configuration."""
    webhook_url: str


@dataclass
class SmtpConfig:
    """SMTP email configuration."""
    enabled: bool
    host: str
    port: int
    user: str
    password: str
    from_addr: str
    to_addr: str


@dataclass
class BackupConfig:
    """General backup settings."""
    temp_dir: str
    log_file: str
    log_level: str


class ConfigurationError(Exception):
    """Raised when configuration is invalid or missing."""
    pass


def load_config_from_env(env_path: Optional[str] = None):
    """
    Load configuration from environment variables.
    
    Args:
        env_path: Optional path to .env file
        
    Returns:
        Tuple of configuration objects
        
    Raises:
        ConfigurationError: If required configuration is missing
    """
    if env_path:
        load_dotenv(env_path)
    else:
        load_dotenv()
    
    return (
        _load_odoo_instances(),
        _load_r2_config(),
        _load_retention_policy(),
        _load_discord_config(),
        _load_smtp_config(),
        _load_backup_config()
    )


def _load_odoo_instances() -> List[OdooInstance]:
    """Parse Odoo instances from environment."""
    instances_json = os.getenv('ODOO_INSTANCES')
    if not instances_json:
        raise ConfigurationError("ODOO_INSTANCES environment variable is required")
    
    try:
        instances_data = json.loads(instances_json)
    except json.JSONDecodeError as e:
        raise ConfigurationError(f"Invalid JSON in ODOO_INSTANCES: {e}")
    
    instances = []
    for idx, instance_data in enumerate(instances_data):
        required_fields = ['name', 'db_container', 'db_name', 'db_user', 'db_password', 'filestore_path']
        missing = [f for f in required_fields if f not in instance_data]
        if missing:
            raise ConfigurationError(f"Instance {idx}: missing required fields: {missing}")
        
        instances.append(OdooInstance(**{f: instance_data[f] for f in required_fields}))
    
    return instances


def _load_r2_config() -> R2Config:
    """Load Cloudflare R2 configuration."""
    required = ['R2_ACCOUNT_ID', 'R2_ACCESS_KEY_ID', 'R2_SECRET_ACCESS_KEY', 'R2_BUCKET_NAME']
    missing = [var for var in required if not os.getenv(var)]
    
    if missing:
        raise ConfigurationError(f"Missing required R2 configuration: {missing}")
    
    account_id = os.getenv('R2_ACCOUNT_ID')
    endpoint = os.getenv('R2_ENDPOINT_URL', f"https://{account_id}.r2.cloudflarestorage.com")
    
    return R2Config(
        account_id=account_id,
        access_key_id=os.getenv('R2_ACCESS_KEY_ID'),
        secret_access_key=os.getenv('R2_SECRET_ACCESS_KEY'),
        bucket_name=os.getenv('R2_BUCKET_NAME'),
        endpoint_url=endpoint
    )


def _load_retention_policy() -> RetentionPolicy:
    """Load retention policy configuration."""
    return RetentionPolicy(
        daily_days=int(os.getenv('RETENTION_DAILY_DAYS', '7')),
        weekly_weeks=int(os.getenv('RETENTION_WEEKLY_WEEKS', '4'))
    )


def _load_discord_config() -> DiscordConfig:
    """Load Discord notification configuration."""
    webhook_url = os.getenv('DISCORD_WEBHOOK_URL', '')
    if not webhook_url:
        raise ConfigurationError("DISCORD_WEBHOOK_URL is required for failure alerts")
    
    return DiscordConfig(webhook_url=webhook_url)


def _load_smtp_config() -> SmtpConfig:
    """Load SMTP email configuration."""
    return SmtpConfig(
        enabled=os.getenv('SMTP_ENABLED', 'false').lower() == 'true',
        host=os.getenv('SMTP_HOST', 'smtp.gmail.com'),
        port=int(os.getenv('SMTP_PORT', '587')),
        user=os.getenv('SMTP_USER', ''),
        password=os.getenv('SMTP_PASSWORD', ''),
        from_addr=os.getenv('SMTP_FROM', ''),
        to_addr=os.getenv('SMTP_TO', '')
    )


def _load_backup_config() -> BackupConfig:
    """Load general backup settings."""
    return BackupConfig(
        temp_dir=os.getenv('BACKUP_TEMP_DIR', '/tmp/odoo_backups'),
        log_file=os.getenv('LOG_FILE', '/var/log/odoo_backup.log'),
        log_level=os.getenv('LOG_LEVEL', 'INFO')
    )
