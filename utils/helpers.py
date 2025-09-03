"""
Вспомогательные функции
"""

import logging
from typing import Optional, List, Dict, Any, Generator
from datetime import datetime, timedelta
import re

logger = logging.getLogger(__name__)


def format_date(date: datetime, format: str = "%d.%m.%Y") -> str:
    """Форматирование даты"""
    return date.strftime(format)


def parse_date(date_str: str, format: str = "%Y-%m-%d") -> Optional[datetime]:
    """Парсинг даты из строки"""
    try:
        return datetime.strptime(date_str, format)
    except ValueError:
        logger.error(f"Ошибка парсинга даты: {date_str}")
        return None


def get_week_dates() -> List[str]:
    """Получить список дат на неделю вперед"""
    today = datetime.now()
    dates = []
    for i in range(7):
        date = today + timedelta(days=i)
        dates.append(date.strftime("%Y-%m-%d"))
    return dates


def get_tomorrow_date() -> str:
    """Получить завтрашнюю дату"""
    tomorrow = datetime.now() + timedelta(days=1)
    return tomorrow.strftime("%Y-%m-%d")


def get_user_mention(user_id: int, name: str = None) -> str:
    """Получить упоминание пользователя"""
    if name:
        return f"[{name}](tg://user?id={user_id})"
    return f"[Пользователь](tg://user?id={user_id})"


def escape_markdown(text: str) -> str:
    """Экранирование специальных символов для Markdown"""
    escape_chars = '_*[]()~`>#+-=|{}.!'
    for char in escape_chars:
        text = text.replace(char, f'\\{char}')
    return text


def validate_time_format(time_str: str) -> bool:
    """Проверка формата времени HH:MM"""
    pattern = r'^([0-1]?[0-9]|2[0-3]):[0-5][0-9]$'
    return bool(re.match(pattern, time_str))


def split_long_message(text: str, max_length: int = 4000) -> List[str]:
    """Разбить длинное сообщение на части"""
    if len(text) <= max_length:
        return [text]
    
    parts = []
    lines = text.split('\n')
    current_part = ""
    
    for line in lines:
        if len(current_part) + len(line) + 1 > max_length:
            parts.append(current_part)
            current_part = line
        else:
            if current_part:
                current_part += '\n'
            current_part += line
    
    if current_part:
        parts.append(current_part)
    
    return parts


def create_progress_bar(current: int, total: int, width: int = 10) -> str:
    """Создать текстовый прогресс-бар"""
    if total == 0:
        return "⬜" * width
    
    filled = int((current / total) * width)
    empty = width - filled
    
    return "🟩" * filled + "⬜" * empty


def format_file_size(size_bytes: int) -> str:
    """Форматирование размера файла"""
    for unit in ['B', 'KB', 'MB', 'GB']:
        if size_bytes < 1024.0:
            return f"{size_bytes:.1f} {unit}"
        size_bytes /= 1024.0
    return f"{size_bytes:.1f} TB"


def get_day_name_ru(date: datetime) -> str:
    """Получить название дня недели на русском"""
    days = {
        0: 'Понедельник',
        1: 'Вторник',
        2: 'Среда',
        3: 'Четверг',
        4: 'Пятница',
        5: 'Суббота',
        6: 'Воскресенье'
    }
    return days[date.weekday()]


def get_month_name_ru(month: int) -> str:
    """Получить название месяца на русском"""
    months = {
        1: 'января', 2: 'февраля', 3: 'марта',
        4: 'апреля', 5: 'мая', 6: 'июня',
        7: 'июля', 8: 'августа', 9: 'сентября',
        10: 'октября', 11: 'ноября', 12: 'декабря'
    }
    return months.get(month, '')


def format_date_ru(date: datetime) -> str:
    """Форматирование даты на русском языке"""
    day = date.day
    month = get_month_name_ru(date.month)
    year = date.year
    weekday = get_day_name_ru(date)
    
    return f"{day} {month} {year} г. ({weekday})"


def calculate_days_until(target_date: str) -> int:
    """Подсчет дней до указанной даты"""
    target = parse_date(target_date)
    if not target:
        return 0
    
    today = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    target = target.replace(hour=0, minute=0, second=0, microsecond=0)
    
    delta = target - today
    return delta.days


def is_valid_user_id(user_id: Any) -> bool:
    """Проверка валидности ID пользователя"""
    try:
        user_id = int(user_id)
        return user_id > 0
    except (ValueError, TypeError):
        return False


def clean_html(text: str) -> str:
    """Удаление HTML тегов из текста"""
    import re
    clean = re.compile('<.*?>')
    return re.sub(clean, '', text)


def generate_menu_hash(menu_data: Dict) -> str:
    """Генерация хеша для меню (для проверки изменений)"""
    import hashlib
    import json
    
    # Сортируем данные для консистентности
    sorted_data = json.dumps(menu_data, sort_keys=True)
    return hashlib.md5(sorted_data.encode()).hexdigest()[:8]


def parse_callback_data(callback_data: str) -> Dict[str, str]:
    """Разбор callback_data на компоненты"""
    parts = callback_data.split('_')
    
    if len(parts) < 2:
        return {'action': callback_data}
    
    return {
        'action': parts[0],
        'type': parts[1] if len(parts) > 1 else None,
        'id': parts[2] if len(parts) > 2 else None,
        'extra': '_'.join(parts[3:]) if len(parts) > 3 else None
    }


def create_callback_data(action: str, type: str = None, id: Any = None, extra: str = None) -> str:
    """Создание callback_data"""
    parts = [action]
    
    if type:
        parts.append(str(type))
    if id is not None:
        parts.append(str(id))
    if extra:
        parts.append(str(extra))
    
    return '_'.join(parts)


def chunk_list(lst: List, chunk_size: int) -> Generator[List, None, None]:
    """Разбить список на чанки"""
    for i in range(0, len(lst), chunk_size):
        yield lst[i:i + chunk_size]


def safe_get(dictionary: Dict, *keys, default=None):
    """Безопасное получение вложенных значений из словаря"""
    for key in keys:
        try:
            dictionary = dictionary[key]
        except (KeyError, TypeError, IndexError):
            return default
    return dictionary


async def rate_limit_check(user_id: int, action: str, limit_seconds: int = 1) -> bool:
    """Проверка rate limit для пользователя"""
    # Простая реализация через словарь в памяти
    # В продакшене лучше использовать Redis
    from datetime import datetime
    
    if not hasattr(rate_limit_check, 'limits'):
        rate_limit_check.limits = {}
    
    key = f"{user_id}:{action}"
    now = datetime.now()
    
    if key in rate_limit_check.limits:
        last_time = rate_limit_check.limits[key]
        if (now - last_time).total_seconds() < limit_seconds:
            return False
    
    rate_limit_check.limits[key] = now
    return True


def format_time_delta(delta: timedelta) -> str:
    """Форматирование временной разницы"""
    days = delta.days
    hours, remainder = divmod(delta.seconds, 3600)
    minutes, _ = divmod(remainder, 60)
    
    parts = []
    if days > 0:
        parts.append(f"{days} дн.")
    if hours > 0:
        parts.append(f"{hours} ч.")
    if minutes > 0 and days == 0:  # Показываем минуты только если нет дней
        parts.append(f"{minutes} мин.")
    
    return ' '.join(parts) if parts else "менее минуты"


def sanitize_filename(filename: str) -> str:
    """Очистка имени файла от недопустимых символов"""
    import re
    # Удаляем недопустимые символы
    filename = re.sub(r'[<>:"/\\|?*]', '', filename)
    # Обрезаем до 255 символов
    return filename[:255]


def get_emoji_for_number(number: int) -> str:
    """Получить эмодзи для числа (1-10)"""
    emojis = {
        1: "1️⃣", 2: "2️⃣", 3: "3️⃣", 4: "4️⃣", 5: "5️⃣",
        6: "6️⃣", 7: "7️⃣", 8: "8️⃣", 9: "9️⃣", 10: "🔟"
    }
    return emojis.get(number, str(number))


# Декораторы

def async_error_handler(func):
    """Декоратор для обработки ошибок в асинхронных функциях"""
    async def wrapper(*args, **kwargs):
        try:
            return await func(*args, **kwargs)
        except Exception as e:
            logger.error(f"Ошибка в {func.__name__}: {e}", exc_info=True)
            # Можно добавить отправку уведомления админу
            raise
    return wrapper


def measure_time(func):
    """Декоратор для измерения времени выполнения функции"""
    import time
    
    async def async_wrapper(*args, **kwargs):
        start = time.time()
        result = await func(*args, **kwargs)
        end = time.time()
        logger.debug(f"{func.__name__} выполнена за {end - start:.2f} секунд")
        return result
    
    def sync_wrapper(*args, **kwargs):
        start = time.time()
        result = func(*args, **kwargs)
        end = time.time()
        logger.debug(f"{func.__name__} выполнена за {end - start:.2f} секунд")
        return result
    
    import asyncio
    if asyncio.iscoroutinefunction(func):
        return async_wrapper
    else:
        return sync_wrapper