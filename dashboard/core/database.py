import psycopg2
from psycopg2.extras import RealDictCursor
from typing import List, Dict, Any, Optional
import json
from datetime import datetime

# Add the session-management directory to the Python path
import os
import sys

project_root = os.path.dirname(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
)
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from config_dashboard import config


class DatabaseManager:
    def __init__(self):
        self.connection_params = {
            "host": config.db_host,
            "port": config.db_port,
            "database": config.db_name,
            "user": config.db_user,
            "password": config.db_password,
        }

    def get_connection(self):
        """Get a new database connection"""
        return psycopg2.connect(**self.connection_params)

    def get_sessions(
        self,
        skip: int = 0,
        limit: int = 50,
        search: Optional[str] = None,
        status: Optional[str] = None,
        sort_by: str = "created_at",
        sort_order: str = "DESC",
    ) -> List[Dict[str, Any]]:
        """Retrieve sessions with optional filtering and pagination"""
        conn = self.get_connection()
        try:
            with conn.cursor(cursor_factory=RealDictCursor) as cursor:
                query = """
                SELECT 
                    rs.session_id, rs.version, rs.projectID as project_id, rs.directory, rs.title,
                    rs.created_at, rs.updated_at, rs.additions, rs.deletions, rs.files,
                    SUBSTRING(rs.content, 1, 500) as content_preview,
                    rs.processed_at,
                    COALESCE(debate_status.status, 'pending') as debate_status,
                    COALESCE(ingestion_status.status, 'pending') as ingestion_status
                FROM raw_sessions rs
                LEFT JOIN (
                    SELECT session_id, 'completed' as status 
                    FROM debates 
                    WHERE debate_artifact IS NOT NULL
                ) debate_status ON rs.session_id = debate_status.session_id
                LEFT JOIN (
                    SELECT state_value as session_id, 'ingested' as status 
                    FROM ingestion_state 
                    WHERE state_key = 'last_session_id'
                ) ingestion_status ON rs.session_id = ingestion_status.session_id
                """

                conditions = []
                params = []

                if search:
                    conditions.append("rs.title ILIKE %s OR rs.content ILIKE %s")
                    params.extend([f"%{search}%", f"%{search}%"])

                if status:
                    if status == "ingested":
                        conditions.append("ingestion_status.status IS NOT NULL")
                    elif status == "processed":
                        conditions.append("debate_status.status = 'completed'")

                if conditions:
                    query += " WHERE " + " AND ".join(conditions)

                # Validate sort_by to prevent SQL injection
                valid_sort_fields = [
                    "created_at",
                    "session_id",
                    "title",
                    "additions",
                    "deletions",
                    "files",
                ]
                if sort_by not in valid_sort_fields:
                    sort_by = "created_at"

                # Validate sort_order to prevent SQL injection
                if sort_order.upper() not in ["ASC", "DESC"]:
                    sort_order = "DESC"

                query += f" ORDER BY rs.{sort_by} {sort_order}"
                query += " LIMIT %s OFFSET %s"
                params.extend([limit, skip])

                cursor.execute(query, params)
                results = cursor.fetchall()

                # Convert datetime objects to strings for JSON serialization
                for row in results:
                    for key, value in row.items():
                        if isinstance(value, datetime):
                            row[key] = value.isoformat()

                return [dict(row) for row in results]
        finally:
            conn.close()

    def get_session_by_id(self, session_id: str) -> Optional[Dict[str, Any]]:
        """Retrieve a specific session by ID"""
        conn = self.get_connection()
        try:
            with conn.cursor(cursor_factory=RealDictCursor) as cursor:
                query = """
                SELECT 
                    rs.session_id, rs.version, rs.projectID as project_id, rs.directory, rs.title,
                    rs.created_at, rs.updated_at, rs.additions, rs.deletions, rs.files,
                    rs.content, rs.processed_at,
                    COALESCE(debate_status.status, 'pending') as debate_status,
                    COALESCE(ingestion_status.status, 'pending') as ingestion_status
                FROM raw_sessions rs
                LEFT JOIN (
                    SELECT session_id, 'completed' as status 
                    FROM debates 
                    WHERE debate_artifact IS NOT NULL
                ) debate_status ON rs.session_id = debate_status.session_id
                LEFT JOIN (
                    SELECT state_value as session_id, 'ingested' as status 
                    FROM ingestion_state 
                    WHERE state_key = 'last_session_id'
                ) ingestion_status ON rs.session_id = ingestion_status.session_id
                WHERE rs.session_id = %s
                """

                cursor.execute(query, (session_id,))
                result = cursor.fetchone()

                if result:
                    result = dict(result)
                    # Convert datetime objects to strings for JSON serialization
                    for key, value in result.items():
                        if isinstance(value, datetime):
                            result[key] = value.isoformat()
                    return result
                else:
                    return None
        finally:
            conn.close()

    def get_session_content(self, session_id: str) -> Optional[str]:
        """Retrieve the content of a specific session"""
        conn = self.get_connection()
        try:
            with conn.cursor() as cursor:
                query = "SELECT content FROM raw_sessions WHERE session_id = %s"
                cursor.execute(query, (session_id,))
                result = cursor.fetchone()
                return result[0] if result else None
        finally:
            conn.close()

    def get_sessions_status(self) -> Dict[str, Any]:
        """Get overall status statistics for sessions"""
        conn = self.get_connection()
        try:
            with conn.cursor() as cursor:
                # Total sessions
                cursor.execute("SELECT COUNT(*) FROM raw_sessions")
                total_sessions = cursor.fetchone()[0]

                # Sessions with debate results
                cursor.execute("""
                    SELECT COUNT(*) 
                    FROM raw_sessions rs
                    INNER JOIN debates d ON rs.session_id = d.session_id
                """)
                processed_sessions = cursor.fetchone()[0]

                # Sessions without debate results
                unprocessed_sessions = total_sessions - processed_sessions

                return {
                    "total_sessions": total_sessions,
                    "processed_sessions": processed_sessions,
                    "unprocessed_sessions": unprocessed_sessions,
                }
        finally:
            conn.close()

    def get_ingestion_state(self, key: str) -> Optional[str]:
        """Get ingestion state value"""
        conn = self.get_connection()
        try:
            with conn.cursor() as cursor:
                query = "SELECT state_value FROM ingestion_state WHERE state_key = %s"
                cursor.execute(query, (key,))
                result = cursor.fetchone()
                return result[0] if result else None
        finally:
            conn.close()

    def set_ingestion_state(self, key: str, value: str):
        """Set ingestion state value"""
        conn = self.get_connection()
        try:
            with conn.cursor() as cursor:
                query = """
                INSERT INTO ingestion_state (state_key, state_value, last_updated)
                VALUES (%s, %s, NOW())
                ON CONFLICT (state_key) 
                DO UPDATE SET state_value = EXCLUDED.state_value, last_updated = NOW()
                """
                cursor.execute(query, (key, value))
                conn.commit()
        finally:
            conn.close()

    def insert_debate_result(self, session_id: str, debate_artifact: Dict[str, Any]):
        """Insert a debate result for a session"""
        conn = self.get_connection()
        try:
            with conn.cursor() as cursor:
                query = """
                INSERT INTO debates (session_id, debate_artifact, created_at)
                VALUES (%s, %s, NOW())
                ON CONFLICT (session_id) 
                DO UPDATE SET debate_artifact = EXCLUDED.debate_artifact, created_at = NOW()
                """
                cursor.execute(query, (session_id, json.dumps(debate_artifact)))
                conn.commit()
        finally:
            conn.close()


# Global database instance
db_manager = DatabaseManager()
