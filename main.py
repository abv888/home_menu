"""
Menu Planning Bot - Главный файл запуска
Телеграм бот для планирования домашнего меню
"""

import asyncio
import logging
import sys
from pathlib import Path

# Добавляем корневую директорию в path
sys.path.append(str(Path(__file__).parent))

from app.bot import dp, bot
from app.scheduler import scheduler
from app.config import Config
from app.database import Database

# Импортируем все хендлеры
from handlers import common, wife_handlers, husband_handlers, callbacks

# Настройка логирования
logging.basicConfig(
    level=Config.LOG_LEVEL,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(Config.LOG_DIR / 'bot.log'),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)


async def on_startup():
    """Действия при запуске бота"""
    logger.info("🚀 Запуск бота...")
    
    # Инициализация базы данных
    db = Database(Config.DB_PATH)
    logger.info("✅ База данных инициализирована")
    
    # Запуск планировщика
    scheduler.start()
    logger.info("✅ Планировщик запущен")
    
    # Отправка уведомления администраторам о запуске
    try:
        await bot.send_message(Config.WIFE_USER_ID, "🤖 Бот запущен и готов к работе!")
        await bot.send_message(Config.HUSBAND_USER_ID, "🤖 Бот запущен и готов к работе!")
    except Exception as e:
        logger.error(f"Не удалось отправить уведомление о запуске: {e}")
    
    logger.info("✅ Бот успешно запущен и готов к работе")


async def on_shutdown():
    """Действия при остановке бота"""
    logger.info("⏹ Остановка бота...")
    
    # Остановка планировщика
    scheduler.shutdown()
    
    # Закрытие соединения с ботом
    await bot.session.close()
    
    logger.info("✅ Бот остановлен")


async def main():
    """Главная функция запуска"""
    try:
        # Регистрация хендлеров
        common.register_handlers(dp)
        wife_handlers.register_handlers(dp)
        husband_handlers.register_handlers(dp)
        callbacks.register_handlers(dp)
        
        # Запуск бота
        await on_startup()
        await dp.start_polling(bot)
    except KeyboardInterrupt:
        logger.info("Получен сигнал остановки")
    except Exception as e:
        logger.error(f"Критическая ошибка: {e}")
    finally:
        await on_shutdown()


if __name__ == "__main__":
    try:
        if sys.platform.startswith('win'):
            asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
        
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Бот остановлен пользователем")
    except Exception as e:
        logger.error(f"Ошибка запуска: {e}")
        sys.exit(1)