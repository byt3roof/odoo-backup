"""Notification modules for the Odoo backup system."""

from .discord_notifier import DiscordNotifier, DiscordNotificationError
from .email_notifier import EmailNotifier, EmailNotificationError

__all__ = [
    'DiscordNotifier',
    'DiscordNotificationError',
    'EmailNotifier',
    'EmailNotificationError'
]
