# database.py
import sqlite3
import uuid
from datetime import datetime, timedelta

class Database:
    def __init__(self, db_path):
        self.db_path = db_path
        self.init_db()

    def get_connection(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def init_db(self):
        """Создание таблиц"""
        conn = self.get_connection()
        cursor = conn.cursor()

        # Таблица установок приложения
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS apps (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                domain TEXT UNIQUE NOT NULL,
                access_token TEXT,
                refresh_token TEXT,
                expires_at INTEGER,
                member_id TEXT,
                created_at INTEGER
            )
        ''')

        # Таблица сессий
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                domain TEXT NOT NULL,
                user_id TEXT NOT NULL,
                deal_id INTEGER NOT NULL,
                session_id TEXT UNIQUE NOT NULL,
                created_at INTEGER,
                UNIQUE(domain, user_id, deal_id)
            )
        ''')

        # Таблица временных товаров
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS temp_products (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT NOT NULL,
                product_id INTEGER NOT NULL,
                name TEXT NOT NULL,
                quantity REAL NOT NULL,
                price REAL NOT NULL,
                added_at INTEGER,
                FOREIGN KEY(session_id) REFERENCES sessions(session_id)
            )
        ''')

        conn.commit()
        conn.close()

    # === APPS ===

    def save_app(self, domain, access_token, refresh_token, expires_at, member_id=None):
        """Сохранить токены приложения"""
        conn = self.get_connection()
        cursor = conn.cursor()

        cursor.execute('''
            INSERT OR REPLACE INTO apps
            (domain, access_token, refresh_token, expires_at, member_id, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (domain, access_token, refresh_token, expires_at, member_id, int(datetime.now().timestamp())))

        conn.commit()
        conn.close()

    def get_app(self, domain):
        """Получить токены приложения"""
        conn = self.get_connection()
        cursor = conn.cursor()

        cursor.execute('SELECT * FROM apps WHERE domain = ?', (domain,))
        row = cursor.fetchone()
        conn.close()

        return dict(row) if row else None

    def delete_app(self, domain):
        """Удалить приложение"""
        conn = self.get_connection()
        cursor = conn.cursor()

        cursor.execute('DELETE FROM apps WHERE domain = ?', (domain,))

        conn.commit()
        conn.close()

    # === SESSIONS ===

    def get_or_create_session(self, domain, user_id, deal_id):
        """Получить или создать сессию"""
        conn = self.get_connection()
        cursor = conn.cursor()

        # Попытка найти существующую
        cursor.execute('''
            SELECT session_id FROM sessions
            WHERE domain = ? AND user_id = ? AND deal_id = ?
        ''', (domain, user_id, deal_id))

        row = cursor.fetchone()

        if row:
            session_id = row['session_id']
        else:
            # Создать новую
            session_id = str(uuid.uuid4())
            cursor.execute('''
                INSERT INTO sessions (domain, user_id, deal_id, session_id, created_at)
                VALUES (?, ?, ?, ?, ?)
            ''', (domain, user_id, deal_id, session_id, int(datetime.now().timestamp())))
            conn.commit()

        conn.close()
        return session_id

    # === TEMP PRODUCTS ===

    def add_temp_product(self, session_id, product_id, name, quantity, price):
        """Добавить товар в список"""
        conn = self.get_connection()
        cursor = conn.cursor()

        cursor.execute('''
            INSERT INTO temp_products
            (session_id, product_id, name, quantity, price, added_at)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (session_id, product_id, name, quantity, price, int(datetime.now().timestamp())))

        conn.commit()
        conn.close()

    # === ДОБАВЛЕНО: Обновление количества ===
    def update_temp_product_quantity(self, product_temp_id, quantity):
        """Обновить количество товара"""
        conn = self.get_connection()
        cursor = conn.cursor()

        cursor.execute('''
            UPDATE temp_products
            SET quantity = ?
            WHERE id = ?
        ''', (quantity, product_temp_id))

        conn.commit()
        conn.close()

    def get_temp_products(self, session_id):
        """Получить все товары в списке"""
        conn = self.get_connection()
        cursor = conn.cursor()

        cursor.execute('''
            SELECT * FROM temp_products
            WHERE session_id = ?
            ORDER BY added_at
        ''', (session_id,))

        rows = cursor.fetchall()
        conn.close()

        return [dict(row) for row in rows]

    def delete_temp_product(self, product_temp_id):
        """Удалить товар из списка"""
        conn = self.get_connection()
        cursor = conn.cursor()

        cursor.execute('DELETE FROM temp_products WHERE id = ?', (product_temp_id,))

        conn.commit()
        conn.close()

    def clear_temp_products(self, session_id):
        """Очистить весь список"""
        conn = self.get_connection()
        cursor = conn.cursor()

        cursor.execute('DELETE FROM temp_products WHERE session_id = ?', (session_id,))

        conn.commit()
        conn.close()

    # === ОЧИСТКА СТАРЫХ ДАННЫХ ===

    def cleanup_old_data(self, session_days=7, product_hours=24):
        """Очистка старых сессий и товаров"""
        conn = self.get_connection()
        cursor = conn.cursor()

        # Удаление старых сессий
        session_cutoff = int((datetime.now() - timedelta(days=session_days)).timestamp())
        cursor.execute('DELETE FROM sessions WHERE created_at < ?', (session_cutoff,))
        deleted_sessions = cursor.rowcount

        # Удаление старых товаров
        product_cutoff = int((datetime.now() - timedelta(hours=product_hours)).timestamp())
        cursor.execute('DELETE FROM temp_products WHERE added_at < ?', (product_cutoff,))
        deleted_products = cursor.rowcount

        conn.commit()
        conn.close()

        return {
            'sessions': deleted_sessions,
            'products': deleted_products
        }
