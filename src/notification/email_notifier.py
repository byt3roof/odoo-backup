"""
Email notification module.
Handles sending email notifications for backup results.
"""

import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime
from typing import List

from ..utils import SmtpConfig, BackupLogger


class EmailNotificationError(Exception):
    """Raised when email notification fails."""
    pass


class EmailNotifier:
    """Sends email notifications for backup results."""
    
    def __init__(self, smtp_config: SmtpConfig):
        """
        Initialize the email notifier.
        
        Args:
            smtp_config: SMTP configuration
        """
        self.config = smtp_config
        self.logger = BackupLogger.get_logger()
    
    def is_enabled(self) -> bool:
        """Check if email notifications are enabled."""
        return self.config.enabled
    
    def send_success_email(self, results: list) -> bool:
        """
        Send a success summary email.
        
        Args:
            results: List of BackupResult objects
            
        Returns:
            True if email sent successfully
        """
        if not self.is_enabled():
            self.logger.debug("Email notifications disabled, skipping")
            return True
        
        subject = f"Odoo Backup Success - {datetime.utcnow().strftime('%Y-%m-%d')}"
        body = self._build_success_email_body(results)
        
        return self._send_email(subject, body)
    
    def send_failure_email(self, instance_name: str, error_message: str) -> bool:
        """
        Send a failure alert email.
        
        Args:
            instance_name: Name of the failed instance
            error_message: Error description
            
        Returns:
            True if email sent successfully
        """
        if not self.is_enabled():
            self.logger.debug("Email notifications disabled, skipping")
            return True
        
        subject = f"ALERT: Odoo Backup Failed - {instance_name}"
        body = self._build_failure_email_body(instance_name, error_message)
        
        return self._send_email(subject, body)
    
    def _build_success_email_body(self, results: list) -> str:
        """Build the success email HTML body."""
        rows = []
        for result in results:
            status = "Success" if result.success else "Failed"
            size = f"{result.archive_size_mb:.2f} MB" if result.success else "N/A"
            duration = f"{result.duration_seconds:.1f}s"
            
            rows.append(f"""
            <tr>
                <td style="padding: 8px; border: 1px solid #ddd;">{result.instance_name}</td>
                <td style="padding: 8px; border: 1px solid #ddd;">{status}</td>
                <td style="padding: 8px; border: 1px solid #ddd;">{size}</td>
                <td style="padding: 8px; border: 1px solid #ddd;">{duration}</td>
            </tr>
            """)
        
        return f"""
        <html>
        <body style="font-family: Arial, sans-serif;">
            <h2 style="color: #2E7D32;">Odoo Backup Report</h2>
            <p>Backup completed at {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')} UTC</p>
            
            <table style="border-collapse: collapse; width: 100%;">
                <thead>
                    <tr style="background-color: #f5f5f5;">
                        <th style="padding: 8px; border: 1px solid #ddd;">Instance</th>
                        <th style="padding: 8px; border: 1px solid #ddd;">Status</th>
                        <th style="padding: 8px; border: 1px solid #ddd;">Size</th>
                        <th style="padding: 8px; border: 1px solid #ddd;">Duration</th>
                    </tr>
                </thead>
                <tbody>
                    {''.join(rows)}
                </tbody>
            </table>
            
            <p style="color: #666; font-size: 12px; margin-top: 20px;">
                This is an automated message from the Odoo Backup System.
            </p>
        </body>
        </html>
        """
    
    def _build_failure_email_body(self, instance_name: str, error_message: str) -> str:
        """Build the failure email HTML body."""
        return f"""
        <html>
        <body style="font-family: Arial, sans-serif;">
            <h2 style="color: #C62828;">Backup Failed</h2>
            <p>A backup failure occurred at {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')} UTC</p>
            
            <table style="border-collapse: collapse; margin: 20px 0;">
                <tr>
                    <td style="padding: 8px; font-weight: bold;">Instance:</td>
                    <td style="padding: 8px;">{instance_name}</td>
                </tr>
                <tr>
                    <td style="padding: 8px; font-weight: bold;">Error:</td>
                    <td style="padding: 8px; color: #C62828;">{error_message}</td>
                </tr>
            </table>
            
            <p style="color: #C62828; font-weight: bold;">
                Immediate action may be required.
            </p>
            
            <p style="color: #666; font-size: 12px; margin-top: 20px;">
                This is an automated alert from the Odoo Backup System.
            </p>
        </body>
        </html>
        """
    
    def _send_email(self, subject: str, body: str) -> bool:
        """Send an email using SMTP."""
        try:
            msg = MIMEMultipart('alternative')
            msg['Subject'] = subject
            msg['From'] = self.config.from_addr
            msg['To'] = self.config.to_addr
            
            msg.attach(MIMEText(body, 'html'))
            
            with smtplib.SMTP(self.config.host, self.config.port) as server:
                server.starttls()
                server.login(self.config.user, self.config.password)
                server.sendmail(
                    self.config.from_addr,
                    self.config.to_addr.split(','),
                    msg.as_string()
                )
            
            self.logger.info(f"Email sent: {subject}")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to send email: {str(e)}")
            return False
