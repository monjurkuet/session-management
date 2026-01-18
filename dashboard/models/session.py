from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime


class SessionResponse(BaseModel):
    session_id: str
    version: Optional[str] = None
    project_id: Optional[str] = None
    directory: Optional[str] = None
    title: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    additions: Optional[int] = None
    deletions: Optional[int] = None
    files: Optional[int] = None
    content: Optional[str] = None
    processed_at: Optional[datetime] = None
    ingestion_status: str = "pending"  # pending, ingested, processing, processed, error
    debate_status: str = "pending"  # pending, processing, completed, error
