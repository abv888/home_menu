"""
Inline клавиатуры для бота
"""

from typing import List, Optional, Dict
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder

from app.config import Config


# === Главное меню ===

def get_main_menu_keyboard(is_wife: bool = False, is_husband: bool = False) -> InlineKeyboardMarkup:
    """Главное меню в зависимости от роли пользователя"""
    builder = InlineKeyboardBuilder()
    
    if is_wife:
        builder.button(text="📝 Управление меню", callback_data="manage_menu")
        builder.button(text="📋 Все блюда", callback_data="show_all_dishes")
        builder.button(text="✅ Подтверждения", callback_data="pending_confirmations")
        builder.button(text="📊 Статистика", callback_data="statistics")
    
    if is_husband:
        builder.button(text="🍽 Выбрать меню на завтра", callback_data="select_tomorrow_menu")
    
    # Общие кнопки
    builder.button(text="📅 Меню на завтра", callback_data="view_tomorrow_menu")
    builder.button(text="📆 Меню на неделю", callback_data="view_week_menu")
    
    if is_wife:
        builder.button(text="⚙️ Настройки", callback_data="settings")
    
    builder.button(text="ℹ️ Помощь", callback_data="help")
    
    builder.adjust(2, 2, 1)
    return builder.as_markup()


# === Управление меню (для жены) ===

async def get_category_management_keyboard(categories: List[Dict]) -> InlineKeyboardMarkup:
    """Клавиатура для управления категориями"""
    builder = InlineKeyboardBuilder()
    
    for cat in categories:
        emoji = cat.get('emoji', '🍽')
        name = cat['name']
        builder.button(
            text=f"{emoji} {name}",
            callback_data=f"category_{cat['id']}"
        )
    
    builder.button(text="➕ Добавить категорию", callback_data="add_category")
    builder.button(text="↩️ Главное меню", callback_data="main_menu")
    
    builder.adjust(1)
    return builder.as_markup()


async def get_dishes_management_keyboard(category_id: int, dishes: List[Dict]) -> InlineKeyboardMarkup:
    """Клавиатура для управления блюдами в категории"""
    builder = InlineKeyboardBuilder()
    
    for dish in dishes:
        name = dish['name']
        if len(name) > 30:
            name = name[:27] + "..."
        
        icon = "⚠️" if dish.get('needs_confirmation') else "✅"
        builder.button(
            text=f"{icon} {name}",
            callback_data=f"dish_{dish['id']}"
        )
    
    builder.button(text="➕ Добавить блюдо", callback_data=f"add_dish_{category_id}")
    builder.button(text="↩️ К категориям", callback_data="manage_menu")
    builder.button(text="🏠 Главное меню", callback_data="main_menu")
    
    # Размещаем блюда по 1 в ряд, кнопки управления по 2
    rows = [1] * len(dishes) + [1, 2]
    builder.adjust(*rows)
    
    return builder.as_markup()


def get_dish_actions_keyboard(dish_id: int, category_id: int) -> InlineKeyboardMarkup:
    """Клавиатура действий с блюдом"""
    builder = InlineKeyboardBuilder()
    
    builder.button(text="✏️ Редактировать", callback_data=f"edit_dish_{dish_id}")
    builder.button(text="🗑 Удалить", callback_data=f"delete_dish_{dish_id}")
    builder.button(text="↩️ Назад", callback_data=f"category_{category_id}")
    
    builder.adjust(2, 1)
    return builder.as_markup()


def get_confirmation_requirement_keyboard(dish_id: int) -> InlineKeyboardMarkup:
    """Клавиатура для выбора требования подтверждения"""
    builder = InlineKeyboardBuilder()
    
    builder.button(text="✅ Всегда доступно", callback_data=f"dish_available_{dish_id}")
    builder.button(text="⚠️ Требует уточнения", callback_data=f"dish_confirmation_{dish_id}")
    builder.button(text="❌ Отмена", callback_data="manage_menu")
    
    builder.adjust(1)
    return builder.as_markup()


# === Выбор меню (для мужа) ===

def get_menu_selection_keyboard(
    category: str,
    dishes: List[Dict],
    selected_dish_id: Optional[int] = None
) -> InlineKeyboardMarkup:
    """Клавиатура для выбора блюд"""
    builder = InlineKeyboardBuilder()
    
    for dish in dishes:
        name = dish['name']
        if len(name) > 35:
            name = name[:32] + "..."
        
        # Отмечаем выбранное блюдо
        if dish['id'] == selected_dish_id:
            name = f"✔️ {name}"
        elif dish.get('needs_confirmation'):
            name = f"⚠️ {name}"
        
        builder.button(
            text=name,
            callback_data=f"select_dish_{dish['id']}"
        )
    
    builder.button(text="⏭ Пропустить", callback_data="skip_category")
    builder.button(text="❌ Отмена", callback_data="cancel_selection")
    
    builder.adjust(1)
    return builder.as_markup()


def get_alternative_selection_keyboard(
    dishes: List[Dict],
    excluded_dish_id: int
) -> InlineKeyboardMarkup:
    """Клавиатура для выбора альтернативного блюда"""
    builder = InlineKeyboardBuilder()
    
    builder.row(
        InlineKeyboardButton(
            text="⚠️ Выберите альтернативу на случай отсутствия:",
            callback_data="none"
        )
    )
    
    for dish in dishes:
        if dish['id'] != excluded_dish_id:
            name = dish['name']
            if len(name) > 35:
                name = name[:32] + "..."
            
            builder.button(
                text=f"🔄 {name}",
                callback_data=f"alt_dish_{dish['id']}"
            )
    
    builder.button(text="❌ Отмена выбора", callback_data="cancel_selection")
    
    builder.adjust(1)
    return builder.as_markup()


def get_selection_review_keyboard(date: str) -> InlineKeyboardMarkup:
    """Клавиатура для просмотра и подтверждения выбора"""
    builder = InlineKeyboardBuilder()
    
    builder.button(text="✅ Отправить жене", callback_data=f"confirm_selection_{date}")
    builder.button(text="🔄 Изменить выбор", callback_data=f"restart_selection_{date}")
    builder.button(text="❌ Отмена", callback_data="main_menu")
    
    builder.adjust(1)
    return builder.as_markup()


# === Подтверждение меню (для жены) ===

def get_menu_confirmation_keyboard(date: str, has_alternatives: bool) -> InlineKeyboardMarkup:
    """Клавиатура для подтверждения меню женой"""
    builder = InlineKeyboardBuilder()
    
    if has_alternatives:
        builder.button(
            text="✅ Подтвердить наличие",
            callback_data=f"start_confirmation_{date}"
        )
    else:
        builder.button(
            text="✅ Подтвердить меню",
            callback_data=f"quick_confirm_{date}"
        )
    
    builder.button(text="📝 Изменить", callback_data=f"edit_menu_{date}")
    builder.button(text="❌ Отклонить", callback_data=f"reject_menu_{date}")
    builder.button(text="↩️ Главное меню", callback_data="main_menu")
    
    builder.adjust(1)
    return builder.as_markup()


def get_dish_confirmation_keyboard(
    category_id: int,
    main_dish: str,
    alternative_dish: str
) -> InlineKeyboardMarkup:
    """Клавиатура для выбора между основным и альтернативным блюдом"""
    builder = InlineKeyboardBuilder()
    
    builder.button(
        text=f"✅ {main_dish[:30]}",
        callback_data=f"confirm_main_{category_id}"
    )
    builder.button(
        text=f"🔄 {alternative_dish[:30]}",
        callback_data=f"confirm_alt_{category_id}"
    )
    
    builder.adjust(1)
    return builder.as_markup()


# === Навигация ===

def get_back_keyboard(callback_data: str = "main_menu") -> InlineKeyboardMarkup:
    """Простая клавиатура с кнопкой назад"""
    builder = InlineKeyboardBuilder()
    builder.button(text="↩️ Назад", callback_data=callback_data)
    return builder.as_markup()


def get_cancel_keyboard() -> InlineKeyboardMarkup:
    """Клавиатура отмены действия"""
    builder = InlineKeyboardBuilder()
    builder.button(text="❌ Отмена", callback_data="cancel_action")
    return builder.as_markup()


def get_yes_no_keyboard(yes_callback: str, no_callback: str) -> InlineKeyboardMarkup:
    """Клавиатура Да/Нет"""
    builder = InlineKeyboardBuilder()
    builder.button(text="✅ Да", callback_data=yes_callback)
    builder.button(text="❌ Нет", callback_data=no_callback)
    builder.adjust(2)
    return builder.as_markup()


# === Настройки ===

def get_settings_keyboard() -> InlineKeyboardMarkup:
    """Клавиатура настроек"""
    builder = InlineKeyboardBuilder()
    
    builder.button(text="⏰ Время уведомлений", callback_data="setting_notification_time")
    builder.button(text="📅 Дни для уточнения", callback_data="setting_confirmation_days")
    builder.button(text="🔔 Тестовое уведомление", callback_data="setting_test_notification")
    builder.button(text="💾 Резервная копия", callback_data="setting_backup")
    builder.button(text="🗑 Очистка старых данных", callback_data="setting_cleanup")
    builder.button(text="↩️ Главное меню", callback_data="main_menu")
    
    builder.adjust(2, 2, 1, 1)
    return builder.as_markup()


# === Статистика ===

def get_statistics_period_keyboard() -> InlineKeyboardMarkup:
    """Клавиатура выбора периода для статистики"""
    builder = InlineKeyboardBuilder()
    
    builder.button(text="📊 За неделю", callback_data="stats_week")
    builder.button(text="📊 За месяц", callback_data="stats_month")
    builder.button(text="📊 За все время", callback_data="stats_all")
    builder.button(text="↩️ Главное меню", callback_data="main_menu")
    
    builder.adjust(1)
    return builder.as_markup()


# === Пагинация ===

def get_pagination_keyboard(
    current_page: int,
    total_pages: int,
    callback_prefix: str
) -> InlineKeyboardMarkup:
    """Клавиатура для пагинации"""
    builder = InlineKeyboardBuilder()
    
    buttons = []
    
    # Кнопка "Назад"
    if current_page > 1:
        buttons.append(
            InlineKeyboardButton(
                text="◀️",
                callback_data=f"{callback_prefix}_page_{current_page - 1}"
            )
        )
    
    # Текущая страница
    buttons.append(
        InlineKeyboardButton(
            text=f"{current_page}/{total_pages}",
            callback_data="none"
        )
    )
    
    # Кнопка "Вперед"
    if current_page < total_pages:
        buttons.append(
            InlineKeyboardButton(
                text="▶️",
                callback_data=f"{callback_prefix}_page_{current_page + 1}"
            )
        )
    
    builder.row(*buttons)
    builder.row(
        InlineKeyboardButton(text="↩️ Назад", callback_data="main_menu")
    )
    
    return builder.as_markup()