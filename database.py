import sqlite3
import os
from datetime import datetime

class Database:
    def __init__(self, db_path='data/financial.db'):
        self.db_path = db_path
        self.ensure_db_exists()
        self.init_db()
    
    def ensure_db_exists(self):
        """Create data directory if it doesn't exist"""
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
    
    def get_connection(self):
        """Get database connection"""
        return sqlite3.connect(self.db_path)
    
    def init_db(self):
        """Initialize database tables"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        # Create categories table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS categories (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT UNIQUE NOT NULL,
                type TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Create transactions table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                category_id INTEGER NOT NULL,
                amount REAL NOT NULL,
                description TEXT,
                transaction_date DATE NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (category_id) REFERENCES categories(id)
            )
        ''')
        
        # Create budgets table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS budgets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                category_id INTEGER NOT NULL,
                month TEXT NOT NULL,
                amount REAL NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (category_id) REFERENCES categories(id)
            )
        ''')
        
        # Insert default categories if they don't exist
        default_categories = [
            ('Salary', 'income'),
            ('Bonus', 'income'),
            ('Investment', 'income'),
            ('Food & Dining', 'expense'),
            ('Transportation', 'expense'),
            ('Entertainment', 'expense'),
            ('Shopping', 'expense'),
            ('Utilities', 'expense'),
            ('Healthcare', 'expense'),
            ('Education', 'expense')
        ]
        
        for name, cat_type in default_categories:
            cursor.execute('INSERT OR IGNORE INTO categories (name, type) VALUES (?, ?)', (name, cat_type))
        
        conn.commit()
        conn.close()
    
    def add_transaction(self, category_id, amount, description, transaction_date):
        """Add a new transaction"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO transactions (category_id, amount, description, transaction_date)
            VALUES (?, ?, ?, ?)
        ''', (category_id, amount, description, transaction_date))
        conn.commit()
        conn.close()
    
    def get_transactions(self, start_date=None, end_date=None):
        """Get transactions with optional date filtering"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        if start_date and end_date:
            cursor.execute('''
                SELECT t.id, c.name, t.amount, t.description, t.transaction_date
                FROM transactions t
                JOIN categories c ON t.category_id = c.id
                WHERE t.transaction_date BETWEEN ? AND ?
                ORDER BY t.transaction_date DESC
            ''', (start_date, end_date))
        else:
            cursor.execute('''
                SELECT t.id, c.name, t.amount, t.description, t.transaction_date
                FROM transactions t
                JOIN categories c ON t.category_id = c.id
                ORDER BY t.transaction_date DESC
            ''')
        
        results = cursor.fetchall()
        conn.close()
        return results
    
    def get_categories(self):
        """Get all categories"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT id, name, type FROM categories')
        results = cursor.fetchall()
        conn.close()
        return results
    
    def add_category(self, name, cat_type):
        """Add a new category"""
        conn = self.get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute('INSERT INTO categories (name, type) VALUES (?, ?)', (name, cat_type))
            conn.commit()
            return True
        except sqlite3.IntegrityError:
            return False
        finally:
            conn.close()
    
    def set_budget(self, category_id, month, amount):
        """Set budget for a category and month"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            INSERT OR REPLACE INTO budgets (category_id, month, amount)
            VALUES (?, ?, ?)
        ''', (category_id, month, amount))
        conn.commit()
        conn.close()
    
    def get_budgets(self, month):
        """Get budgets for a specific month"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            SELECT b.id, c.name, b.amount
            FROM budgets b
            JOIN categories c ON b.category_id = c.id
            WHERE b.month = ?
        ''', (month,))
        results = cursor.fetchall()
        conn.close()
        return results