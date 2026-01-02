import sqlite3
import json
from datetime import date
import os

class ScoreManager:
    def __init__(self, db_path='score_data.db'):
        self.db_path = db_path
        self._init_db()

    def _init_db(self):
        """Initialize the database table if it doesn't exist."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        # date_str stored as ISO format YYYY-MM-DD
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS daily_scores (
                date_str TEXT PRIMARY KEY,
                score INTEGER,
                details JSON
            )
        ''')
        conn.commit()
        conn.close()

    def add_or_update_score(self, date_obj: date, score: int, details: dict):
        """Insert or update the score for a specific date."""
        date_str = date_obj.isoformat()
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute('''
            INSERT OR REPLACE INTO daily_scores (date_str, score, details)
            VALUES (?, ?, ?)
        ''', (date_str, score, json.dumps(details)))
        conn.commit()
        conn.close()

    def get_score(self, date_obj: date):
        """Retrieve score and details for a specific date."""
        date_str = date_obj.isoformat()
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute('SELECT score, details FROM daily_scores WHERE date_str = ?', (date_str,))
        row = cursor.fetchone()
        conn.close()
        if row:
            return {'score': row[0], 'details': json.loads(row[1])}
        return None

    def get_range_scores(self, start_date: date, end_date: date):
        """Get all scores within a date range (inclusive), helpful for weekly stats."""
        start_str = start_date.isoformat()
        end_str = end_date.isoformat()
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute('''
            SELECT date_str, score FROM daily_scores 
            WHERE date_str >= ? AND date_str <= ?
        ''', (start_str, end_str))
        rows = cursor.fetchall()
        conn.close()
        return {row[0]: row[1] for row in rows}

    def get_month_scores(self, year: int, month: int):
        """Get all scores for a specific month. Returns dict {date_str: score}."""
        start_pattern = f"{year:04d}-{month:02d}-%"
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute('SELECT date_str, score FROM daily_scores WHERE date_str LIKE ?', (start_pattern,))
        rows = cursor.fetchall()
        conn.close()
        return {row[0]: row[1] for row in rows}

    def get_month_details(self, year: int, month: int):
        """Get full details/scores for a month to calculate deductions. Returns {date_str: {score, details}}"""
        start_pattern = f"{year:04d}-{month:02d}-%"
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute('SELECT date_str, score, details FROM daily_scores WHERE date_str LIKE ?', (start_pattern,))
        rows = cursor.fetchall()
        conn.close()
        
        result = {}
        for r in rows:
            result[r[0]] = {'score': r[1], 'details': json.loads(r[2])}
        return result

    def get_year_scores(self, year: int):
        """Get all scores for a specific year. Returns dict {date_str: score}."""
        start_pattern = f"{year:04d}-%"
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute('SELECT date_str, score FROM daily_scores WHERE date_str LIKE ?', (start_pattern,))
        rows = cursor.fetchall()
        conn.close()
        return {row[0]: row[1] for row in rows}

    def get_range_details(self, start_date: date, end_date: date):
        """Get detailed scores for a date range. Returns {date_str: {score, details}}."""
        start_str = start_date.isoformat()
        end_str = end_date.isoformat()
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute('''
            SELECT date_str, score, details FROM daily_scores 
            WHERE date_str >= ? AND date_str <= ?
        ''', (start_str, end_str))
        rows = cursor.fetchall()
        conn.close()
        
        result = {}
        for r in rows:
            result[r[0]] = {'score': r[1], 'details': json.loads(r[2])}
        return result
