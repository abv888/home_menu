"""
Хендлеры для управления меню (функционал жены)
"""

import logging
from datetime import datetime

from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.filters import StateFilter

from app.config import Config
from app.database import get_db
from app.states import MenuManagementStates, MenuConfirmationStates
from app.keyboards import (
    get_category_management_keyboard,
    get_dishes_management_keyboard,
    get_dish_actions_keyboard,
    get_confirmation_requirement_keyboard,
    get_dish_confirmation_keyboard,
    get_yes_no_keyboard,
    get_cancel_keyboard,
    get_back_keyboard,
    get_main_menu_keyboard
)
from utils.messages import MESSAGES

logger = logging.getLogger(__name__)
router = Router()


# === Управление меню ===

@router.callback_query(F.data == "manage_menu")
async def manage_menu(callback: CallbackQuery):
    """Начало управления меню"""
    if not Config.is_admin(callback.from_user.id):
        await callback.answer("У вас нет прав для управления меню", show_alert=True)
        return
    
    db = get_db()
    categories = await db.get_categories()
    
    await callback.message.edit_text(
        "📝 *Управление меню*\n\nВыберите категорию для редактирования:",
        reply_markup=await get_category_management_keyboard(categories)
    )


@router.callback_query(F.data.startswith("category_"))
async def show_category_dishes(callback: CallbackQuery):
    """Показать блюда в категории"""
    if not Config.is_admin(callback.from_user.id):
        await callback.answer("У вас нет прав", show_alert=True)
        return
    
    category_id = int(callback.data.split("_")[1])
    db = get_db()
    
    categories = await db.get_categories()
    category = next((c for c in categories if c['id'] == category_id), None)
    
    if not category:
        await callback.answer("Категория не найдена", show_alert=True)
        return
    
    dishes = await db.get_dishes_by_category(category_id)
    
    emoji = category.get('emoji', '🍽')
    text = f"{emoji} *{category['name']}*\n\n"
    
    if dishes:
        text += "Блюда в этой категории:\n"
        for i, dish in enumerate(dishes, 1):
            icon = "⚠️" if dish.get('needs_confirmation') else "✅"
            text += f"{i}. {icon} {dish['name']}\n"
    else:
        text += "_В этой категории пока нет блюд_"
    
    await callback.message.edit_text(
        text,
        reply_markup=await get_dishes_management_keyboard(category_id, dishes)
    )


@router.callback_query(F.data.startswith("dish_"))
async def show_dish_details(callback: CallbackQuery):
    """Показать детали блюда"""
    if not Config.is_admin(callback.from_user.id):
        await callback.answer("У вас нет прав", show_alert=True)
        return
    
    dish_id = int(callback.data.split("_")[1])
    db = get_db()
    
    dish = await db.get_dish_by_id(dish_id)
    if not dish:
        await callback.answer("Блюдо не найдено", show_alert=True)
        return
    
    text = f"🍽 *{dish['name']}*\n\n"
    text += f"📝 {dish['description']}\n\n"
    
    if dish['needs_confirmation']:
        text += f"⚠️ _Требует уточнения наличия за {dish['days_before']} дня_\n\n"
    
    text += "Выберите действие:"
    
    # Находим category_id для кнопки "Назад"
    categories = await db.get_categories()
    category = next((c for c in categories if c['name'] == dish['category']), None)
    category_id = category['id'] if category else 1
    
    await callback.message.edit_text(
        text,
        reply_markup=get_dish_actions_keyboard(dish_id, category_id)
    )


# === Добавление блюда ===

@router.callback_query(F.data.startswith("add_dish_"))
async def start_add_dish(callback: CallbackQuery, state: FSMContext):
    """Начало добавления блюда"""
    if not Config.is_admin(callback.from_user.id):
        await callback.answer("У вас нет прав", show_alert=True)
        return
    
    category_id = int(callback.data.split("_")[2])
    await state.update_data(category_id=category_id, action="add")
    await state.set_state(MenuManagementStates.entering_dish_name)
    
    await callback.message.edit_text(
        "➕ *Добавление нового блюда*\n\n"
        "Введите название блюда (до 100 символов):",
        reply_markup=get_cancel_keyboard()
    )


@router.message(MenuManagementStates.entering_dish_name)
async def process_dish_name(message: Message, state: FSMContext):
    """Обработка названия блюда"""
    name = message.text.strip()
    
    # Валидация
    valid, error = Config.validate_dish_name(name)
    if not valid:
        await message.answer(f"❌ {error}\n\nПопробуйте еще раз:")
        return
    
    await state.update_data(dish_name=name)
    await state.set_state(MenuManagementStates.entering_dish_description)
    
    await message.answer(
        f"✅ Название: *{name}*\n\n"
        "Теперь введите описание блюда (до 500 символов):",
        reply_markup=get_cancel_keyboard()
    )


@router.message(MenuManagementStates.entering_dish_description)
async def process_dish_description(message: Message, state: FSMContext):
    """Обработка описания блюда"""
    description = message.text.strip()
    
    # Валидация
    valid, error = Config.validate_dish_description(description)
    if not valid:
        await message.answer(f"❌ {error}\n\nПопробуйте еще раз:")
        return
    
    await state.update_data(dish_description=description)
    await state.set_state(MenuManagementStates.confirming_dish_availability)
    
    # Проверяем, есть ли упоминание о необходимости уточнения
    needs_confirmation = any(
        keyword in description.lower() 
        for keyword in ["наличие", "уточнять", "за 2 дня", "за два дня"]
    )
    
    if needs_confirmation:
        await message.answer(
            "⚠️ В описании упоминается необходимость уточнения.\n"
            "Это блюдо требует подтверждения наличия?",
            reply_markup=get_yes_no_keyboard(
                "confirm_needs_check",
                "confirm_always_available"
            )
        )
    else:
        # Сразу сохраняем блюдо
        await save_new_dish(message, state, False)


@router.callback_query(F.data == "confirm_needs_check")
async def confirm_needs_check(callback: CallbackQuery, state: FSMContext):
    """Подтверждение необходимости проверки наличия"""
    await save_new_dish(callback.message, state, True)


@router.callback_query(F.data == "confirm_always_available")
async def confirm_always_available(callback: CallbackQuery, state: FSMContext):
    """Подтверждение постоянной доступности"""
    await save_new_dish(callback.message, state, False)


async def save_new_dish(message: Message, state: FSMContext, needs_confirmation: bool):
    """Сохранение нового блюда в БД"""
    data = await state.get_data()
    db = get_db()
    
    dish_id = await db.add_dish(
        category_id=data['category_id'],
        name=data['dish_name'],
        description=data['dish_description'],
        needs_confirmation=needs_confirmation,
        days_before=2 if needs_confirmation else 0
    )
    
    await state.clear()
    
    emoji = "⚠️" if needs_confirmation else "✅"
    await message.edit_text(
        f"{emoji} Блюдо *{data['dish_name']}* успешно добавлено!\n\n"
        f"{'_Требует уточнения наличия за 2 дня_' if needs_confirmation else '_Всегда доступно_'}",
        reply_markup=get_back_keyboard(f"category_{data['category_id']}")
    )


# === Редактирование блюда ===

@router.callback_query(F.data.startswith("edit_dish_"))
async def start_edit_dish(callback: CallbackQuery, state: FSMContext):
    """Начало редактирования блюда"""
    if not Config.is_admin(callback.from_user.id):
        await callback.answer("У вас нет прав", show_alert=True)
        return
    
    dish_id = int(callback.data.split("_")[2])
    db = get_db()
    
    dish = await db.get_dish_by_id(dish_id)
    if not dish:
        await callback.answer("Блюдо не найдено", show_alert=True)
        return
    
    await state.update_data(
        dish_id=dish_id,
        action="edit",
        old_name=dish['name'],
        old_description=dish['description']
    )
    await state.set_state(MenuManagementStates.editing_dish_name)
    
    await callback.message.edit_text(
        f"✏️ *Редактирование блюда*\n\n"
        f"Текущее название: {dish['name']}\n\n"
        f"Введите новое название или отправьте точку (.) чтобы оставить без изменений:",
        reply_markup=get_cancel_keyboard()
    )


@router.message(MenuManagementStates.editing_dish_name)
async def process_edit_name(message: Message, state: FSMContext):
    """Обработка нового названия при редактировании"""
    data = await state.get_data()
    
    if message.text.strip() == ".":
        new_name = data['old_name']
    else:
        new_name = message.text.strip()
        valid, error = Config.validate_dish_name(new_name)
        if not valid:
            await message.answer(f"❌ {error}\n\nПопробуйте еще раз:")
            return
    
    await state.update_data(new_name=new_name)
    await state.set_state(MenuManagementStates.editing_dish_description)
    
    await message.answer(
        f"✅ Название: *{new_name}*\n\n"
        f"Текущее описание: {data['old_description']}\n\n"
        f"Введите новое описание или отправьте точку (.) чтобы оставить без изменений:",
        reply_markup=get_cancel_keyboard()
    )


@router.message(MenuManagementStates.editing_dish_description)
async def process_edit_description(message: Message, state: FSMContext):
    """Обработка нового описания при редактировании"""
    data = await state.get_data()
    
    if message.text.strip() == ".":
        new_description = data['old_description']
    else:
        new_description = message.text.strip()
        valid, error = Config.validate_dish_description(new_description)
        if not valid:
            await message.answer(f"❌ {error}\n\nПопробуйте еще раз:")
            return
    
    db = get_db()
    await db.update_dish(
        dish_id=data['dish_id'],
        name=data['new_name'],
        description=new_description
    )
    
    await state.clear()
    
    await message.answer(
        f"✅ Блюдо успешно обновлено!\n\n"
        f"*{data['new_name']}*\n"
        f"{new_description}",
        reply_markup=get_back_keyboard("manage_menu")
    )


# === Удаление блюда ===

@router.callback_query(F.data.startswith("delete_dish_"))
async def confirm_delete_dish(callback: CallbackQuery, state: FSMContext):
    """Подтверждение удаления блюда"""
    if not Config.is_admin(callback.from_user.id):
        await callback.answer("У вас нет прав", show_alert=True)
        return
    
    dish_id = int(callback.data.split("_")[2])
    db = get_db()
    
    dish = await db.get_dish_by_id(dish_id)
    if not dish:
        await callback.answer("Блюдо не найдено", show_alert=True)
        return
    
    await state.update_data(dish_id=dish_id, dish_name=dish['name'])
    
    await callback.message.edit_text(
        f"⚠️ *Подтверждение удаления*\n\n"
        f"Вы действительно хотите удалить блюдо:\n"
        f"*{dish['name']}*?",
        reply_markup=get_yes_no_keyboard(
            f"confirm_delete_{dish_id}",
            "manage_menu"
        )
    )


@router.callback_query(F.data.startswith("confirm_delete_"))
async def execute_delete_dish(callback: CallbackQuery, state: FSMContext):
    """Выполнение удаления блюда"""
    dish_id = int(callback.data.split("_")[2])
    data = await state.get_data()
    
    db = get_db()
    await db.delete_dish(dish_id)
    
    await state.clear()
    
    await callback.message.edit_text(
        f"✅ Блюдо *{data.get('dish_name', 'Неизвестное')}* удалено",
        reply_markup=get_back_keyboard("manage_menu")
    )


# === Показать все блюда ===

@router.callback_query(F.data == "show_all_dishes")
async def show_all_dishes(callback: CallbackQuery):
    """Показать все блюда по категориям"""
    if not Config.is_admin(callback.from_user.id):
        await callback.answer("У вас нет прав", show_alert=True)
        return
    
    db = get_db()
    categories = await db.get_categories()
    
    text = "📚 *Все блюда в меню:*\n\n"
    total_dishes = 0
    
    for category in categories:
        dishes = await db.get_dishes_by_category(category['id'])
        if not dishes:
            continue
        
        emoji = category.get('emoji', '🍽')
        text += f"{emoji} *{category['name']}:*\n"
        
        for dish in dishes:
            total_dishes += 1
            icon = "⚠️" if dish.get('needs_confirmation') else "•"
            text += f"  {icon} {dish['name']}\n"
        
        text += "\n"
    
    text += f"_Всего блюд: {total_dishes}_"
    
    # Если текст слишком длинный, разбиваем на части
    if len(text) > 3500:
        # Отправляем первое сообщение
        await callback.message.edit_text(text[:3500] + "...")
        # Отправляем продолжение
        await callback.message.answer(
            "..." + text[3500:],
            reply_markup=get_main_menu_keyboard(True, False)
        )
    else:
        await callback.message.edit_text(
            text,
            reply_markup=get_main_menu_keyboard(True, False)
        )


# === Подтверждение меню ===

@router.callback_query(F.data == "pending_confirmations")
async def show_pending_confirmations(callback: CallbackQuery):
    """Показать меню, ожидающие подтверждения"""
    if not Config.is_admin(callback.from_user.id):
        await callback.answer("У вас нет прав", show_alert=True)
        return
    
    db = get_db()
    
    # Проверяем ближайшие 3 дня
    from datetime import datetime, timedelta
    
    text = "✅ *Меню для подтверждения:*\n\n"
    has_pending = False
    
    for i in range(3):
        date = datetime.now() + timedelta(days=i)
        date_str = date.strftime("%Y-%m-%d")
        date_formatted = date.strftime("%d.%m.%Y")
        
        items = await db.get_menu_for_confirmation(date_str)
        
        if items:
            has_pending = True
            text += f"📅 *{date_formatted}:*\n"
            
            for item in items:
                text += f"  • {item['category']}: {item['dish']}\n"
                if item['alternative']:
                    text += f"    _Альтернатива: {item['alternative']}_\n"
            
            from aiogram.utils.keyboard import InlineKeyboardBuilder
            builder = InlineKeyboardBuilder()
            builder.button(
                text=f"✅ Подтвердить меню на {date_formatted}",
                callback_data=f"start_confirmation_{date_str}"
            )
            
            await callback.message.answer(text, reply_markup=builder.as_markup())
            text = ""
    
    if not has_pending:
        await callback.message.edit_text(
            "✅ Нет меню, требующих подтверждения",
            reply_markup=get_main_menu_keyboard(True, False)
        )


@router.callback_query(F.data.startswith("start_confirmation_"))
async def start_menu_confirmation(callback: CallbackQuery, state: FSMContext):
    """Начало процесса подтверждения меню"""
    if not Config.is_admin(callback.from_user.id):
        await callback.answer("У вас нет прав", show_alert=True)
        return
    
    date = callback.data.split("_")[2]
    db = get_db()
    
    items = await db.get_menu_for_confirmation(date)
    
    if not items:
        await callback.message.edit_text(
            "✅ Все блюда уже подтверждены!",
            reply_markup=get_main_menu_keyboard(True, False)
        )
        return
    
    await state.update_data(
        confirmation_date=date,
        confirmation_items=items,
        current_index=0,
        confirmations={}
    )
    await state.set_state(MenuConfirmationStates.selecting_final_dishes)
    
    await show_next_confirmation_item(callback.message, state)


async def show_next_confirmation_item(message: Message, state: FSMContext):
    """Показать следующее блюдо для подтверждения"""
    data = await state.get_data()
    items = data['confirmation_items']
    index = data['current_index']
    
    if index >= len(items):
        # Все подтверждено, сохраняем
        await finalize_confirmation(message, state)
        return
    
    item = items[index]
    
    text = (
        f"⚠️ *Подтверждение наличия* ({index + 1}/{len(items)})\n\n"
        f"🍽 *{item['category']}*\n\n"
        f"Основное блюдо: *{item['dish']}*\n"
        f"Альтернатива: *{item['alternative']}*\n\n"
        f"Что будем готовить?"
    )
    
    await message.edit_text(
        text,
        reply_markup=get_dish_confirmation_keyboard(
            item['category_id'],
            item['dish'],
            item['alternative']
        )
    )


@router.callback_query(F.data.startswith("confirm_main_") | F.data.startswith("confirm_alt_"))
async def process_dish_confirmation(callback: CallbackQuery, state: FSMContext):
    """Обработка выбора блюда при подтверждении"""
    data = await state.get_data()
    
    parts = callback.data.split("_")
    use_alternative = parts[1] == "alt"
    category_id = int(parts[2])
    
    # Сохраняем выбор
    confirmations = data.get('confirmations', {})
    confirmations[category_id] = use_alternative
    
    # Переходим к следующему
    await state.update_data(
        confirmations=confirmations,
        current_index=data['current_index'] + 1
    )
    
    await show_next_confirmation_item(callback.message, state)


async def finalize_confirmation(message: Message, state: FSMContext):
    """Финализация подтверждения меню"""
    data = await state.get_data()
    date = data['confirmation_date']
    confirmations = data['confirmations']
    
    db = get_db()
    await db.confirm_menu(date, confirmations)
    
    # Отправляем уведомление мужу
    from app.bot import bot
    date_formatted = datetime.strptime(date, "%Y-%m-%d").strftime("%d.%m.%Y")
    
    menu = await db.get_selected_menu(date)
    
    text = f"✅ *Меню на {date_formatted} подтверждено!*\n\n"
    
    for item in menu:
        emoji = item.get('emoji', '🍽')
        text += f"{emoji} *{item['category']}:*\n"
        text += f"• {item.get('final_dish') or item['dish']}\n\n"
    
    await bot.send_message(Config.HUSBAND_USER_ID, text)
    
    await state.clear()
    
    await message.edit_text(
        f"✅ Меню на {date_formatted} подтверждено и отправлено мужу!",
        reply_markup=get_main_menu_keyboard(True, False)
    )


def register_handlers(dp):
    """Регистрация хендлеров в диспетчере"""
    dp.include_router(router)