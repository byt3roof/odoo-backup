#!/bin/bash
# ===========================================
# Odoo Backup System - Installation Script
# ===========================================

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"
INSTALL_DIR="/opt/odoo-backup-system"
SERVICE_USER="root"

echo "Installing Odoo Backup System..."

# Create installation directory and copy files
echo "Creating installation directory..."
mkdir -p "$INSTALL_DIR"

echo "Copying files to $INSTALL_DIR..."
cp -r "$PROJECT_DIR"/. "$INSTALL_DIR/"

# Install Python dependencies
echo "Installing Python dependencies..."
pip3 install -r "$INSTALL_DIR/requirements.txt" --break-system-packages

# Create log directory
echo "Creating log directory..."
mkdir -p /var/log
touch /var/log/odoo_backup.log
chmod 644 /var/log/odoo_backup.log

# Create temp directory
echo "Creating temp directory..."
mkdir -p /tmp/odoo_backups

# Setup environment file
if [ ! -f "$INSTALL_DIR/.env" ]; then
    echo "Creating .env file from template..."
    cp "$INSTALL_DIR/.env.example" "$INSTALL_DIR/.env"
    echo ""
    echo "IMPORTANT: Edit $INSTALL_DIR/.env with your configuration!"
    echo ""
fi

# Setup cron job
echo "Setting up cron job..."
CRON_CMD="0 2 * * * cd $INSTALL_DIR && /usr/bin/python3 main.py >> /var/log/odoo_backup.log 2>&1"

# Check if cron job already exists
if ! crontab -l 2>/dev/null | grep -q "odoo-backup-system"; then
    (crontab -l 2>/dev/null || true; echo "$CRON_CMD") | crontab -
    echo "Cron job installed to run at 02:00 AM daily"
else
    echo "Cron job already exists"
fi

echo ""
echo "===========================================
Installation Complete!
===========================================

Next steps:
1. Edit the configuration file:
   nano $INSTALL_DIR/.env

2. Test the backup manually:
   cd $INSTALL_DIR
   python3 main.py --dry-run

3. Run a real backup test:
   python3 main.py --instance <your-instance-name>

4. Verify the cron job:
   crontab -l

Log file location: /var/log/odoo_backup.log
"