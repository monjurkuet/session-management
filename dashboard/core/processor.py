import asyncio
import os
import sys
from typing import Dict, Any, List, Optional
from datetime import datetime
import json

# Add the session-management directory to the Python path
project_root = os.path.dirname(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
)
if project_root not in sys.path:
    sys.path.insert(0, project_root)

# Import from the original agents directory for session ingestion and debate logic
agents_dir = os.path.join(project_root, "..", "agent0", "agents")
if agents_dir not in sys.path:
    sys.path.insert(0, agents_dir)

from config_dashboard import config
from dashboard.core.database import db_manager
from dashboard.api.websocket import manager


class IngestionService:
    def __init__(self):
        self.is_ingesting = False
        self.progress = 0
        self.total_sessions = 0
        self.processed_sessions = 0
        self.last_error = None

    async def ingest_sessions(self) -> Dict[str, Any]:
        """Manually trigger ingestion of new sessions from opencode storage"""
        if self.is_ingesting:
            return {
                "status": "already_ingesting",
                "message": "Ingestion is already in progress",
            }

        self.is_ingesting = True
        self.last_error = None

        try:
            # Import session ingestor from the original agents directory
            from session_ingestor import ingest_sessions

            # Call the original ingest_sessions function
            result = ingest_sessions()

            # Update progress via WebSocket
            await manager.broadcast(
                {
                    "type": "ingestion_progress",
                    "data": {
                        "progress": 100,
                        "status": "completed",
                        "message": f"Ingested {result.get('new_sessions', 0)} new sessions",
                    },
                }
            )

            return {
                "status": "success",
                "message": f"Successfully ingested {result.get('new_sessions', 0)} new sessions",
                "details": result,
            }
        except Exception as e:
            self.last_error = str(e)
            await manager.broadcast(
                {"type": "ingestion_error", "data": {"error": str(e)}}
            )
            return {"status": "error", "message": f"Ingestion failed: {str(e)}"}
        finally:
            self.is_ingesting = False

    def get_ingestion_status(self) -> Dict[str, Any]:
        """Get current ingestion status"""
        return {
            "is_ingesting": self.is_ingesting,
            "last_error": self.last_error,
            "last_ingestion_time": db_manager.get_ingestion_state(
                "last_ingestion_time"
            ),
            "last_session_id": db_manager.get_ingestion_state("last_session_id"),
        }

    def get_ingestion_progress(self) -> Dict[str, Any]:
        """Get current ingestion progress"""
        return {
            "progress": self.progress,
            "total_sessions": self.total_sessions,
            "processed_sessions": self.processed_sessions,
            "is_ingesting": self.is_ingesting,
        }


class DebateService:
    def __init__(self):
        self.is_processing = False
        self.processing_queue = []
        self.processed_count = 0
        self.total_to_process = 0
        self.last_error = None

    async def process_debates(self, session_ids: List[str]) -> Dict[str, Any]:
        """Process debates for a list of session IDs"""
        if self.is_processing:
            return {
                "status": "already_processing",
                "message": "Debate processing is already in progress",
            }

        self.is_processing = True
        self.processing_queue = session_ids[:]
        self.total_to_process = len(session_ids)
        self.processed_count = 0
        self.last_error = None

        try:
            # Import debate functions from the original agents directory
            from debug_debate import process_single_session
            from debate_club.orchestrator import run_debate

            results = []

            for session_id in session_ids:
                try:
                    # Update progress via WebSocket
                    progress = int((self.processed_count / len(session_ids)) * 100)
                    await manager.broadcast(
                        {
                            "type": "debate_progress",
                            "data": {
                                "session_id": session_id,
                                "progress": progress,
                                "status": "processing",
                                "message": f"Processing debate for session {session_id} ({self.processed_count + 1}/{len(session_ids)})",
                            },
                        }
                    )

                    # Run debate for the session
                    debate_result = await run_debate(session_id)

                    # Store the debate result in the database
                    db_manager.insert_debate_result(session_id, debate_result)

                    results.append(
                        {
                            "session_id": session_id,
                            "status": "completed",
                            "result": debate_result,
                        }
                    )

                    self.processed_count += 1

                    # Update progress via WebSocket
                    progress = int((self.processed_count / len(session_ids)) * 100)
                    await manager.broadcast(
                        {
                            "type": "debate_progress",
                            "data": {
                                "session_id": session_id,
                                "progress": progress,
                                "status": "completed",
                                "message": f"Completed debate for session {session_id} ({self.processed_count}/{len(session_ids)})",
                            },
                        }
                    )

                except Exception as e:
                    self.last_error = str(e)
                    results.append(
                        {"session_id": session_id, "status": "error", "error": str(e)}
                    )

                    await manager.broadcast(
                        {
                            "type": "debate_error",
                            "data": {"session_id": session_id, "error": str(e)},
                        }
                    )

            # Final update via WebSocket
            await manager.broadcast(
                {
                    "type": "debate_complete",
                    "data": {
                        "total_processed": len(
                            [r for r in results if r["status"] == "completed"]
                        ),
                        "total_errors": len(
                            [r for r in results if r["status"] == "error"]
                        ),
                        "message": f"Completed debate processing for {len(results)} sessions",
                    },
                }
            )

            return {
                "status": "success",
                "message": f"Completed debate processing for {len(results)} sessions",
                "results": results,
            }
        except Exception as e:
            self.last_error = str(e)
            await manager.broadcast({"type": "debate_error", "data": {"error": str(e)}})
            return {"status": "error", "message": f"Debate processing failed: {str(e)}"}
        finally:
            self.is_processing = False
            self.processing_queue = []

    async def get_debate_result(self, session_id: str) -> Optional[Dict[str, Any]]:
        """Get debate result for a specific session"""
        # Get the debate from the database
        conn = db_manager.get_connection()
        try:
            with conn.cursor() as cursor:
                query = "SELECT debate_artifact FROM debates WHERE session_id = %s"
                cursor.execute(query, (session_id,))
                result = cursor.fetchone()

                if result and result[0]:
                    debate_artifact = result[0]
                    # Check if it's already a dict (psycopg2 might auto-decode JSON)
                    if isinstance(debate_artifact, dict):
                        return debate_artifact
                    elif isinstance(debate_artifact, str):
                        # If it's a string, parse it as JSON
                        return json.loads(debate_artifact)
                    else:
                        # Handle other types if needed
                        return debate_artifact
                else:
                    return None
        finally:
            conn.close()

    def get_debate_status(self) -> Dict[str, Any]:
        """Get current debate processing status"""
        return {
            "is_processing": self.is_processing,
            "processing_queue_length": len(self.processing_queue),
            "processed_count": self.processed_count,
            "total_to_process": self.total_to_process,
            "last_error": self.last_error,
        }

    def get_debate_progress(self) -> Dict[str, Any]:
        """Get current debate processing progress"""
        if self.total_to_process > 0:
            progress = int((self.processed_count / self.total_to_process) * 100)
        else:
            progress = 0

        return {
            "progress": progress,
            "total_to_process": self.total_to_process,
            "processed_count": self.processed_count,
            "remaining": self.total_to_process - self.processed_count,
            "is_processing": self.is_processing,
            "queue": self.processing_queue,
        }
