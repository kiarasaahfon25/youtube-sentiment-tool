"""Saves analysis results in a local SQLite file so repeat views don't use YouTube quota or Gemini tokens."""
import json
import logging
import sqlite3
import time
from contextlib import closing
from pathlib import Path

CACHE_TTL_HOURS = 24
DB_PATH = Path(__file__).with_name("cache.db")

logger = logging.getLogger("uvicorn.error")


def _connect():
    connection = sqlite3.connect(DB_PATH, timeout=5)
    try:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS analyses (
                video_id TEXT NOT NULL,
                max_comments INTEGER NOT NULL,
                pipeline_version TEXT NOT NULL,
                created_at REAL NOT NULL,
                result TEXT NOT NULL,
                PRIMARY KEY (video_id, max_comments, pipeline_version)
            )
            """
        )
    except sqlite3.Error:
        connection.close()
        raise
    return connection


def _oldest_allowed():
    return time.time() - CACHE_TTL_HOURS * 3600


#A broken cache should only make the app slower, never stop an analysis, so both functions log errors and carry on
def get_cached(video_id, max_comments, pipeline_version):
    """Return the saved result, or None if there isn't one from the last CACHE_TTL_HOURS."""
    try:
        with closing(_connect()) as connection:
            row = connection.execute(
                """
                SELECT result FROM analyses
                WHERE video_id = ? AND max_comments = ? AND pipeline_version = ? AND created_at > ?
                """,
                (video_id, max_comments, pipeline_version, _oldest_allowed()),
            ).fetchone()
        return json.loads(row[0]) if row else None
    except (sqlite3.Error, ValueError) as error:
        logger.warning("Could not read the cache: %s", error)
        return None


def save_result(video_id, max_comments, pipeline_version, result):
    """Save a result, replacing any older one, and delete everything that has expired."""
    try:
        #"with connection" commits both statements together, or neither if one fails
        with closing(_connect()) as connection, connection:
            connection.execute("DELETE FROM analyses WHERE created_at <= ?", (_oldest_allowed(),))
            connection.execute(
                "INSERT OR REPLACE INTO analyses VALUES (?, ?, ?, ?, ?)",
                (video_id, max_comments, pipeline_version, time.time(), json.dumps(result)),
            )
    except sqlite3.Error as error:
        logger.warning("Could not save to the cache: %s", error)
