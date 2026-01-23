# Odoo Backup System

Automated backup solution for Odoo instances running in Docker, with Cloudflare R2 storage and Discord/Email notifications.

## Features

- **Full Backups**: Creates complete backups including database dump, filestore, and manifest
- **Odoo-Compatible Format**: Backup format matches Odoo's native `/web/database/backup` endpoint
- **Cloudflare R2 Storage**: Secure, cost-effective object storage with S3-compatible API
- **Automatic Retention**: Configurable daily and weekly retention policies
- **Multi-Instance Support**: Backup multiple Odoo instances from a single configuration
- **Failure Alerts**: Critical Discord notifications for backup failures
- **Success Reports**: Optional email summaries for successful backups
- **Local Cleanup**: Automatic cleanup of local files after upload

## Project Structure

```
odoo-backup-system/
├── requirements.txt        # Python dependencies
├── .env.example           # Configuration template
├── src/
│   ├──── main.py            # Main entrypoint
│   ├────controller.py
│   ├────cli.py
│   ├────__init__.py
│   ├── backup/            # Backup creation modules
│   │   ├── database_dump.py
│   │   ├── filestore_copy.py
│   │   ├── manifest_generator.py
│   │   ├── archive_creator.py
│   │   └── orchestrator.py
│   ├── storage/           # Storage and retention modules
│   │   ├── r2_uploader.py
│   │   ├── retention_manager.py
│   │   └── local_cleanup.py
│   ├── notification/      # Notification modules
│   │   ├── discord_notifier.py
│   │   └── email_notifier.py
│   └── utils/             # Configuration and logging
│       ├── config_loader.py
│       └── logger.py
└── scripts/
    ├── install.sh         # Installation script
    ├── restore.py         # Backup restoration script
    └── test_system.py     # System test script
```

## Prerequisites

- Python 3.10+
- Docker odoo instances with PostgreSQL containers
- Cloudflare R2 bucket
- Discord webhook URL (for alerts)

## Installation

### 1. Clone the Repository

```bash
git clone https://github.com/your-org/odoo-backup-system.git
cd odoo-backup-system
```

### 2. Run the Installation Script

```bash
sudo bash scripts/install.sh
```

This will:
- Copy files to `/opt/odoo-backup-system`
- Install Python dependencies
- Create the `.env` configuration file
- Set up a daily cron job at 02:00 AM

### 3. Configure the System

Edit the configuration file:

```bash
sudo nano /opt/odoo-backup-system/.env
```

## Configuration

### Odoo Instances

Configure your Odoo instances as a JSON array:

```bash
ODOO_INSTANCES='[
  {
    "name": "odoo18-production",
    "db_container": "odoo18-db-1",
    "db_name": "odoo18_prod",
    "db_user": "odoo",
    "db_password": "your_password",
    "filestore_path": "/var/lib/docker/volumes/odoo18_filestore/_data"
  },
  {
    "name": "odoo19-staging",
    "db_container": "odoo19-db-1",
    "db_name": "odoo19_staging",
    "db_user": "odoo",
    "db_password": "your_password",
    "filestore_path": "/var/lib/docker/volumes/odoo19_filestore/_data"
  }
]'
```

### Cloudflare R2

Get your R2 credentials from the Cloudflare dashboard:

```bash
R2_ACCOUNT_ID=your_account_id
R2_ACCESS_KEY_ID=your_access_key
R2_SECRET_ACCESS_KEY=your_secret_key
R2_BUCKET_NAME=odoo-backups
```

### Discord Notifications

Create a Discord webhook and configure it:

```bash
DISCORD_WEBHOOK_URL=https://discord.com/api/webhooks/...
```

### Email Notifications (Optional)

```bash
SMTP_ENABLED=true
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=your_email@gmail.com
SMTP_PASSWORD=your_app_password
SMTP_FROM=your_email@gmail.com
SMTP_TO=team@yourcompany.com
```

### Retention Policy

```bash
RETENTION_DAILY_DAYS=7    # Keep daily backups for 7 days
RETENTION_WEEKLY_WEEKS=4  # Keep Sunday backups for 4 weeks
```

## Usage

This project uses a Python virtual environment to isolate dependencies.  
You have **two ways** to run the system:

---

      ### Option 1 (Recommended): Activate the virtual environment

Run this **once per terminal session**:

```bash
source /opt/odoo-backup-system/venv/bin/activate
```
## After that, you can execute commands normally:

```bash
python3 -m src.main
python3 -m src.main --dry-run
python3 -m scripts.test_system
```

        ### Option 2: Run without activating venv
## If you don’t activate the environment, you must always use the full path:

        ### Commands:
### Run a Full Backup

```bash
python3 -m src.main
```

### Backup a Specific Instance

```bash
python3 -m src.main --instance odoo18-production
```

### Dry Run (No Changes)

```bash
python3 -m src.main --dry-run
```

### Apply Retention Policy Only

```bash
python3 -m src.main --retention-only
```

### Test the System

```bash
python3 -m scripts.test_system
```

## Backup Format

Each backup is a ZIP file containing:

```
backup.zip
├── dump.sql          # Complete PostgreSQL dump
├── filestore/        # All attachments and files
│   └── ...
└── manifest.json     # Backup metadata
```

### Manifest Example

```json
{
  "odoo_dump": "1",
  "db_name": "odoo18_prod",
  "version": "18.0.20250101",
  "version_info": [18, 0, 20250101, "final", 0],
  "major_version": "18.0",
  "pg_version": "15.4",
  "modules": ["base", "sale", "purchase", ...],
  "backup_timestamp": "2025-01-15T02:00:00Z",
  "backup_tool": "odoo-backup-system",
  "instance_name": "odoo18-production"
}
```

## Restoring a Backup

### Validate a Backup

```bash
python3 -m scripts.restore backup.zip --validate-only
```

### Restore to an Instance

```bash
python3 -m scripts.restore backup.zip \
  --db-container odoo18-db-1 \
  --db-name odoo18_restored \
  --db-user odoo \
  --filestore-path /var/lib/docker/volumes/odoo18_filestore/_data
```

## Cron Schedule

The default cron job runs at 02:00 AM daily:

```bash
0 2 * * * cd /opt/odoo-backup-system && /usr/bin/python3 main.py >> /var/log/odoo_backup.log 2>&1
```

To modify the schedule:

```bash
crontab -e
```

## Monitoring

### Log File

```bash
tail -f /var/log/odoo_backup.log
```

### Discord Alerts

Failure alerts include:
- Instance name
- Error message
- Steps completed before failure
- Timestamp

### R2 Storage

View backups in your Cloudflare R2 dashboard or use:

```bash
# List backups (requires aws cli configured for R2)
aws s3 ls s3://odoo-backups/ --endpoint-url https://ACCOUNT_ID.r2.cloudflarestorage.com
```

## Troubleshooting

### Common Issues

**Docker connection failed**
- Ensure Docker is running: `systemctl status docker`
- Check container names: `docker ps`

**Database dump failed**
- Verify container name matches configuration
- Check database credentials
- Ensure pg_dump is available in the container

**R2 upload failed**
- Verify R2 credentials
- Check bucket exists and is accessible
- Ensure network connectivity to Cloudflare

**Filestore not found**
- Verify the filestore path exists
- Check permissions on the directory

### Debug Mode

Run with debug logging:

```bash
LOG_LEVEL=DEBUG python3 main.py
```

## Security Recommendations

1. **Environment Variables**: Never commit `.env` to version control
2. **File Permissions**: Restrict access to configuration files
3. **R2 API Keys**: Use minimal required permissions
4. **Discord Webhook**: Keep webhook URL secret
5. **Database Passwords**: Use strong, unique passwords

## License

MIT License - See LICENSE file for details.
