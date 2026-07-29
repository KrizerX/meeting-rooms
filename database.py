import sqlite3
import os

DATABASE = 'bookings.db'

def get_db():
    """Подключаемся к базе данных SQLite."""
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    """Создаем таблицу, если ее еще нет."""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS bookings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            room_id TEXT NOT NULL,
            date TEXT NOT NULL,
            start_time TEXT NOT NULL,
            end_time TEXT NOT NULL,
            user_name TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    cursor.execute('''
        CREATE INDEX IF NOT EXISTS idx_room_date 
        ON bookings (room_id, date)
    ''')
    conn.commit()
    conn.close()

if not os.path.exists(DATABASE):
    init_db()
    print("База данных создана.")