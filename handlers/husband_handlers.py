"""
Хендлеры для выбора меню (функционал мужа)
"""

import logging
from datetime import datetime, timedelta

from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext

from app.config import Config
from app.database import get_db
from app.states import MenuSelectionStates
from app.keyboards import (
    get_menu_selection_keyboard,
    get_alternative_selection_keyboard,
    get_selection_review_keyboard,
    get_main_menu_keyboard,
    get_back_keyboard
)
from app.scheduler import send_reminder_notification
from utils.messages import MESSAGES

logger = logging.getLogger(__name__)
router = Router()


@router.callback_query(F.data == "select_tomorrow_menu")
async def select_tomorrow_menu(callback: CallbackQuery, state: FSMContext):
    """Начать выбор меню на завтра"""
    if not Config.is_husband(callback.from_user.id):
        await callback.answer("Только муж может выбирать меню", show_alert=True)
        return
    
    tomorrow = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d")
    await start_menu_selection(callback, state, tomorrow)


@router.callback_query(F.data.startswith("start_selection_"))
async def start_menu_selection(callback: CallbackQuery, state: FSMContext, date: str = None):
    """Начало процесса выбора меню"""
    if not Config.is_husband(callback.from_user.id):
        await callback.answer("Только муж может выбирать меню", show_alert=True)
        return
    
    if date is None:
        date = callback.data.split("_")[2]
    
    date_formatted = datetime.strptime(date, "%Y-%m-%d").strftime("%d.%m.%Y")
    
    # Проверяем, не выбрано ли уже меню
    db = get_db()
    existing_menu = await db.get_selected_menu(date)
    
    if existing_menu and all(item.get('confirmed') for item in existing_menu):
        await callback.message.edit_text(
            f"✅ Меню на {date_formatted} уже выбрано и подтверждено!",
            reply_markup=get_back_keyboard()
        )
        return
    
    # Получаем категории
    categories = await db.get_categories()
    
    await state.update_data(
        selection_date=date,
        categories=categories,
        current_category_index=0,
        selections={}
    )
    await state.set_state(MenuSelectionStates.selecting_breakfast)
    
    await callback.message.edit_text(
        f"🍽 *Выбор меню на {date_formatted}*\n\n"
        f"Давайте начнем с выбора блюд по категориям.\n"
        f"Для блюд с пометкой ⚠️ нужно будет выбрать альтернативу."
    )
    
    await show_category_selection(callback.message, state, 0)


async def show_category_selection(message: Message, state: FSMContext, category_index: int):
    """Показать выбор блюд для категории"""
    data = await state.get_data()
    categories = data['categories']
    
    if category_index >= len(categories):
        # Все категории выбраны
        await show_selection_summary(message, state)
        return
    
    category = categories[category_index]
    db = get_db()
    dishes = await db.get_dishes_by_category(category['id'])
    
    if not dishes:
        # Если в категории нет блюд, пропускаем
        await state.update_data(current_category_index=category_index + 1)
        await show_category_selection(message, state, category_index + 1)
        return
    
    emoji = category.get('emoji', '🍽')
    text = f"{emoji} *{category['name']}*\n\n"
    text += "Выберите блюдо:"
    
    # Проверяем, было ли уже выбрано блюдо для этой категории
    selections = data.get('selections', {})
    selected_dish_id = selections.get(category['id'], {}).get('dish_id')
    
    await message.edit_text(
        text,
        reply_markup=get_menu_selection_keyboard(
            category['name'],
            dishes,
            selected_dish_id
        )
    )


@router.callback_query(F.data.startswith("select_dish_"))
async def process_dish_selection(callback: CallbackQuery, state: FSMContext):
    """Обработка выбора блюда"""
    dish_id = int(callback.data.split("_")[2])
    
    data = await state.get_data()
    category_index = data['current_category_index']
    categories = data['categories']
    category = categories[category_index]
    
    db = get_db()
    dish = await db.get_dish_by_id(dish_id)
    
    # Сохраняем выбор
    selections = data.get('selections', {})
    selections[category['id']] = {
        'dish_id': dish_id,
        'dish_name': dish['name'],
        'needs_confirmation': dish['needs_confirmation']
    }
    
    await state.update_data(selections=selections)
    
    # Проверяем, нужна ли альтернатива
    if dish['needs_confirmation']:
        await request_alternative_dish(callback.message, state, category['id'], dish_id)
    else:
        # Переходим к следующей категории
        await state.update_data(current_category_index=category_index + 1)
        await show_category_selection(callback.message, state, category_index + 1)


async def request_alternative_dish(message: Message, state: FSMContext, category_id: int, selected_dish_id: int):
    """Запрос альтернативного блюда"""
    db = get_db()
    dishes = await db.get_dishes_by_category(category_id)
    
    # Фильтруем уже выбранное блюдо
    alternative_dishes = [d for d in dishes if d['id'] != selected_dish_id]
    
    if not alternative_dishes:
        # Если нет альтернатив, пропускаем
        data = await state.get_data()
        category_index = data['current_category_index']
        await state.update_data(current_category_index=category_index + 1)
        await show_category_selection(message, state, category_index + 1)
        return
    
    await message.edit_text(
        "⚠️ *Выберите альтернативу*\n\n"
        "Это блюдо требует уточнения наличия.\n"
        "Пожалуйста, выберите альтернативное блюдо на случай отсутствия:",
        reply_markup=get_alternative_selection_keyboard(alternative_dishes, selected_dish_id)
    )


@router.callback_query(F.data.startswith("alt_dish_"))
async def process_alternative_selection(callback: CallbackQuery, state: FSMContext):
    """Обработка выбора альтернативного блюда"""
    alt_dish_id = int(callback.data.split("_")[2])
    
    data = await state.get_data()
    category_index = data['current_category_index']
    categories = data['categories']
    category = categories[category_index]
    
    db = get_db()
    alt_dish = await db.get_dish_by_id(alt_dish_id)
    
    # Обновляем выбор с альтернативой
    selections = data['selections']
    selections[category['id']]['alternative_id'] = alt_dish_id
    selections[category['id']]['alternative_name'] = alt_dish['name']
    
    await state.update_data(
        selections=selections,
        current_category_index=category_index + 1
    )
    
    # Переходим к следующей категории
    await show_category_selection(callback.message, state, category_index + 1)


@router.callback_query(F.data == "skip_category")
async def skip_category(callback: CallbackQuery, state: FSMContext):
    """Пропустить выбор в категории"""
    data = await state.get_data()
    category_index = data['current_category_index']
    
    await state.update_data(current_category_index=category_index + 1)
    await show_category_selection(callback.message, state, category_index + 1)


async def show_selection_summary(message: Message, state: FSMContext):
    """Показать итоговый выбор для подтверждения"""
    data = await state.get_data()
    date = data['selection_date']
    date_formatted = datetime.strptime(date, "%Y-%m-%d").strftime("%d.%m.%Y")
    selections = data['selections']
    categories = data['categories']
    
    if not selections:
        await message.edit_text(
            "❌ Вы не выбрали ни одного блюда!",
            reply_markup=get_back_keyboard()
        )
        await state.clear()
        return
    
    text = f"📋 *Ваш выбор на {date_formatted}:*\n\n"
    
    for category in categories:
        if category['id'] in selections:
            selection = selections[category['id']]
            emoji = category.get('emoji', '🍽')
            
            text += f"{emoji} *{category['name']}:*\n"
            text += f"• {selection['dish_name']}\n"
            
            if selection.get('alternative_name'):
                text += f"  _Альтернатива: {selection['alternative_name']}_\n"
            
            text += "\n"
    
    text += "Проверьте выбор и подтвердите отправку жене."
    
    await message.edit_text(
        text,
        reply_markup=get_selection_review_keyboard(date)
    )


@router.callback_query(F.data.startswith("confirm_selection_"))
async def confirm_and_send_selection(callback: CallbackQuery, state: FSMContext):
    """Подтвердить выбор и отправить жене"""
    data = await state.get_data()
    date = data['selection_date']
    selections = data['selections']
    
    if not selections:
        await callback.answer("Нет выбранных блюд", show_alert=True)
        return
    
    db = get_db()
    
    # Сохраняем выбор в БД
    await db.save_selected_menu(date, selections)
    
    # Формируем сообщение для жены
    date_formatted = datetime.strptime(date, "%Y-%m-%d").strftime("%d.%m.%Y")
    
    text = f"📨 *Новое меню от мужа на {date_formatted}:*\n\n"
    
    needs_confirmation = False
    categories = data['categories']
    
    for category in categories:
        if category['id'] in selections:
            selection = selections[category['id']]
            emoji = category.get('emoji', '🍽')
            
            text += f"{emoji} *{category['name']}:*\n"
            text += f"• {selection['dish_name']}\n"
            
            if selection.get('needs_confirmation'):
                needs_confirmation = True
                if selection.get('alternative_name'):
                    text += f"  _⚠️ Альтернатива: {selection['alternative_name']}_\n"
            
            text += "\n"
    
    # Отправляем жене
    from app.bot import bot
    from aiogram.utils.keyboard import InlineKeyboardBuilder
    
    if needs_confirmation:
        text += "⚠️ *Некоторые блюда требуют подтверждения наличия*"
        
        builder = InlineKeyboardBuilder()
        builder.button(
            text="✅ Подтвердить наличие",
            callback_data=f"start_confirmation_{date}"
        )
        builder.button(
            text="📝 Изменить меню",
            callback_data=f"edit_menu_{date}"
        )
        
        await bot.send_message(
            Config.WIFE_USER_ID,
            text,
            reply_markup=builder.as_markup()
        )
    else:
        text += "✅ *Все блюда доступны без уточнения*"
        
        builder = InlineKeyboardBuilder()
        builder.button(
            text="✅ Подтвердить меню",
            callback_data=f"quick_confirm_{date}"
        )
        
        await bot.send_message(
            Config.WIFE_USER_ID,
            text,
            reply_markup=builder.as_markup()
        )
    
    await state.clear()
    
    await callback.message.edit_text(
        f"✅ *Меню отправлено жене!*\n\n"
        f"Ожидайте подтверждения.\n"
        f"Вы получите уведомление с финальным меню.",
        reply_markup=get_main_menu_keyboard(False, True)
    )


@router.callback_query(F.data.startswith("restart_selection_"))
async def restart_selection(callback: CallbackQuery, state: FSMContext):
    """Начать выбор заново"""
    date = callback.data.split("_")[2]
    await start_menu_selection(callback, state, date)


@router.callback_query(F.data == "cancel_selection")
async def cancel_selection(callback: CallbackQuery, state: FSMContext):
    """Отменить выбор меню"""
    await state.clear()
    
    await callback.message.edit_text(
        "❌ Выбор меню отменен",
        reply_markup=get_main_menu_keyboard(False, True)
    )


@router.callback_query(F.data.startswith("remind_later_"))
async def set_reminder(callback: CallbackQuery):
    """Установить напоминание через час"""
    date = callback.data.split("_")[2]
    
    # Планируем напоминание через час
    from datetime import datetime, timedelta
    from app.scheduler import scheduler
    
    run_time = datetime.now() + timedelta(hours=1)
    
    scheduler.add_job(
        send_reminder_notification,
        'date',
        run_date=run_time,
        args=[date],
        id=f"reminder_{date}_{run_time}",
        replace_existing=False
    )
    
    await callback.answer("⏰ Напомню через час!", show_alert=True)
    await callback.message.edit_text(
        "✅ Напоминание установлено!\n\n"
        "Я напомню вам о выборе меню через час.",
        reply_markup=get_back_keyboard()
    )


@router.callback_query(F.data.startswith("quick_confirm_"))
async def quick_confirm_menu(callback: CallbackQuery):
    """Быстрое подтверждение меню без изменений (для жены)"""
    if not Config.is_admin(callback.from_user.id):
        await callback.answer("У вас нет прав", show_alert=True)
        return
    
    date = callback.data.split("_")[2]
    date_formatted = datetime.strptime(date, "%Y-%m-%d").strftime("%d.%m.%Y")
    
    db = get_db()
    
    # Подтверждаем все блюда без изменений
    menu = await db.get_selected_menu(date)
    confirmations = {}
    
    for item in menu:
        # Для каждой категории подтверждаем основное блюдо
        # (use_alternative = False)
        confirmations[item['id']] = False
    
    await db.confirm_menu(date, confirmations)
    
    # Отправляем подтверждение мужу
    from app.bot import bot
    
    text = f"✅ *Меню на {date_formatted} подтверждено!*\n\n"
    
    for item in menu:
        emoji = item.get('emoji', '🍽')
        text += f"{emoji} *{item['category']}:*\n"
        text += f"• {item['dish']}\n\n"
    
    text += "_Все блюда в наличии. Приятного аппетита!_"
    
    await bot.send_message(Config.HUSBAND_USER_ID, text)
    
    await callback.message.edit_text(
        f"✅ Меню на {date_formatted} подтверждено и отправлено мужу!",
        reply_markup=get_main_menu_keyboard(True, False)
    )


def register_handlers(dp):
    """Регистрация хендлеров в диспетчере"""
    dp.include_router(router)