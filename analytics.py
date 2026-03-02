import sqlite3
from contextlib import contextmanager
from datetime import datetime

ANALYTICS_DB = 'oscar_analytics.db'


@contextmanager
def get_analytics_db():
    """Get analytics database connection."""
    conn = None
    try:
        conn = sqlite3.connect(ANALYTICS_DB, timeout=10)
        conn.row_factory = sqlite3.Row
        conn.execute('PRAGMA journal_mode=WAL')
        conn.execute('PRAGMA busy_timeout=5000')
        yield conn
    except sqlite3.Error as e:
        print(f"Analytics DB error: {e}")
        if conn:
            conn.rollback()
        raise
    finally:
        if conn:
            conn.close()


def init_analytics_db():
    """Initialize the analytics database tables."""
    with get_analytics_db() as conn:
        cursor = conn.cursor()

        # Archived profiles — every user who ever joined
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS archived_profiles (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT NOT NULL,
                name TEXT NOT NULL,
                photo_url TEXT,
                color_frame TEXT,
                instagram TEXT,
                joined_at TIMESTAMP,
                left_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                left_reason TEXT DEFAULT 'checkout'
            )
        ''')

        # Archived messages — all messages and drink offers
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS archived_messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                original_id INTEGER,
                from_session TEXT NOT NULL,
                to_session TEXT NOT NULL,
                message_type TEXT NOT NULL,
                content TEXT NOT NULL,
                status TEXT,
                created_at TIMESTAMP
            )
        ''')

        # Archived game results
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS archived_game_results (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                original_id INTEGER,
                game_type TEXT NOT NULL,
                session_a TEXT NOT NULL,
                session_b TEXT NOT NULL,
                winner_session TEXT,
                loser_session TEXT,
                result TEXT NOT NULL,
                mode TEXT DEFAULT 'fun',
                details TEXT,
                created_at TIMESTAMP
            )
        ''')

        # Archived activity log
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS archived_activity_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                original_id INTEGER,
                event_type TEXT NOT NULL,
                description TEXT NOT NULL,
                session_id TEXT,
                created_at TIMESTAMP
            )
        ''')

        conn.commit()


def archive_profile(profile: dict, joined_at: str = None, reason: str = 'checkout'):
    """Archive a user profile before deletion."""
    if not profile:
        return
    try:
        with get_analytics_db() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO archived_profiles
                    (session_id, name, photo_url, color_frame, instagram, joined_at, left_at, left_reason)
                VALUES (?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP, ?)
            ''', (
                profile.get('session_id'),
                profile.get('name'),
                profile.get('photo_url'),
                profile.get('color_frame'),
                profile.get('instagram'),
                joined_at,
                reason,
            ))
            conn.commit()
    except sqlite3.Error as e:
        print(f"Failed to archive profile: {e}")


def archive_messages(messages: list):
    """Archive a list of messages."""
    if not messages:
        return
    try:
        with get_analytics_db() as conn:
            cursor = conn.cursor()
            for msg in messages:
                cursor.execute('''
                    INSERT INTO archived_messages
                        (original_id, from_session, to_session, message_type, content, status, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                ''', (
                    msg.get('id'),
                    msg.get('from_session'),
                    msg.get('to_session'),
                    msg.get('message_type'),
                    msg.get('content'),
                    msg.get('status'),
                    msg.get('created_at'),
                ))
            conn.commit()
    except sqlite3.Error as e:
        print(f"Failed to archive messages: {e}")


def archive_game_results(results: list):
    """Archive a list of game results."""
    if not results:
        return
    try:
        with get_analytics_db() as conn:
            cursor = conn.cursor()
            for r in results:
                cursor.execute('''
                    INSERT INTO archived_game_results
                        (original_id, game_type, session_a, session_b, winner_session, loser_session, result, mode, details, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    r.get('id'),
                    r.get('game_type'),
                    r.get('session_a'),
                    r.get('session_b'),
                    r.get('winner_session'),
                    r.get('loser_session'),
                    r.get('result'),
                    r.get('mode'),
                    r.get('details'),
                    r.get('created_at'),
                ))
            conn.commit()
    except sqlite3.Error as e:
        print(f"Failed to archive game results: {e}")


def archive_activity_log(logs: list):
    """Archive activity log entries."""
    if not logs:
        return
    try:
        with get_analytics_db() as conn:
            cursor = conn.cursor()
            for log in logs:
                cursor.execute('''
                    INSERT INTO archived_activity_log
                        (original_id, event_type, description, session_id, created_at)
                    VALUES (?, ?, ?, ?, ?)
                ''', (
                    log.get('id'),
                    log.get('event_type'),
                    log.get('description'),
                    log.get('session_id'),
                    log.get('created_at'),
                ))
            conn.commit()
    except sqlite3.Error as e:
        print(f"Failed to archive activity log: {e}")


def archive_user_data(profile: dict, messages: list, game_results: list, reason: str = 'checkout'):
    """Archive all data for a user before cleanup. Single convenience function."""
    archive_profile(profile, joined_at=profile.get('created_at') if profile else None, reason=reason)
    archive_messages(messages)
    archive_game_results(game_results)
