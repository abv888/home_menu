"""
Инициализация бота и диспетчера
"""

import logging
from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

from app.config import Config

logger = logging.getLogger(__name__)

# Создаем экземпляр бота с настройками по умолчанию
bot = Bot(
    token=Config.BOT_TOKEN,
    default=DefaultBotProperties(
        parse_mode=ParseMode.MARKDOWN,
        link_preview_is_disabled=True
    )
)

# Создаем диспетчер с хранилищем состояний в памяти
dp = Dispatcher(storage=MemoryStorage())

# Middleware для логирования
@dp.update.outer_middleware()
async def log_updates(handler, event, data):
    """Логирование всех обновлений"""
    logger.debug(f"Update type: {event.__class__.__name__}")
    return await handler(event, data)

# Middleware для проверки авторизации
@dp.update.outer_middleware()
async def check_authorization(handler, event, data):
    """Проверка авторизации пользователя"""
    from aiogram.types import Message, CallbackQuery
    
    user = None
    if isinstance(event, Message):
        user = event.from_user
    elif isinstance(event, CallbackQuery):
        user = event.from_user
    
    if user and not Config.is_authorized(user.id):
        if isinstance(event, Message):
            await event.answer(
                "⛔ У вас нет доступа к этому боту.\n"
                "Этот бот предназначен только для семейного использования."
            )
            return
        elif isinstance(event, CallbackQuery):
            await event.answer(
                "У вас нет доступа к этому боту",
                show_alert=True
            )
            return
    
    return await handler(event, data)