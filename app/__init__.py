"""
Основной пакет приложения
"""

from app.bot import bot, dp
from app.database import Database, get_db
from app.config import Config, config
from app.scheduler import scheduler

__all__ = ['bot', 'dp', 'Database', 'get_db', 'Config', 'config', 'scheduler']