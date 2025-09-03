"""
FSM состояния для управления диалогами
"""

from aiogram.fsm.state import State, StatesGroup


class MenuManagementStates(StatesGroup):
    """Состояния для управления меню (для жены)"""
    
    # Выбор категории
    selecting_category = State()
    
    # Добавление блюда
    adding_dish_category = State()
    entering_dish_name = State()
    entering_dish_description = State()
    confirming_dish_availability = State()
    
    # Редактирование блюда
    editing_dish = State()
    editing_dish_name = State()
    editing_dish_description = State()
    
    # Удаление блюда
    confirming_deletion = State()
    
    # Управление категориями
    managing_categories = State()
    adding_category_name = State()
    adding_category_emoji = State()
    editing_category = State()


class MenuSelectionStates(StatesGroup):
    """Состояния для выбора меню (для мужа)"""
    
    # Процесс выбора
    selecting_date = State()
    selecting_breakfast = State()
    selecting_lunch = State()
    selecting_dinner = State()
    selecting_dessert = State()
    
    # Выбор альтернатив
    selecting_alternative = State()
    
    # Подтверждение выбора
    reviewing_selection = State()
    confirming_selection = State()


class MenuConfirmationStates(StatesGroup):
    """Состояния для подтверждения меню (для жены)"""
    
    # Просмотр выбранного меню
    reviewing_menu = State()
    
    # Подтверждение наличия блюд
    confirming_availability = State()
    selecting_final_dishes = State()
    
    # Финальное подтверждение
    final_confirmation = State()


class SettingsStates(StatesGroup):
    """Состояния для настроек"""
    
    # Изменение времени уведомлений
    changing_notification_time = State()
    
    # Настройка дней для уточнения
    changing_confirmation_days = State()


class StatisticsStates(StatesGroup):
    """Состояния для просмотра статистики"""
    
    # Выбор периода
    selecting_period = State()
    
    # Просмотр статистики
    viewing_statistics = State()