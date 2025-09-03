"""
Модуль работы с базой данных
SQLite для хранения меню и выборов
"""

import sqlite3
import json
import logging
from typing import List, Dict, Optional, Any
from datetime import datetime, date
from pathlib import Path

logger = logging.getLogger(__name__)


class Database:
    """Класс для работы с базой данных"""
    
    def __init__(self, db_path: str):
        self.db_path = db_path
        self.init_db()
        self.populate_initial_menu()
    
    def init_db(self):
        """Инициализация базы данных и создание таблиц"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            # Таблица категорий
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS categories (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT UNIQUE NOT NULL,
                    emoji TEXT DEFAULT '🍽',
                    order_position INTEGER DEFAULT 0,
                    is_active BOOLEAN DEFAULT 1,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # Таблица блюд
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS dishes (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    category_id INTEGER NOT NULL,
                    name TEXT NOT NULL,
                    description TEXT,
                    needs_confirmation BOOLEAN DEFAULT 0,
                    days_before INTEGER DEFAULT 0,
                    is_active BOOLEAN DEFAULT 1,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (category_id) REFERENCES categories(id) ON DELETE CASCADE
                )
            ''')
            
            # Таблица выбранных меню
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS selected_menus (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    date TEXT NOT NULL,
                    category_id INTEGER NOT NULL,
                    dish_id INTEGER NOT NULL,
                    alternative_dish_id INTEGER,
                    final_dish_id INTEGER,
                    confirmed BOOLEAN DEFAULT 0,
                    confirmed_at TIMESTAMP,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (category_id) REFERENCES categories(id),
                    FOREIGN KEY (dish_id) REFERENCES dishes(id),
                    FOREIGN KEY (alternative_dish_id) REFERENCES dishes(id),
                    FOREIGN KEY (final_dish_id) REFERENCES dishes(id),
                    UNIQUE(date, category_id)
                )
            ''')
            
            # Таблица истории изменений
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS menu_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    date TEXT NOT NULL,
                    action TEXT NOT NULL,
                    user_id INTEGER,
                    details TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # Создание индексов для оптимизации
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_dishes_category ON dishes(category_id)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_selected_date ON selected_menus(date)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_history_date ON menu_history(date)')
            
            conn.commit()
            logger.info("База данных инициализирована")
    
    def populate_initial_menu(self):
        """Заполнение начальными данными меню"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            # Проверяем, есть ли уже данные
            cursor.execute("SELECT COUNT(*) FROM categories")
            if cursor.fetchone()[0] > 0:
                logger.info("База данных уже содержит данные")
                return
            
            # Добавляем категории
            categories = [
                ("Завтраки", "🍳", 1),
                ("Обеды", "🍲", 2),
                ("Ужины", "🍖", 3),
                ("Десерты", "🍰", 4)
            ]
            
            cursor.executemany(
                "INSERT INTO categories (name, emoji, order_position) VALUES (?, ?, ?)",
                categories
            )
            
            # Получаем ID категорий
            cursor.execute("SELECT id, name FROM categories")
            cat_ids = {name: id for id, name in cursor.fetchall()}
            
            # Добавляем блюда
            dishes = [
                # Завтраки
                (cat_ids["Завтраки"], "Яичница / скрэмбл / омлет / варёные яйца", 
                 "Нежный скрэмбл, сытный омлет или солнечная глазунья с мортаделлой, куриными сосисками или креветками.", 0, 0),
                (cat_ids["Завтраки"], "Роти с творожным сыром и начинкой", 
                 "Тёплая лепёшка с нежным сыром, мортаделлой или креветками; для большей сытости можно добавить яйцо.", 0, 0),
                (cat_ids["Завтраки"], "Гранола с фруктами и йогуртом", 
                 "Хрустящая гранола с фруктами или ягодами, заправленная густым йогуртом.", 0, 0),
                (cat_ids["Завтраки"], "Брускетта с авокадо и курицей/креветками", 
                 "Хрустящий хлеб с нежным авокадо и белковым дополнением.", 0, 0),
                (cat_ids["Завтраки"], "Менемен", 
                 "Турецкое блюдо: яйца, томящиеся в соусе из помидоров, сладкого перца и специй.", 0, 0),
                (cat_ids["Завтраки"], "Сырники с ягодным соусом", 
                 "Золотистые творожные лепёшки с нежным ягодным соусом.", 0, 0),
                (cat_ids["Завтраки"], "Шакшука", 
                 "Яйца в пряном томатном соусе с перцем и зеленью.", 0, 0),
                (cat_ids["Завтраки"], "Овсянка с фруктами", 
                 "Кремовая овсянка с кусочками свежих фруктов.", 0, 0),
                
                # Обеды - Салаты и Супы
                (cat_ids["Обеды"], "Овощной салат", 
                 "Лёгкий и свежий микс из огурцов, помидоров и зелени.", 0, 0),
                (cat_ids["Обеды"], "Салат с хрустящими баклажанами", 
                 "Нежные баклажаны с румяной корочкой в ароматной заправке.", 0, 0),
                (cat_ids["Обеды"], "Греческий салат", 
                 "Сочетание свежих овощей, брынзы, оливок и оливкового масла.", 0, 0),
                (cat_ids["Обеды"], "Салат с курицей и авокадо", 
                 "Белковый салат с кусочками курицы, авокадо и лимонной заправкой.", 0, 0),
                (cat_ids["Обеды"], "Борщ с говядиной", 
                 "Классический украинский борщ с мясом, свеклой и сметаной.", 0, 0),
                (cat_ids["Обеды"], "Куриный суп с фрикадельками", 
                 "Лёгкий и сытный бульон с нежными куриными фрикадельками.", 0, 0),
                (cat_ids["Обеды"], "Солянка", 
                 "Ароматный суп с копчёностями, солёными огурцами и сметаной.", 0, 0),
                (cat_ids["Обеды"], "Картофельный крем-суп", 
                 "Нежный суп-пюре из картофеля с мягкой сливочной текстурой.", 0, 0),
                
                # Ужины - Вторые блюда
                (cat_ids["Ужины"], "Соус с говядиной/курицей и овощами", 
                 "Сытное мясо с овощами в густом соусе.", 0, 0),
                (cat_ids["Ужины"], "Котлеты куриные с кабачком", 
                 "Нежные и сочные котлеты с добавлением кабачка.", 0, 0),
                (cat_ids["Ужины"], "Куриные грудки в сливочно-чесночном маринаде", 
                 "Запечённые с овощами в духовке до золотистой корочки.", 0, 0),
                (cat_ids["Ужины"], "Плов с бараниной/курицей", 
                 "Ароматный рис с мясом, морковью и специями.", 0, 0),
                (cat_ids["Ужины"], "Чахохбили", 
                 "Традиционное грузинское блюдо из курицы в соусе из помидоров и специй.", 0, 0),
                (cat_ids["Ужины"], "Оджахури", 
                 "Грузинское блюдо из картофеля и мяса, обжаренных с луком.", 0, 0),
                (cat_ids["Ужины"], "Азу по-татарски", 
                 "Тушёное мясо с картофелем, огурцами и томатным соусом.", 0, 0),
                (cat_ids["Ужины"], "Запечённый лосось с рисом", 
                 "Нежное филе лосося с лимоном, запечённое и поданное с рисом.", 0, 0),
                (cat_ids["Ужины"], "Долма с говядиной", 
                 "Виноградные листья, фаршированные мясом и рисом. ⚠ Наличие уточнять за 2 дня.", 1, 2),
                (cat_ids["Ужины"], "Паста с курицей в сливках и песто", 
                 "Нежная паста с курицей, ароматным соусом песто и сливками.", 0, 0),
                (cat_ids["Ужины"], "Фаршированные перцы", 
                 "Перцы, наполненные мясом и рисом в томатном соусе. ⚠ Наличие уточнять за 2 дня.", 1, 2),
                
                # Десерты
                (cat_ids["Десерты"], "Шарлотка", 
                 "Домашний пирог с яблоками, ароматный и уютный.", 0, 0),
                (cat_ids["Десерты"], "Блины", 
                 "Тонкие золотистые блины — можно подать со сметаной, мёдом или ягодами.", 0, 0),
                (cat_ids["Десерты"], "Тарт татен с яблоками", 
                 "Французский пирог с карамелизированными яблоками.", 0, 0),
            ]
            
            cursor.executemany('''
                INSERT INTO dishes (category_id, name, description, needs_confirmation, days_before) 
                VALUES (?, ?, ?, ?, ?)
            ''', dishes)
            
            conn.commit()
            logger.info("База данных заполнена начальными данными")
    
    # === Методы для работы с категориями ===
    
    async def get_categories(self, active_only: bool = True) -> List[Dict[str, Any]]:
        """Получение списка категорий"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            query = "SELECT id, name, emoji, order_position FROM categories"
            if active_only:
                query += " WHERE is_active = 1"
            query += " ORDER BY order_position"
            
            cursor.execute(query)
            return [
                {
                    "id": row[0],
                    "name": row[1],
                    "emoji": row[2],
                    "order": row[3]
                }
                for row in cursor.fetchall()
            ]
    
    async def add_category(self, name: str, emoji: str = "🍽") -> int:
        """Добавление новой категории"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO categories (name, emoji, order_position) VALUES (?, ?, ?)",
                (name, emoji, 999)
            )
            conn.commit()
            return cursor.lastrowid
    
    async def update_category(self, category_id: int, name: str, emoji: str):
        """Обновление категории"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute(
                "UPDATE categories SET name = ?, emoji = ? WHERE id = ?",
                (name, emoji, category_id)
            )
            conn.commit()
    
    async def delete_category(self, category_id: int):
        """Удаление категории (мягкое удаление)"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute(
                "UPDATE categories SET is_active = 0 WHERE id = ?",
                (category_id,)
            )
            conn.commit()
    
    # === Методы для работы с блюдами ===
    
    async def get_dishes_by_category(self, category_id: int, active_only: bool = True) -> List[Dict[str, Any]]:
        """Получение блюд по категории"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            query = '''
                SELECT id, name, description, needs_confirmation, days_before 
                FROM dishes WHERE category_id = ?
            '''
            if active_only:
                query += " AND is_active = 1"
            query += " ORDER BY name"
            
            cursor.execute(query, (category_id,))
            return [
                {
                    "id": row[0],
                    "name": row[1],
                    "description": row[2],
                    "needs_confirmation": bool(row[3]),
                    "days_before": row[4]
                }
                for row in cursor.fetchall()
            ]
    
    async def get_dish_by_id(self, dish_id: int) -> Optional[Dict[str, Any]]:
        """Получение блюда по ID"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT d.id, d.name, d.description, d.needs_confirmation, 
                       d.days_before, c.name as category_name
                FROM dishes d
                JOIN categories c ON d.category_id = c.id
                WHERE d.id = ?
            ''', (dish_id,))
            
            row = cursor.fetchone()
            if row:
                return {
                    "id": row[0],
                    "name": row[1],
                    "description": row[2],
                    "needs_confirmation": bool(row[3]),
                    "days_before": row[4],
                    "category": row[5]
                }
            return None
    
    async def add_dish(self, category_id: int, name: str, description: str,
                      needs_confirmation: bool = False, days_before: int = 0) -> int:
        """Добавление нового блюда"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO dishes (category_id, name, description, needs_confirmation, days_before)
                VALUES (?, ?, ?, ?, ?)
            ''', (category_id, name, description, needs_confirmation, days_before))
            conn.commit()
            
            dish_id = cursor.lastrowid
            await self.add_history_record(
                datetime.now().strftime("%Y-%m-%d"),
                "add_dish",
                None,
                f"Добавлено блюдо: {name}"
            )
            return dish_id
    
    async def update_dish(self, dish_id: int, name: str, description: str,
                         needs_confirmation: bool = None, days_before: int = None):
        """Обновление блюда"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            if needs_confirmation is not None and days_before is not None:
                cursor.execute('''
                    UPDATE dishes 
                    SET name = ?, description = ?, needs_confirmation = ?, 
                        days_before = ?, updated_at = CURRENT_TIMESTAMP
                    WHERE id = ?
                ''', (name, description, needs_confirmation, days_before, dish_id))
            else:
                cursor.execute('''
                    UPDATE dishes 
                    SET name = ?, description = ?, updated_at = CURRENT_TIMESTAMP
                    WHERE id = ?
                ''', (name, description, dish_id))
            
            conn.commit()
            await self.add_history_record(
                datetime.now().strftime("%Y-%m-%d"),
                "update_dish",
                None,
                f"Обновлено блюдо ID:{dish_id}"
            )
    
    async def delete_dish(self, dish_id: int):
        """Удаление блюда (мягкое удаление)"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute(
                "UPDATE dishes SET is_active = 0 WHERE id = ?",
                (dish_id,)
            )
            conn.commit()
            await self.add_history_record(
                datetime.now().strftime("%Y-%m-%d"),
                "delete_dish",
                None,
                f"Удалено блюдо ID:{dish_id}"
            )
    
    # === Методы для работы с выбранным меню ===
    
    async def save_selected_menu(self, menu_date: str, selections: Dict[int, Dict]) -> bool:
        """Сохранение выбранного меню"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                for category_id, dish_info in selections.items():
                    cursor.execute('''
                        INSERT OR REPLACE INTO selected_menus 
                        (date, category_id, dish_id, alternative_dish_id)
                        VALUES (?, ?, ?, ?)
                    ''', (
                        menu_date,
                        category_id,
                        dish_info['dish_id'],
                        dish_info.get('alternative_id')
                    ))
                
                conn.commit()
                await self.add_history_record(
                    menu_date,
                    "menu_selected",
                    None,
                    f"Выбрано меню на {menu_date}"
                )
                return True
        except Exception as e:
            logger.error(f"Ошибка сохранения меню: {e}")
            return False
    
    async def get_selected_menu(self, menu_date: str) -> List[Dict[str, Any]]:
        """Получение выбранного меню на дату"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT 
                    sm.id,
                    c.name as category_name,
                    c.emoji,
                    d.name as dish_name,
                    d.description as dish_desc,
                    d.needs_confirmation,
                    ad.name as alt_name,
                    ad.description as alt_desc,
                    sm.confirmed,
                    sm.final_dish_id,
                    fd.name as final_dish_name
                FROM selected_menus sm
                JOIN categories c ON sm.category_id = c.id
                JOIN dishes d ON sm.dish_id = d.id
                LEFT JOIN dishes ad ON sm.alternative_dish_id = ad.id
                LEFT JOIN dishes fd ON sm.final_dish_id = fd.id
                WHERE sm.date = ?
                ORDER BY c.order_position
            ''', (menu_date,))
            
            results = []
            for row in cursor.fetchall():
                results.append({
                    'id': row[0],
                    'category': row[1],
                    'emoji': row[2],
                    'dish': row[3],
                    'dish_desc': row[4],
                    'needs_confirmation': bool(row[5]),
                    'alternative': row[6],
                    'alt_desc': row[7],
                    'confirmed': bool(row[8]),
                    'final_dish_id': row[9],
                    'final_dish': row[10] or row[3]  # Если не выбрано финальное, берем основное
                })
            return results
    
    async def confirm_menu(self, menu_date: str, confirmations: Dict[int, bool]) -> bool:
        """Подтверждение меню (выбор между основным и альтернативным блюдом)"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                for category_id, use_alternative in confirmations.items():
                    # Получаем ID блюд
                    cursor.execute('''
                        SELECT dish_id, alternative_dish_id 
                        FROM selected_menus 
                        WHERE date = ? AND category_id = ?
                    ''', (menu_date, category_id))
                    
                    row = cursor.fetchone()
                    if row:
                        dish_id, alt_id = row
                        final_dish_id = alt_id if use_alternative else dish_id
                        
                        cursor.execute('''
                            UPDATE selected_menus 
                            SET final_dish_id = ?, confirmed = 1, confirmed_at = CURRENT_TIMESTAMP
                            WHERE date = ? AND category_id = ?
                        ''', (final_dish_id, menu_date, category_id))
                
                conn.commit()
                await self.add_history_record(
                    menu_date,
                    "menu_confirmed",
                    None,
                    f"Меню на {menu_date} подтверждено"
                )
                return True
        except Exception as e:
            logger.error(f"Ошибка подтверждения меню: {e}")
            return False
    
    async def get_menu_for_confirmation(self, menu_date: str) -> List[Dict[str, Any]]:
        """Получение блюд, требующих подтверждения"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT 
                    sm.category_id,
                    c.name as category_name,
                    d.name as dish_name,
                    ad.name as alt_name
                FROM selected_menus sm
                JOIN categories c ON sm.category_id = c.id
                JOIN dishes d ON sm.dish_id = d.id
                LEFT JOIN dishes ad ON sm.alternative_dish_id = ad.id
                WHERE sm.date = ? AND d.needs_confirmation = 1 AND sm.confirmed = 0
            ''', (menu_date,))
            
            return [
                {
                    'category_id': row[0],
                    'category': row[1],
                    'dish': row[2],
                    'alternative': row[3]
                }
                for row in cursor.fetchall()
            ]
    
    # === Методы для работы с историей ===
    
    async def add_history_record(self, date: str, action: str, user_id: Optional[int], details: str):
        """Добавление записи в историю"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO menu_history (date, action, user_id, details)
                VALUES (?, ?, ?, ?)
            ''', (date, action, user_id, details))
            conn.commit()
    
    async def get_history(self, date: Optional[str] = None, limit: int = 50) -> List[Dict[str, Any]]:
        """Получение истории действий"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            if date:
                cursor.execute('''
                    SELECT date, action, user_id, details, created_at
                    FROM menu_history
                    WHERE date = ?
                    ORDER BY created_at DESC
                    LIMIT ?
                ''', (date, limit))
            else:
                cursor.execute('''
                    SELECT date, action, user_id, details, created_at
                    FROM menu_history
                    ORDER BY created_at DESC
                    LIMIT ?
                ''', (limit,))
            
            return [
                {
                    'date': row[0],
                    'action': row[1],
                    'user_id': row[2],
                    'details': row[3],
                    'created_at': row[4]
                }
                for row in cursor.fetchall()
            ]
    
    # === Статистика и аналитика ===
    
    async def get_statistics(self) -> Dict[str, Any]:
        """Получение статистики использования"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            # Общее количество блюд
            cursor.execute("SELECT COUNT(*) FROM dishes WHERE is_active = 1")
            total_dishes = cursor.fetchone()[0]
            
            # Количество выбранных меню
            cursor.execute("SELECT COUNT(DISTINCT date) FROM selected_menus")
            total_menus = cursor.fetchone()[0]
            
            # Самые популярные блюда
            cursor.execute('''
                SELECT d.name, COUNT(*) as count
                FROM selected_menus sm
                JOIN dishes d ON sm.final_dish_id = d.id OR 
                                 (sm.final_dish_id IS NULL AND sm.dish_id = d.id)
                GROUP BY d.id
                ORDER BY count DESC
                LIMIT 5
            ''')
            popular_dishes = [
                {'name': row[0], 'count': row[1]}
                for row in cursor.fetchall()
            ]
            
            return {
                'total_dishes': total_dishes,
                'total_menus': total_menus,
                'popular_dishes': popular_dishes
            }
    
    # === Утилиты ===
    
    async def backup_database(self, backup_path: str):
        """Создание резервной копии базы данных"""
        import shutil
        try:
            shutil.copy2(self.db_path, backup_path)
            logger.info(f"Резервная копия создана: {backup_path}")
            return True
        except Exception as e:
            logger.error(f"Ошибка создания резервной копии: {e}")
            return False
    
    async def cleanup_old_menus(self, days_to_keep: int = 30):
        """Очистка старых записей меню"""
        from datetime import datetime, timedelta
        cutoff_date = (datetime.now() - timedelta(days=days_to_keep)).strftime("%Y-%m-%d")
        
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute(
                "DELETE FROM selected_menus WHERE date < ?",
                (cutoff_date,)
            )
            deleted = cursor.rowcount
            conn.commit()
            logger.info(f"Удалено {deleted} старых записей меню")
            return deleted


# Создаем глобальный экземпляр базы данных
db: Optional[Database] = None

def get_db() -> Database:
    """Получение экземпляра базы данных"""
    global db
    if db is None:
        from app.config import Config
        db = Database(Config.DB_PATH)
    return db