"""Database models and operations"""
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Optional, Any
from contextlib import contextmanager
import redis
import json

from ..config_loader import env


class Database:
    """SQLite database handler"""

    def __init__(self, db_path: str = None):
        self.db_path = db_path or env.SQLITE_DB_PATH
        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        self._init_database()

    @contextmanager
    def get_connection(self):
        """Context manager for database connections"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            conn.close()

    def _init_database(self):
        """Initialize database schema"""
        with self.get_connection() as conn:
            cursor = conn.cursor()

            # Posts table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS posts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    post_id TEXT UNIQUE NOT NULL,
                    content TEXT NOT NULL,
                    source TEXT NOT NULL,
                    url TEXT,
                    author TEXT,
                    timestamp TIMESTAMP,
                    keywords TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            # Sentiments table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS sentiments (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    post_id INTEGER NOT NULL,
                    label TEXT NOT NULL,
                    score REAL NOT NULL,
                    confidence REAL NOT NULL,
                    positive_score REAL,
                    neutral_score REAL,
                    negative_score REAL,
                    analyzed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (post_id) REFERENCES posts(id)
                )
            """)

            # Keywords table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS keywords (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    keyword TEXT UNIQUE NOT NULL,
                    active BOOLEAN DEFAULT TRUE,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            # Trends table (aggregated data)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS trends (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    keyword TEXT NOT NULL,
                    date DATE NOT NULL,
                    hour INTEGER,
                    positive_count INTEGER DEFAULT 0,
                    neutral_count INTEGER DEFAULT 0,
                    negative_count INTEGER DEFAULT 0,
                    total_count INTEGER DEFAULT 0,
                    avg_sentiment_score REAL,
                    UNIQUE(keyword, date, hour)
                )
            """)

            # Create indexes
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_posts_source ON posts(source)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_posts_timestamp ON posts(timestamp)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_sentiments_label ON sentiments(label)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_trends_keyword_date ON trends(keyword, date)")

    def insert_post(self, post_data: Dict[str, Any]) -> int:
        """Insert a new post"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT OR IGNORE INTO posts
                (post_id, content, source, url, author, timestamp, keywords)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                post_data['post_id'],
                post_data['content'],
                post_data['source'],
                post_data.get('url'),
                post_data.get('author'),
                post_data.get('timestamp'),
                post_data.get('keywords')
            ))
            return cursor.lastrowid

    def insert_sentiment(self, sentiment_data: Dict[str, Any]) -> int:
        """Insert sentiment analysis result"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO sentiments
                (post_id, label, score, confidence, positive_score, neutral_score, negative_score)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                sentiment_data['post_id'],
                sentiment_data['label'],
                sentiment_data['score'],
                sentiment_data['confidence'],
                sentiment_data.get('positive_score'),
                sentiment_data.get('neutral_score'),
                sentiment_data.get('negative_score')
            ))
            return cursor.lastrowid

    def get_recent_posts(self, limit: int = 100, source: Optional[str] = None) -> List[Dict]:
        """Get recent posts"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            query = """
                SELECT p.*, s.label, s.score, s.confidence
                FROM posts p
                LEFT JOIN sentiments s ON p.id = s.post_id
                WHERE 1=1
            """
            params = []

            if source:
                query += " AND p.source = ?"
                params.append(source)

            query += " ORDER BY p.timestamp DESC LIMIT ?"
            params.append(limit)

            cursor.execute(query, params)
            return [dict(row) for row in cursor.fetchall()]

    def get_sentiment_stats(self, keyword: Optional[str] = None,
                          start_date: Optional[str] = None,
                          end_date: Optional[str] = None) -> Dict:
        """Get sentiment statistics"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            query = """
                SELECT
                    s.label,
                    COUNT(*) as count,
                    AVG(s.score) as avg_score
                FROM sentiments s
                JOIN posts p ON s.post_id = p.id
                WHERE 1=1
            """
            params = []

            if keyword:
                query += " AND p.keywords LIKE ?"
                params.append(f"%{keyword}%")

            if start_date:
                query += " AND p.timestamp >= ?"
                params.append(start_date)

            if end_date:
                query += " AND p.timestamp <= ?"
                params.append(end_date)

            query += " GROUP BY s.label"

            cursor.execute(query, params)
            results = cursor.fetchall()

            stats = {
                'positive': 0, 'neutral': 0, 'negative': 0,
                'total': 0, 'avg_score': 0
            }

            for row in results:
                label = row['label']
                count = row['count']
                stats[label] = count
                stats['total'] += count

            return stats


class RedisCache:
    """Redis cache handler"""

    def __init__(self):
        self.redis_client = redis.Redis(
            host=env.REDIS_HOST,
            port=env.REDIS_PORT,
            db=env.REDIS_DB,
            decode_responses=True
        )

    def get(self, key: str) -> Optional[Any]:
        """Get value from cache"""
        value = self.redis_client.get(key)
        if value:
            try:
                return json.loads(value)
            except json.JSONDecodeError:
                return value
        return None

    def set(self, key: str, value: Any, expire: int = 3600):
        """Set value in cache with expiration"""
        if isinstance(value, (dict, list)):
            value = json.dumps(value)
        self.redis_client.setex(key, expire, value)

    def delete(self, key: str):
        """Delete key from cache"""
        self.redis_client.delete(key)

    def exists(self, key: str) -> bool:
        """Check if key exists"""
        return self.redis_client.exists(key)

    def clear_pattern(self, pattern: str):
        """Clear all keys matching pattern"""
        keys = self.redis_client.keys(pattern)
        if keys:
            self.redis_client.delete(*keys)


# Global instances
db = Database()
cache = RedisCache()
