from fastapi import APIRouter, HTTPException, BackgroundTasks
from typing import Dict, Any, List
import os
import sys

# Add the session-management directory to the Python path
project_root = os.path.dirname(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
)
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from dashboard.core.processor import DebateService


router = APIRouter()
debate_service = DebateService()


@router.post("/debates/process", response_model=Dict[str, Any])
async def process_debates(background_tasks: BackgroundTasks, session_ids: List[str]):
    """
    Process selected sessions through debate system.
    """
    try:
        result = await debate_service.process_debates(session_ids)
        return result
    except Exception as e:
        raise HTTPException(
            status_code=500, detail=f"Failed to process debates: {str(e)}"
        )


@router.get("/debates/{session_id}", response_model=Dict[str, Any])
async def get_debate_result(session_id: str):
    """
    Get debate results for a specific session.
    """
    try:
        result = await debate_service.get_debate_result(session_id)
        return result
    except Exception as e:
        raise HTTPException(
            status_code=500, detail=f"Failed to get debate result: {str(e)}"
        )


@router.get("/debates/status", response_model=Dict[str, Any])
async def get_debate_status():
    """
    Get current debate processing status.
    """
    try:
        status = debate_service.get_debate_status()
        return status
    except Exception as e:
        raise HTTPException(
            status_code=500, detail=f"Failed to get debate status: {str(e)}"
        )


@router.get("/debates/progress", response_model=Dict[str, Any])
async def get_debate_progress():
    """
    Get current debate processing progress.
    """
    try:
        progress = debate_service.get_debate_progress()
        return progress
    except Exception as e:
        raise HTTPException(
            status_code=500, detail=f"Failed to get debate progress: {str(e)}"
        )
