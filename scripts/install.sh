#!/bin/bash
# ===========================================
# Odoo Backup System - Installation Script
# (Safe version with venv)
# ===========================================

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"
INSTALL_DIR="/opt/odoo-backup-system"
PYTHON="/home/linuxbrew/.linuxbrew/bin/python3"

# Detectar el usuario real (incluso si se ejecuta con sudo)
if [ -n "$SUDO_USER" ]; then
    SERVICE_USER="$SUDO_USER"
else
    SERVICE_USER="$(whoami)"
fi

echo "Installing Odoo Backup System..."
echo "Installation user: $SERVICE_USER"

# Ensure root
if [ "$EUID" -ne 0 ]; then
  echo "Please run as root or with sudo"
  exit 1
fi

# Create installation directory
echo "Creating installation directory..."
mkdir -p "$INSTALL_DIR"

echo "Copying files..."
cp -r "$PROJECT_DIR"/. "$INSTALL_DIR/"

# Create virtualenv
echo "Creating virtual environment..."
$PYTHON -m venv "$INSTALL_DIR/venv"

# Fix permissions (including venv)
echo "Setting ownership..."
chown -R $SERVICE_USER:$SERVICE_USER "$INSTALL_DIR"

# Activate venv & install deps
echo "Installing Python dependencies..."
sudo -u $SERVICE_USER bash <<EOF
source "$INSTALL_DIR/venv/bin/activate"
pip install --upgrade pip
pip install -r "$INSTALL_DIR/requirements.txt"
EOF

# Create log file
echo "Setting up logs..."
touch /var/log/odoo_backup.log
chmod 644 /var/log/odoo_backup.log

# Create temp dir
echo "Creating temp directory..."
mkdir -p /tmp/odoo_backups
chmod 777 /tmp/odoo_backups

# Setup .env
if [ ! -f "$INSTALL_DIR/.env" ]; then
    echo "Creating .env file..."
    cp "$INSTALL_DIR/.env.example" "$INSTALL_DIR/.env"
    chown $SERVICE_USER:$SERVICE_USER "$INSTALL_DIR/.env"

    echo ""
    echo "IMPORTANT:"
    echo "Edit config file:"
    echo "nano $INSTALL_DIR/.env"
    echo ""
fi

# Setup cron job
echo "Setting up cron job..."
CRON_CMD="0 2 * * * cd $INSTALL_DIR && /usr/bin/python3 src.main.py >> /var/log/odoo_backup.log 2>&1"

# Check if cron job already exists
if ! crontab -l 2>/dev/null | grep -q "odoo-backup-system"; then
    (crontab -l 2>/dev/null || true; echo "$CRON_CMD") | crontab -
    echo "Cron job installed to run at 02:00 AM daily"
else
    echo "Cron job already exists"
fi


echo ""
echo "==========================================="
echo "Installation Complete!"
echo "==========================================="

echo "
Next steps:

1) Edit config:
   nano $INSTALL_DIR/.env

2) Test:
   $INSTALL_DIR/venv/bin/python main.py --dry-run

3) Run backup:
   $INSTALL_DIR/venv/bin/python main.py --instance NAME

4) Check cron:
   crontab -l

Logs:
   /var/log/odoo_backup.log
"