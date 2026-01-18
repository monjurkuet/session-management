from fastapi import APIRouter, HTTPException, Query
from typing import List, Optional
import os
import sys
import json
from datetime import datetime

# Add the session-management directory to the Python path
project_root = os.path.dirname(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
)
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from dashboard.models.session import SessionResponse
from dashboard.core.database import db_manager


router = APIRouter()


@router.get("/sessions", response_model=List[dict])
async def list_sessions(
    skip: int = Query(0, description="Number of sessions to skip"),
    limit: int = Query(50, description="Maximum number of sessions to return"),
    search: Optional[str] = Query(
        None, description="Search term to filter sessions by title or content"
    ),
    status: Optional[str] = Query(
        None, description="Filter by status (ingested, processed, etc.)"
    ),
    sort_by: str = Query("created_at", description="Field to sort by"),
    sort_order: str = Query("desc", description="Sort order (asc or desc)"),
):
    """
    List all sessions with optional filtering, pagination, and sorting.
    """
    try:
        sessions = db_manager.get_sessions(
            skip=skip, 
            limit=limit, 
            search=search, 
            status=status, 
            sort_by=sort_by, 
            sort_order=sort_order
        )
        return sessions
    except Exception as e:
        raise HTTPException(
            status_code=500, detail=f"Failed to retrieve sessions: {str(e)}"
        )


@router.get("/sessions/{session_id}", response_model=dict)
async def get_session(session_id: str):
    """
    Get details for a specific session.
    """
    try:
        session = db_manager.get_session_by_id(session_id)
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")
        return session
    except Exception as e:
        raise HTTPException(
            status_code=500, detail=f"Failed to retrieve session: {str(e)}"
        )


@router.get("/sessions/{session_id}/content")
async def get_session_content(session_id: str):
    """
    Get the content of a specific session.
    """
    try:
        content = db_manager.get_session_content(session_id)
        if content is None:
            raise HTTPException(status_code=404, detail="Session content not found")
        return {"content": content}
    except Exception as e:
        raise HTTPException(
            status_code=500, detail=f"Failed to retrieve session content: {str(e)}"
        )


@router.get("/sessions/status")
async def get_sessions_status():
    """
    Get overall status of sessions (counts by status, etc.).
    """
    try:
        status = db_manager.get_sessions_status()
        return status
    except Exception as e:
        raise HTTPException(
            status_code=500, detail=f"Failed to retrieve session status: {str(e)}"
        )
