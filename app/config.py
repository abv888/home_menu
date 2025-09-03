"""
Конфигурация бота
Все настройки приложения в одном месте
"""

import os
import logging
from pathlib import Path
from typing import Optional
from dotenv import load_dotenv

# Загружаем переменные окружения
load_dotenv()


class Config:
    """Класс конфигурации приложения"""
    
    # Основные настройки бота
    BOT_TOKEN: str = os.getenv('BOT_TOKEN', '')
    if not BOT_TOKEN:
        raise ValueError("BOT_TOKEN не установлен! Проверьте файл .env")
    
    # ID пользователей
    WIFE_USER_ID: int = int(os.getenv('WIFE_USER_ID', '0'))
    HUSBAND_USER_ID: int = int(os.getenv('HUSBAND_USER_ID', '0'))
    
    if not WIFE_USER_ID or not HUSBAND_USER_ID:
        raise ValueError("ID пользователей не установлены! Проверьте файл .env")
    
    # Пути
    BASE_DIR: Path = Path(__file__).parent.parent
    DATA_DIR: Path = BASE_DIR / 'data'
    LOG_DIR: Path = BASE_DIR / 'logs'
    
    # Создаем директории если их нет
    DATA_DIR.mkdir(exist_ok=True)
    LOG_DIR.mkdir(exist_ok=True)
    
    # База данных
    DB_PATH: str = str(DATA_DIR / 'menu_bot.db')
    INITIAL_DATA_PATH: str = str(DATA_DIR / 'initial_menu.json')
    
    # Часовой пояс и расписание
    TIMEZONE: str = os.getenv('TIMEZONE', 'Europe/Moscow')
    NOTIFICATION_HOUR: int = int(os.getenv('NOTIFICATION_HOUR', '18'))
    NOTIFICATION_MINUTE: int = int(os.getenv('NOTIFICATION_MINUTE', '0'))
    
    # Логирование
    LOG_LEVEL = getattr(logging, os.getenv('LOG_LEVEL', 'INFO'))
    LOG_FORMAT: str = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    
    # Режим разработки
    DEBUG: bool = os.getenv('DEBUG', 'False').lower() == 'true'
    
    # Лимиты
    MAX_DISH_NAME_LENGTH: int = 100
    MAX_DISH_DESCRIPTION_LENGTH: int = 500
    MAX_CATEGORIES: int = 10
    MAX_DISHES_PER_CATEGORY: int = 50
    
    # Сообщения
    STARTUP_MESSAGE: str = "🤖 Бот запущен и готов к работе!"
    SHUTDOWN_MESSAGE: str = "⏹ Бот остановлен"
    
    # Эмодзи для категорий
    CATEGORY_EMOJI = {
        'Завтраки': '🍳',
        'Обеды': '🍲',
        'Ужины': '🍖', 
        'Десерты': '🍰'
    }
    
    # Настройки inline-кнопок
    BUTTONS_PER_ROW: int = 2
    MAX_BUTTONS_PER_PAGE: int = 8
    
    @classmethod
    def get_admin_ids(cls) -> list[int]:
        """Получить список ID администраторов"""
        return [cls.WIFE_USER_ID]
    
    @classmethod
    def is_admin(cls, user_id: int) -> bool:
        """Проверка, является ли пользователь администратором"""
        return user_id == cls.WIFE_USER_ID
    
    @classmethod
    def is_husband(cls, user_id: int) -> bool:
        """Проверка, является ли пользователь мужем"""
        return user_id == cls.HUSBAND_USER_ID
    
    @classmethod
    def is_authorized(cls, user_id: int) -> bool:
        """Проверка авторизации пользователя"""
        return user_id in [cls.WIFE_USER_ID, cls.HUSBAND_USER_ID]
    
    @classmethod
    def validate_dish_name(cls, name: str) -> tuple[bool, Optional[str]]:
        """Валидация названия блюда"""
        if not name or not name.strip():
            return False, "Название не может быть пустым"
        if len(name) > cls.MAX_DISH_NAME_LENGTH:
            return False, f"Название слишком длинное (макс. {cls.MAX_DISH_NAME_LENGTH} символов)"
        return True, None
    
    @classmethod
    def validate_dish_description(cls, description: str) -> tuple[bool, Optional[str]]:
        """Валидация описания блюда"""
        if not description or not description.strip():
            return False, "Описание не может быть пустым"
        if len(description) > cls.MAX_DISH_DESCRIPTION_LENGTH:
            return False, f"Описание слишком длинное (макс. {cls.MAX_DISH_DESCRIPTION_LENGTH} символов)"
        return True, None


# Экспортируем экземпляр конфигурации
config = Config()