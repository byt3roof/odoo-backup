"""
Discord notification module.
Handles sending alerts to Discord webhooks.
"""

import json
from datetime import datetime
from typing import Optional
from urllib.request import Request, urlopen
from urllib.error import URLError, HTTPError

from ..utils import DiscordConfig, BackupLogger


class DiscordNotificationError(Exception):
    """Raised when Discord notification fails."""
    pass


class DiscordNotifier:
    """Sends notifications to Discord via webhook."""
    
    COLOR_SUCCESS = 0x00FF00
    COLOR_FAILURE = 0xFF0000
    COLOR_WARNING = 0xFFFF00
    
    def __init__(self, discord_config: DiscordConfig):
        """
        Initialize the Discord notifier.
        
        Args:
            discord_config: Discord configuration
        """
        self.config = discord_config
        self.logger = BackupLogger.get_logger()
    
    def send_failure_alert(self, instance_name: str, 
                           error_message: str,
                           step_messages: Optional[dict] = None) -> bool:
        """
        Send a critical failure alert.
        
        Args:
            instance_name: Name of the failed instance
            error_message: Error description
            step_messages: Optional step-by-step messages
            
        Returns:
            True if notification sent successfully
        """
        self.logger.info(f"Sending Discord failure alert for {instance_name}")
        
        fields = [
            {'name': 'Instance', 'value': instance_name, 'inline': True},
            {'name': 'Time', 'value': datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S UTC'), 'inline': True},
            {'name': 'Error', 'value': f"```{error_message[:1000]}```", 'inline': False}
        ]
        
        if step_messages:
            steps_text = '\n'.join(f"- **{k}**: {v}" for k, v in step_messages.items())
            fields.append({'name': 'Steps Completed', 'value': steps_text[:1000], 'inline': False})
        
        embed = {
            'title': 'Backup Failed',
            'description': f'Backup process failed for **{instance_name}**',
            'color': self.COLOR_FAILURE,
            'fields': fields,
            'footer': {'text': 'Odoo Backup System'},
            'timestamp': datetime.utcnow().isoformat()
        }
        
        return self._send_webhook({'embeds': [embed]})
    
    def send_success_notification(self, instance_name: str,
                                   archive_size_mb: float,
                                   duration_seconds: float) -> bool:
        """
        Send a success notification.
        
        Args:
            instance_name: Name of the backed up instance
            archive_size_mb: Size of the backup in MB
            duration_seconds: Duration of the backup process
            
        Returns:
            True if notification sent successfully
        """
        self.logger.info(f"Sending Discord success notification for {instance_name}")
        
        embed = {
            'title': 'Backup Successful',
            'description': f'Backup completed for **{instance_name}**',
            'color': self.COLOR_SUCCESS,
            'fields': [
                {'name': 'Instance', 'value': instance_name, 'inline': True},
                {'name': 'Size', 'value': f'{archive_size_mb:.2f} MB', 'inline': True},
                {'name': 'Duration', 'value': f'{duration_seconds:.1f}s', 'inline': True}
            ],
            'footer': {'text': 'Odoo Backup System'},
            'timestamp': datetime.utcnow().isoformat()
        }
        
        return self._send_webhook({'embeds': [embed]})
    
    def send_summary(self, results: list) -> bool:
        """
        Send a summary of all backup operations.
        
        Args:
            results: List of BackupResult objects
            
        Returns:
            True if notification sent successfully
        """
        successful = sum(1 for r in results if r.success)
        failed = len(results) - successful
        
        color = self.COLOR_SUCCESS if failed == 0 else self.COLOR_FAILURE
        
        fields = []
        for result in results:
            status = 'Success' if result.success else 'Failed'
            value = f"{result.archive_size_mb:.1f} MB" if result.success else result.error_message[:100]
            fields.append({
                'name': f"{result.instance_name}: {status}",
                'value': value,
                'inline': True
            })
        
        embed = {
            'title': 'Backup Summary',
            'description': f'{successful} successful, {failed} failed',
            'color': color,
            'fields': fields,
            'footer': {'text': 'Odoo Backup System'},
            'timestamp': datetime.utcnow().isoformat()
        }
        
        return self._send_webhook({'embeds': [embed]})
    
    def _send_webhook(self, payload: dict) -> bool:
        """Send a payload to the Discord webhook."""
        try:
            data = json.dumps(payload).encode('utf-8')
            
            request = Request(
                self.config.webhook_url,
                data=data,
                headers={
		    'Content-Type': 'application/json',
		    'User-Agent': 'OdooBackupSystem/1.0'			
		}
            )
            
            with urlopen(request, timeout=30) as response:
                return response.status == 204
                
        except HTTPError as e:
            self.logger.error(f"Discord webhook HTTP error: {e.code}")
            return False
            
        except URLError as e:
            self.logger.error(f"Discord webhook URL error: {e.reason}")
            return False
            
        except Exception as e:
            self.logger.error(f"Discord webhook error: {str(e)}")
            return False
