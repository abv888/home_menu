"""
Обработчики callback-запросов
"""

import logging
from datetime import datetime

from aiogram import Router, F
from aiogram.types import CallbackQuery
from aiogram.fsm.context import FSMContext

from app.config import Config
from app.database import get_db
from app.keyboards import (
    get_settings_keyboard,
    get_main_menu_keyboard,
    get_back_keyboard
)

logger = logging.getLogger(__name__)
router = Router()


# === Настройки ===

@router.callback_query(F.data == "settings")
async def show_settings(callback: CallbackQuery):
    """Показать настройки"""
    if not Config.is_admin(callback.from_user.id):
        await callback.answer("У вас нет прав для доступа к настройкам", show_alert=True)
        return
    
    await callback.message.edit_text(
        "⚙️ *Настройки бота*\n\n"
        f"⏰ Время уведомлений: {Config.NOTIFICATION_HOUR}:{Config.NOTIFICATION_MINUTE:02d}\n"
        f"📅 Уточнение за: 2 дня\n"
        f"🌍 Часовой пояс: {Config.TIMEZONE}\n",
        reply_markup=get_settings_keyboard()
    )


@router.callback_query(F.data == "setting_test_notification")
async def send_test_notification(callback: CallbackQuery):
    """Отправить тестовое уведомление"""
    if not Config.is_admin(callback.from_user.id):
        await callback.answer("У вас нет прав", show_alert=True)
        return
    
    from app.scheduler import send_daily_menu_notification
    
    await callback.answer("📤 Отправляю тестовое уведомление...", show_alert=True)
    
    try:
        await send_daily_menu_notification()
        await callback.message.edit_text(
            "✅ Тестовое уведомление отправлено!",
            reply_markup=get_back_keyboard("settings")
        )
    except Exception as e:
        logger.error(f"Ошибка отправки тестового уведомления: {e}")
        await callback.message.edit_text(
            f"❌ Ошибка отправки: {str(e)}",
            reply_markup=get_back_keyboard("settings")
        )


@router.callback_query(F.data == "setting_backup")
async def create_backup(callback: CallbackQuery):
    """Создать резервную копию БД"""
    if not Config.is_admin(callback.from_user.id):
        await callback.answer("У вас нет прав", show_alert=True)
        return
    
    await callback.answer("💾 Создаю резервную копию...", show_alert=True)
    
    try:
        from pathlib import Path
        db = get_db()
        
        backup_dir = Path(Config.DATA_DIR) / "backups"
        backup_dir.mkdir(exist_ok=True)
        
        backup_name = f"manual_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.db"
        backup_path = backup_dir / backup_name
        
        await db.backup_database(str(backup_path))
        
        await callback.message.edit_text(
            f"✅ Резервная копия создана!\n\n"
            f"📁 Файл: `{backup_name}`",
            reply_markup=get_back_keyboard("settings")
        )
    except Exception as e:
        logger.error(f"Ошибка создания резервной копии: {e}")
        await callback.message.edit_text(
            f"❌ Ошибка создания копии: {str(e)}",
            reply_markup=get_back_keyboard("settings")
        )


@router.callback_query(F.data == "setting_cleanup")
async def cleanup_old_data(callback: CallbackQuery):
    """Очистка старых данных"""
    if not Config.is_admin(callback.from_user.id):
        await callback.answer("У вас нет прав", show_alert=True)
        return
    
    await callback.answer("🗑 Очищаю старые данные...", show_alert=True)
    
    try:
        db = get_db()
        deleted = await db.cleanup_old_menus(days_to_keep=30)
        
        await callback.message.edit_text(
            f"✅ Очистка завершена!\n\n"
            f"Удалено записей: {deleted}\n"
            f"Сохранены данные за последние 30 дней.",
            reply_markup=get_back_keyboard("settings")
        )
    except Exception as e:
        logger.error(f"Ошибка очистки данных: {e}")
        await callback.message.edit_text(
            f"❌ Ошибка очистки: {str(e)}",
            reply_markup=get_back_keyboard("settings")
        )


@router.callback_query(F.data == "setting_notification_time")
async def change_notification_time(callback: CallbackQuery):
    """Изменение времени уведомлений"""
    await callback.answer(
        "Для изменения времени уведомлений отредактируйте файл .env и перезапустите бота",
        show_alert=True
    )


@router.callback_query(F.data == "setting_confirmation_days")
async def change_confirmation_days(callback: CallbackQuery):
    """Изменение количества дней для уточнения"""
    await callback.answer(
        "Эта функция будет доступна в следующей версии",
        show_alert=True
    )


# === Редактирование меню ===

@router.callback_query(F.data.startswith("edit_menu_"))
async def edit_menu(callback: CallbackQuery):
    """Редактирование выбранного меню (для жены)"""
    if not Config.is_admin(callback.from_user.id):
        await callback.answer("У вас нет прав", show_alert=True)
        return
    
    date = callback.data.split("_")[2]
    
    await callback.answer(
        "Функция редактирования меню будет доступна в следующей версии.\n"
        "Пока вы можете попросить мужа выбрать меню заново.",
        show_alert=True
    )


@router.callback_query(F.data.startswith("reject_menu_"))
async def reject_menu(callback: CallbackQuery):
    """Отклонение выбранного меню (для жены)"""
    if not Config.is_admin(callback.from_user.id):
        await callback.answer("У вас нет прав", show_alert=True)
        return
    
    date = callback.data.split("_")[2]
    date_formatted = datetime.strptime(date, "%Y-%m-%d").strftime("%d.%m.%Y")
    
    # Удаляем выбранное меню из БД
    db = get_db()
    # TODO: Добавить метод удаления меню в database.py
    
    # Отправляем уведомление мужу
    from app.bot import bot
    from aiogram.utils.keyboard import InlineKeyboardBuilder
    
    builder = InlineKeyboardBuilder()
    builder.button(
        text="🔄 Выбрать заново",
        callback_data=f"start_selection_{date}"
    )
    
    await bot.send_message(
        Config.HUSBAND_USER_ID,
        f"❌ *Меню на {date_formatted} отклонено*\n\n"
        f"Жена просит выбрать другие блюда.\n"
        f"Пожалуйста, сделайте новый выбор.",
        reply_markup=builder.as_markup()
    )
    
    await callback.message.edit_text(
        f"❌ Меню на {date_formatted} отклонено.\n"
        f"Уведомление отправлено мужу.",
        reply_markup=get_main_menu_keyboard(True, False)
    )


# === Управление категориями ===

@router.callback_query(F.data == "add_category")
async def add_category(callback: CallbackQuery):
    """Добавление новой категории"""
    if not Config.is_admin(callback.from_user.id):
        await callback.answer("У вас нет прав", show_alert=True)
        return
    
    await callback.answer(
        "Функция добавления категорий будет доступна в следующей версии",
        show_alert=True
    )


# === Обработка ошибок ===

@router.callback_query()
async def handle_unknown_callback(callback: CallbackQuery):
    """Обработчик неизвестных callback"""
    logger.warning(f"Неизвестный callback: {callback.data} от пользователя {callback.from_user.id}")
    await callback.answer("Неизвестная команда", show_alert=True)


def register_handlers(dp):
    """Регистрация хендлеров в диспетчере"""
    dp.include_router(router)