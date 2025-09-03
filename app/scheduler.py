"""
Планировщик задач для отправки уведомлений
"""

import logging
from datetime import datetime, timedelta
from typing import Optional

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger

from app.config import Config
from app.database import get_db
from app.keyboards import get_menu_selection_keyboard

logger = logging.getLogger(__name__)

# Создаем планировщик
scheduler = AsyncIOScheduler(timezone=Config.TIMEZONE)


async def send_daily_menu_notification():
    """Ежедневное уведомление о выборе меню"""
    from app.bot import bot
    from aiogram.utils.keyboard import InlineKeyboardBuilder
    
    try:
        tomorrow = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d")
        tomorrow_formatted = (datetime.now() + timedelta(days=1)).strftime("%d.%m.%Y")
        
        # Проверяем, не выбрано ли уже меню на завтра
        db = get_db()
        existing_menu = await db.get_selected_menu(tomorrow)
        
        if existing_menu and all(item.get('confirmed') for item in existing_menu):
            logger.info(f"Меню на {tomorrow} уже подтверждено")
            return
        
        # Создаем клавиатуру для начала выбора
        builder = InlineKeyboardBuilder()
        builder.button(
            text=f"🍽 Выбрать меню на {tomorrow_formatted}",
            callback_data=f"start_selection_{tomorrow}"
        )
        builder.button(
            text="⏰ Напомнить через час",
            callback_data=f"remind_later_{tomorrow}"
        )
        
        # Отправляем уведомление мужу
        message_text = (
            f"🔔 *Время выбрать меню на завтра!*\n\n"
            f"📅 Дата: {tomorrow_formatted}\n\n"
            f"Нажмите кнопку ниже, чтобы начать выбор блюд "
            f"на завтрак, обед и ужин."
        )
        
        await bot.send_message(
            Config.HUSBAND_USER_ID,
            message_text,
            reply_markup=builder.as_markup()
        )
        
        logger.info(f"Отправлено уведомление о выборе меню на {tomorrow}")
        
    except Exception as e:
        logger.error(f"Ошибка отправки уведомления: {e}")


async def send_reminder_notification(date: str):
    """Напоминание о необходимости выбрать меню"""
    from app.bot import bot
    from aiogram.utils.keyboard import InlineKeyboardBuilder
    
    try:
        date_formatted = datetime.strptime(date, "%Y-%m-%d").strftime("%d.%m.%Y")
        
        builder = InlineKeyboardBuilder()
        builder.button(
            text=f"🍽 Выбрать меню на {date_formatted}",
            callback_data=f"start_selection_{date}"
        )
        
        message_text = (
            f"⏰ *Напоминание!*\n\n"
            f"Не забудьте выбрать меню на {date_formatted}.\n"
            f"Жена ждет ваш выбор для подготовки."
        )
        
        await bot.send_message(
            Config.HUSBAND_USER_ID,
            message_text,
            reply_markup=builder.as_markup()
        )
        
        logger.info(f"Отправлено напоминание о выборе меню на {date}")
        
    except Exception as e:
        logger.error(f"Ошибка отправки напоминания: {e}")


async def check_unconfirmed_menus():
    """Проверка неподтвержденных меню и отправка напоминаний жене"""
    from app.bot import bot
    from aiogram.utils.keyboard import InlineKeyboardBuilder
    
    try:
        db = get_db()
        tomorrow = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d")
        
        # Получаем меню, требующие подтверждения
        items_to_confirm = await db.get_menu_for_confirmation(tomorrow)
        
        if items_to_confirm:
            tomorrow_formatted = (datetime.now() + timedelta(days=1)).strftime("%d.%m.%Y")
            
            builder = InlineKeyboardBuilder()
            builder.button(
                text="✅ Подтвердить наличие",
                callback_data=f"start_confirmation_{tomorrow}"
            )
            
            message_text = (
                f"⚠️ *Требуется подтверждение меню!*\n\n"
                f"📅 На {tomorrow_formatted} выбраны блюда, "
                f"требующие уточнения наличия:\n\n"
            )
            
            for item in items_to_confirm:
                message_text += f"• {item['category']}: {item['dish']}\n"
            
            message_text += "\nПожалуйста, подтвердите наличие или выберите альтернативы."
            
            await bot.send_message(
                Config.WIFE_USER_ID,
                message_text,
                reply_markup=builder.as_markup()
            )
            
            logger.info(f"Отправлено напоминание о подтверждении меню на {tomorrow}")
    
    except Exception as e:
        logger.error(f"Ошибка проверки неподтвержденных меню: {e}")


async def send_morning_menu_reminder():
    """Утреннее напоминание о меню на сегодня"""
    from app.bot import bot
    
    try:
        today = datetime.now().strftime("%Y-%m-%d")
        today_formatted = datetime.now().strftime("%d.%m.%Y")
        
        db = get_db()
        menu = await db.get_selected_menu(today)
        
        if not menu:
            return
        
        # Формируем сообщение с меню на сегодня
        message_text = f"☀️ *Доброе утро! Меню на сегодня ({today_formatted}):*\n\n"
        
        for item in menu:
            emoji = item.get('emoji', '🍽')
            message_text += f"{emoji} *{item['category']}:*\n"
            message_text += f"• {item.get('final_dish') or item['dish']}\n\n"
        
        message_text += "Приятного аппетита! 😊"
        
        # Отправляем обоим
        for user_id in [Config.HUSBAND_USER_ID, Config.WIFE_USER_ID]:
            await bot.send_message(user_id, message_text)
        
        logger.info(f"Отправлено утреннее напоминание о меню на {today}")
        
    except Exception as e:
        logger.error(f"Ошибка отправки утреннего напоминания: {e}")


async def cleanup_old_data():
    """Еженедельная очистка старых данных"""
    try:
        db = get_db()
        deleted = await db.cleanup_old_menus(days_to_keep=30)
        logger.info(f"Очищено {deleted} старых записей меню")
    except Exception as e:
        logger.error(f"Ошибка очистки старых данных: {e}")


async def create_backup():
    """Еженедельное создание резервной копии"""
    try:
        from pathlib import Path
        db = get_db()
        
        backup_dir = Path(Config.DATA_DIR) / "backups"
        backup_dir.mkdir(exist_ok=True)
        
        backup_name = f"menu_bot_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.db"
        backup_path = backup_dir / backup_name
        
        await db.backup_database(str(backup_path))
        logger.info(f"Создана резервная копия: {backup_path}")
        
        # Удаляем старые бэкапы (оставляем последние 5)
        backups = sorted(backup_dir.glob("menu_bot_backup_*.db"))
        if len(backups) > 5:
            for old_backup in backups[:-5]:
                old_backup.unlink()
                logger.info(f"Удален старый бэкап: {old_backup}")
                
    except Exception as e:
        logger.error(f"Ошибка создания резервной копии: {e}")


def init_scheduler():
    """Инициализация всех запланированных задач"""
    
    # Ежедневное уведомление о выборе меню
    scheduler.add_job(
        send_daily_menu_notification,
        CronTrigger(
            hour=Config.NOTIFICATION_HOUR,
            minute=Config.NOTIFICATION_MINUTE
        ),
        id="daily_menu_notification",
        replace_existing=True
    )
    
    # Проверка неподтвержденных меню (за час до ужина)
    scheduler.add_job(
        check_unconfirmed_menus,
        CronTrigger(hour=17, minute=0),
        id="check_unconfirmed",
        replace_existing=True
    )
    
    # Утреннее напоминание о меню на сегодня
    scheduler.add_job(
        send_morning_menu_reminder,
        CronTrigger(hour=8, minute=0),
        id="morning_reminder",
        replace_existing=True
    )
    
    # Еженедельная очистка старых данных (воскресенье, 3:00)
    scheduler.add_job(
        cleanup_old_data,
        CronTrigger(day_of_week=6, hour=3, minute=0),
        id="weekly_cleanup",
        replace_existing=True
    )
    
    # Еженедельное резервное копирование (воскресенье, 2:00)
    scheduler.add_job(
        create_backup,
        CronTrigger(day_of_week=6, hour=2, minute=0),
        id="weekly_backup",
        replace_existing=True
    )
    
    logger.info("Планировщик инициализирован с задачами:")
    for job in scheduler.get_jobs():
        logger.info(f"  - {job.id}: {job.trigger}")


# Инициализируем задачи при импорте модуля
init_scheduler()