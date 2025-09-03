"""
Общие хендлеры для всех пользователей
"""

import logging
from datetime import datetime, timedelta

from aiogram import Router, F
from aiogram.filters import Command, CommandStart
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext

from app.config import Config
from app.database import get_db
from app.keyboards import (
    get_main_menu_keyboard,
    get_back_keyboard,
    get_statistics_period_keyboard
)
from utils.messages import MESSAGES

logger = logging.getLogger(__name__)
router = Router()


@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext):
    """Обработчик команды /start"""
    await state.clear()
    
    user_id = message.from_user.id
    user_name = message.from_user.first_name
    
    is_wife = Config.is_admin(user_id)
    is_husband = Config.is_husband(user_id)
    
    if is_wife:
        welcome_text = MESSAGES['welcome_wife'].format(name=user_name)
    elif is_husband:
        welcome_text = MESSAGES['welcome_husband'].format(name=user_name)
    else:
        await message.answer(MESSAGES['unauthorized'])
        return
    
    await message.answer(
        welcome_text,
        reply_markup=get_main_menu_keyboard(is_wife, is_husband)
    )


@router.message(Command("help"))
async def cmd_help(message: Message):
    """Обработчик команды /help"""
    user_id = message.from_user.id
    
    if Config.is_admin(user_id):
        help_text = MESSAGES['help_wife']
    elif Config.is_husband(user_id):
        help_text = MESSAGES['help_husband']
    else:
        help_text = MESSAGES['unauthorized']
    
    await message.answer(help_text)


@router.message(Command("cancel"))
async def cmd_cancel(message: Message, state: FSMContext):
    """Обработчик команды /cancel"""
    await state.clear()
    
    user_id = message.from_user.id
    is_wife = Config.is_admin(user_id)
    is_husband = Config.is_husband(user_id)
    
    await message.answer(
        "❌ Действие отменено",
        reply_markup=get_main_menu_keyboard(is_wife, is_husband)
    )


@router.message(Command("menu"))
async def cmd_menu(message: Message):
    """Быстрый просмотр меню на завтра"""
    await show_tomorrow_menu(message)


@router.callback_query(F.data == "main_menu")
async def callback_main_menu(callback: CallbackQuery, state: FSMContext):
    """Возврат в главное меню"""
    await state.clear()
    
    user_id = callback.from_user.id
    is_wife = Config.is_admin(user_id)
    is_husband = Config.is_husband(user_id)
    
    await callback.message.edit_text(
        "🏠 Главное меню:",
        reply_markup=get_main_menu_keyboard(is_wife, is_husband)
    )


@router.callback_query(F.data == "help")
async def callback_help(callback: CallbackQuery):
    """Показать помощь"""
    user_id = callback.from_user.id
    
    if Config.is_admin(user_id):
        help_text = MESSAGES['help_wife']
    elif Config.is_husband(user_id):
        help_text = MESSAGES['help_husband']
    else:
        help_text = MESSAGES['unauthorized']
    
    await callback.message.edit_text(
        help_text,
        reply_markup=get_back_keyboard()
    )


@router.callback_query(F.data == "view_tomorrow_menu")
async def callback_view_tomorrow_menu(callback: CallbackQuery):
    """Просмотр меню на завтра"""
    await show_tomorrow_menu(callback.message, callback.from_user.id)


async def show_tomorrow_menu(message: Message, user_id: int = None):
    """Показать меню на завтра"""
    if user_id is None:
        user_id = message.from_user.id
    
    tomorrow = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d")
    tomorrow_formatted = (datetime.now() + timedelta(days=1)).strftime("%d.%m.%Y")
    
    db = get_db()
    menu = await db.get_selected_menu(tomorrow)
    
    is_wife = Config.is_admin(user_id)
    is_husband = Config.is_husband(user_id)
    
    if not menu:
        text = f"📅 Меню на {tomorrow_formatted} еще не выбрано."
        
        if is_husband:
            from aiogram.utils.keyboard import InlineKeyboardBuilder
            builder = InlineKeyboardBuilder()
            builder.button(
                text="🍽 Выбрать меню",
                callback_data=f"start_selection_{tomorrow}"
            )
            builder.button(text="↩️ Главное меню", callback_data="main_menu")
            builder.adjust(1)
            keyboard = builder.as_markup()
        else:
            keyboard = get_main_menu_keyboard(is_wife, is_husband)
    else:
        text = f"📅 *Меню на {tomorrow_formatted}:*\n\n"
        
        for item in menu:
            emoji = item.get('emoji', '🍽')
            status = "✅" if item['confirmed'] else "⏳"
            
            text += f"{emoji} *{item['category']}:*\n"
            
            if item.get('final_dish'):
                text += f"{status} {item['final_dish']}\n"
            else:
                text += f"{status} {item['dish']}\n"
                if item.get('alternative'):
                    text += f"   _Альтернатива: {item['alternative']}_\n"
            
            text += "\n"
        
        if not all(item['confirmed'] for item in menu):
            text += "⏳ _Ожидает подтверждения_"
        else:
            text += "✅ _Меню подтверждено_"
        
        keyboard = get_main_menu_keyboard(is_wife, is_husband)
    
    if hasattr(message, 'edit_text'):
        await message.edit_text(text, reply_markup=keyboard)
    else:
        await message.answer(text, reply_markup=keyboard)


@router.callback_query(F.data == "view_week_menu")
async def callback_view_week_menu(callback: CallbackQuery):
    """Просмотр меню на неделю"""
    db = get_db()
    
    text = "📆 *Меню на неделю:*\n\n"
    has_menus = False
    
    for i in range(7):
        date = datetime.now() + timedelta(days=i)
        date_str = date.strftime("%Y-%m-%d")
        date_formatted = date.strftime("%d.%m (%a)")
        
        menu = await db.get_selected_menu(date_str)
        
        if menu:
            has_menus = True
            text += f"*{date_formatted}:*\n"
            
            for item in menu:
                emoji = item.get('emoji', '🍽')
                dish = item.get('final_dish') or item['dish']
                status = "✅" if item['confirmed'] else "⏳"
                text += f"  {emoji} {dish} {status}\n"
            
            text += "\n"
    
    if not has_menus:
        text += "_Меню на неделю еще не запланировано_"
    
    user_id = callback.from_user.id
    is_wife = Config.is_admin(user_id)
    is_husband = Config.is_husband(user_id)
    
    await callback.message.edit_text(
        text,
        reply_markup=get_main_menu_keyboard(is_wife, is_husband)
    )


@router.callback_query(F.data == "statistics")
async def callback_statistics(callback: CallbackQuery):
    """Показать меню статистики"""
    if not Config.is_admin(callback.from_user.id):
        await callback.answer("У вас нет прав для просмотра статистики", show_alert=True)
        return
    
    await callback.message.edit_text(
        "📊 Выберите период для статистики:",
        reply_markup=get_statistics_period_keyboard()
    )


@router.callback_query(F.data.startswith("stats_"))
async def callback_show_statistics(callback: CallbackQuery):
    """Показать статистику за период"""
    if not Config.is_admin(callback.from_user.id):
        await callback.answer("У вас нет прав", show_alert=True)
        return
    
    period = callback.data.split("_")[1]
    db = get_db()
    
    stats = await db.get_statistics()
    
    text = "📊 *Статистика использования:*\n\n"
    text += f"📋 Всего блюд в меню: {stats['total_dishes']}\n"
    text += f"📅 Выбрано меню: {stats['total_menus']} дней\n\n"
    
    if stats['popular_dishes']:
        text += "*🏆 Популярные блюда:*\n"
        for i, dish in enumerate(stats['popular_dishes'], 1):
            text += f"{i}. {dish['name']} - {dish['count']} раз\n"
    
    await callback.message.edit_text(
        text,
        reply_markup=get_back_keyboard()
    )


@router.callback_query(F.data == "cancel_action")
async def callback_cancel_action(callback: CallbackQuery, state: FSMContext):
    """Отмена текущего действия"""
    await state.clear()
    
    user_id = callback.from_user.id
    is_wife = Config.is_admin(user_id)
    is_husband = Config.is_husband(user_id)
    
    await callback.message.edit_text(
        "❌ Действие отменено",
        reply_markup=get_main_menu_keyboard(is_wife, is_husband)
    )


@router.callback_query(F.data == "none")
async def callback_none(callback: CallbackQuery):
    """Заглушка для неактивных кнопок"""
    await callback.answer()


def register_handlers(dp):
    """Регистрация хендлеров в диспетчере"""
    dp.include_router(router)