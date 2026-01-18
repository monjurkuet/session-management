from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from datetime import datetime


class Critique(BaseModel):
    score: float
    critique: str


class InitialAnalysis(BaseModel):
    summary: str
    key_topics: List[str]
    hypothesized_strategy: str
    extracted_code_snippets: List[Dict[str, Any]]


class DebateArtifact(BaseModel):
    critiques: List[Critique]
    synthesis: Dict[str, Any]
    initial_analysis: InitialAnalysis


class DebateResponse(BaseModel):
    id: Optional[int] = None
    session_id: str
    debate_artifact: Optional[DebateArtifact] = None
    created_at: Optional[datetime] = None
