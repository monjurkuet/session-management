#!/usr/bin/env python3
"""
Main FastAPI application for the Session Management Dashboard
"""

import os
import sys
from fastapi import FastAPI, WebSocket
from fastapi.middleware.cors import CORSMiddleware

# Add the session-management directory to the Python path
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from dashboard.api.websocket import manager
from dashboard.api import sessions, ingestion, debates


app = FastAPI(
    title="Session Management Dashboard API",
    description="API for managing and analyzing session data",
    version="1.0.0",
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify exact origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API routers
app.include_router(sessions.router, prefix="/api", tags=["sessions"])
app.include_router(ingestion.router, prefix="/api", tags=["ingestion"])
app.include_router(debates.router, prefix="/api", tags=["debates"])


@app.get("/")
async def root():
    return {"message": "Session Management Dashboard API"}


@app.websocket("/ws/updates")
async def websocket_endpoint(websocket: WebSocket):
    await manager.connect(websocket)
    try:
        while True:
            # Keep the connection alive
            data = await websocket.receive_text()
            # Process any client messages if needed
    except Exception as e:
        manager.disconnect(websocket)


if __name__ == "__main__":
    import uvicorn
    from config_dashboard import config

    uvicorn.run(
        "dashboard.main:app", host=config.api_host, port=config.api_port, reload=True
    )
