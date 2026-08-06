"""
Database connection and schema management for Heavenly Flow.
Based on DevelopmentRules 2.2 (Data-Driven Design) and ARCHITECTURE_AND_PLAN.md
"""

import sqlite3
import logging
from pathlib import Path
from typing import Optional

from core.config import DATABASE_PATH


logger = logging.getLogger(__name__)


class Database:
    """
    SQLite database manager.
    
    Features:
    - Connection management
    - Schema initialization and migrations
    - Context manager support
    """
    
    def __init__(self, db_path: Optional[str] = None):
        self.db_path = db_path or DATABASE_PATH
        self._connection: Optional[sqlite3.Connection] = None
        
        # Ensure data directory exists
        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
    
    def connect(self) -> None:
        """Establish database connection."""
        if self._connection is None:
            self._connection = sqlite3.connect(self.db_path)
            self._connection.row_factory = sqlite3.Row
            logger.info(f"Connected to database: {self.db_path}")
    
    def close(self) -> None:
        """Close database connection."""
        if self._connection:
            self._connection.close()
            self._connection = None
            logger.info("Database connection closed")
    
    def __enter__(self) -> 'Database':
        self.connect()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        self.close()
    
    @property
    def connection(self) -> sqlite3.Connection:
        """Get database connection."""
        if self._connection is None:
            raise RuntimeError("Database not connected")
        return self._connection
    
    def initialize_schema(self) -> None:
        """
        Initialize database schema with all tables.
        Based on ARCHITECTURE_AND_PLAN.md Technical Notes.
        """
        logger.info("Initializing database schema...")
        
        cursor = self._connection.cursor()
        
        # Enable foreign keys
        cursor.execute("PRAGMA foreign_keys = ON;")
        
        # World settings table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS world_settings (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                seed TEXT,
                name TEXT NOT NULL,
                era TEXT DEFAULT 'Dawn of Qi',
                qi_density INTEGER DEFAULT 5,
                aggressiveness INTEGER DEFAULT 5,
                legacy_generosity INTEGER DEFAULT 5,
                sect_stability INTEGER DEFAULT 5,
                has_demons INTEGER DEFAULT 0,
                heavenly_law INTEGER DEFAULT 5,
                created_at INTEGER DEFAULT (strftime('%s', 'now'))
            );
        """)
        
        # Regions table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS regions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                type TEXT NOT NULL,
                qi_density INTEGER DEFAULT 5,
                element TEXT DEFAULT 'None',
                danger_level INTEGER DEFAULT 5,
                controller_id INTEGER,
                parent_world INTEGER DEFAULT 1,
                FOREIGN KEY (controller_id) REFERENCES sects(id)
            );
        """)
        
        # Sects table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS sects (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                philosophy TEXT NOT NULL,
                speciality TEXT,
                character TEXT DEFAULT 'Neutral',
                leader_id INTEGER,
                region_id INTEGER,
                reputation INTEGER DEFAULT 0,
                resources_spirit_stones INTEGER DEFAULT 100,
                FOREIGN KEY (leader_id) REFERENCES characters(id),
                FOREIGN KEY (region_id) REFERENCES regions(id)
            );
        """)
        
        # Characters table (player and NPCs)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS characters (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                is_player INTEGER DEFAULT 0,
                stage INTEGER DEFAULT 1,
                sublevel INTEGER DEFAULT 1,
                path TEXT DEFAULT 'Sword',
                talent INTEGER DEFAULT 30,
                sect_id INTEGER,
                region_id INTEGER DEFAULT 1,
                age INTEGER DEFAULT 20,
                gender TEXT DEFAULT 'M',
                cultivation_progress REAL DEFAULT 0.0,
                hp REAL DEFAULT 100.0,
                max_hp REAL DEFAULT 100.0,
                qi REAL DEFAULT 0.0,
                max_qi REAL DEFAULT 100.0,
                is_alive INTEGER DEFAULT 1,
                is_fated INTEGER DEFAULT 0,
                tracked_by_player INTEGER DEFAULT 0,
                created_at INTEGER DEFAULT (strftime('%s', 'now')),
                FOREIGN KEY (sect_id) REFERENCES sects(id),
                FOREIGN KEY (region_id) REFERENCES regions(id)
            );
        """)
        
        # Cultivation progress tracking
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS cultivation_progress (
                character_id INTEGER PRIMARY KEY,
                stage INTEGER DEFAULT 1,
                sublevel INTEGER DEFAULT 1,
                progress_percent REAL DEFAULT 0.0,
                breakthrough_attempts INTEGER DEFAULT 0,
                last_cultivate_tick INTEGER DEFAULT 0,
                FOREIGN KEY (character_id) REFERENCES characters(id)
            );
        """)
        
        # Relationships table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS relationships (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                char_a_id INTEGER NOT NULL,
                char_b_id INTEGER NOT NULL,
                type TEXT DEFAULT 'neutral',
                value INTEGER DEFAULT 0,
                UNIQUE(char_a_id, char_b_id),
                FOREIGN KEY (char_a_id) REFERENCES characters(id),
                FOREIGN KEY (char_b_id) REFERENCES characters(id)
            );
        """)
        
        # Events log table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                tick INTEGER NOT NULL,
                game_hour INTEGER NOT NULL,
                type TEXT NOT NULL,
                message TEXT NOT NULL,
                data_json TEXT,
                participants TEXT,
                created_at INTEGER DEFAULT (strftime('%s', 'now'))
            );
        """)
        
        # Items table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                owner_id INTEGER,
                type TEXT NOT NULL,
                name TEXT NOT NULL,
                rarity TEXT DEFAULT 'common',
                data_json TEXT,
                FOREIGN KEY (owner_id) REFERENCES characters(id)
            );
        """)
        
        # Dao Points (meta-progression)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS dao_points (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                total_earned INTEGER DEFAULT 0,
                total_spent INTEGER DEFAULT 0,
                current_available INTEGER DEFAULT 0
            );
        """)
        
        # Insert default dao points record
        cursor.execute("""
            INSERT OR IGNORE INTO dao_points (id, total_earned, total_spent, current_available)
            VALUES (1, 0, 0, 0);
        """)
        
        self._connection.commit()
        logger.info("Database schema initialized successfully")
    
    def execute(self, query: str, params: tuple = ()) -> sqlite3.Cursor:
        """Execute a query and return cursor."""
        cursor = self._connection.cursor()
        cursor.execute(query, params)
        return cursor
    
    def commit(self) -> None:
        """Commit current transaction."""
        if self._connection:
            self._connection.commit()
    
    def fetch_one(self, query: str, params: tuple = ()) -> Optional[sqlite3.Row]:
        """Fetch one row from query."""
        cursor = self.execute(query, params)
        return cursor.fetchone()
    
    def fetch_all(self, query: str, params: tuple = ()) -> list[sqlite3.Row]:
        """Fetch all rows from query."""
        cursor = self.execute(query, params)
        return cursor.fetchall()
