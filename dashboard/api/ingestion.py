from fastapi import APIRouter, HTTPException
from typing import Dict, Any
import os
import sys

# Add the session-management directory to the Python path
project_root = os.path.dirname(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
)
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from dashboard.core.processor import IngestionService


router = APIRouter()
ingestion_service = IngestionService()


@router.post("/ingestion/trigger", response_model=Dict[str, Any])
async def trigger_ingestion():
    """
    Manually trigger new session ingestion from opencode storage.
    """
    try:
        result = await ingestion_service.ingest_sessions()
        return result
    except Exception as e:
        raise HTTPException(
            status_code=500, detail=f"Failed to trigger ingestion: {str(e)}"
        )


@router.get("/ingestion/status", response_model=Dict[str, Any])
async def get_ingestion_status():
    """
    Get current ingestion status.
    """
    try:
        status = ingestion_service.get_ingestion_status()
        return status
    except Exception as e:
        raise HTTPException(
            status_code=500, detail=f"Failed to get ingestion status: {str(e)}"
        )


@router.get("/ingestion/progress", response_model=Dict[str, Any])
async def get_ingestion_progress():
    """
    Get current ingestion progress.
    """
    try:
        progress = ingestion_service.get_ingestion_progress()
        return progress
    except Exception as e:
        raise HTTPException(
            status_code=500, detail=f"Failed to get ingestion progress: {str(e)}"
        )
