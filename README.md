# Session Management Dashboard

A comprehensive dashboard system for managing, analyzing, and processing session data with real-time updates.

## Overview

This system provides a complete solution for:
- Browsing and managing sessions from opencode storage
- Manual triggering of session ingestion
- Processing sessions through debate analysis
- Real-time monitoring of processing status
- Multi-session selection and batch processing

## Architecture

The system consists of:
- **FastAPI Backend**: Provides REST API endpoints and WebSocket real-time updates
- **Streamlit Frontend**: User-friendly dashboard interface
- **Processing Engine**: Handles ingestion and debate processing
- **Database Integration**: Works with existing session database schema

## Directory Structure

```
session-management/
├── dashboard/
│   ├── __init__.py
│   ├── main.py                 # FastAPI main application
│   ├── api/
│   │   ├── __init__.py
│   │   ├── sessions.py         # Session management endpoints
│   │   ├── ingestion.py        # Ingestion endpoints  
│   │   ├── debates.py          # Debate processing endpoints
│   │   └── websocket.py        # WebSocket manager
│   ├── models/
│   │   ├── __init__.py
│   │   ├── session.py          # Pydantic models for sessions
│   │   └── debate.py           # Pydantic models for debates
│   ├── core/
│   │   ├── __init__.py
│   │   ├── database.py         # Database connection and operations
│   │   └── processor.py        # Processing logic (ingestion, debate)
│   └── static/                 # Frontend assets
│       └── style.css
├── streamlit_dashboard.py      # Main Streamlit application
├── requirements_dashboard.txt  # Dashboard-specific requirements
└── config_dashboard.py         # Dashboard configuration
```

## Features

### Session Management
- Browse sessions with search, filtering, and sorting
- View session metadata and content previews
- Filter by status, date, and other criteria

### Manual Processing
- Trigger new session ingestion manually
- Process single or multiple sessions through debate analysis
- Monitor processing progress in real-time

### Real-time Updates
- WebSocket-based live status updates
- Progress bars for ongoing operations
- Live notifications for completed tasks
- Real-time log display during processing

### Batch Operations
- Select multiple sessions for processing
- Monitor progress of batch operations
- Handle errors gracefully during batch processing

## Setup

### Prerequisites
- Python 3.8+
- PostgreSQL database with existing session schema
- Access to opencode session storage directory

### Installation

 1. Install required packages:
 ```bash
 uv pip install -r requirements_dashboard.txt
 # or if uv is not available:
 # pip install -r requirements_dashboard.txt
 ```

2. Set up environment variables (or modify config_dashboard.py):
```bash
export DB_HOST=localhost
export DB_PORT=5432
export DB_NAME=session_analysis
export DB_USER=agentzero
export DB_PASSWORD=your_password
```

3. Start the FastAPI backend:
```bash
cd dashboard
python main.py
```

4. In a separate terminal, start the Streamlit frontend:
```bash
streamlit run streamlit_dashboard.py
```

## API Endpoints

### Session Endpoints
- `GET /api/sessions` - List all sessions with filtering
- `GET /api/sessions/{session_id}` - Get specific session details
- `GET /api/sessions/{session_id}/content` - Get session content
- `GET /api/sessions/status` - Get overall system status

### Ingestion Endpoints
- `POST /api/ingestion/trigger` - Manually trigger new session ingestion
- `GET /api/ingestion/status` - Get current ingestion status
- `GET /api/ingestion/progress` - Get ingestion progress

### Debate Endpoints
- `POST /api/debates/process` - Process selected sessions
- `GET /api/debates/{session_id}` - Get debate results for a session
- `GET /api/debates/status` - Get current debate processing status
- `GET /api/debates/progress` - Get debate processing progress

### WebSocket Endpoint
- `WS /ws/updates` - Real-time status updates for all operations

## Configuration

The system can be configured via environment variables or by modifying `config_dashboard.py`:

- `DB_HOST`: Database host (default: localhost)
- `DB_PORT`: Database port (default: 5432)
- `DB_NAME`: Database name (default: session_analysis)
- `DB_USER`: Database user (default: agentzero)
- `SESSION_STORAGE_PATH`: Path to opencode session storage (default: ~/.local/share/opencode/storage/session/)
- `PART_STORAGE_PATH`: Path to opencode part storage (default: ~/.local/share/opencode/storage/part/)
- `API_HOST`: API host (default: 0.0.0.0)
- `API_PORT`: API port (default: 8000)

## Usage

1. **Initial Setup**: Ensure your PostgreSQL database has the session schema and your opencode sessions are accessible
2. **Start Services**: Launch both the FastAPI backend and Streamlit frontend
3. **Browse Sessions**: Use the dashboard to view existing sessions
4. **Trigger Ingestion**: Click "Trigger New Ingestion" to import new sessions
5. **Select and Process**: Select sessions and trigger debate processing
6. **Monitor Progress**: Watch real-time updates as processing occurs
7. **View Results**: Examine processed debate results in the dashboard

## Database Schema

The system works with the following database tables (existing from the original system):
- `raw_sessions`: Stores ingested session data
- `ingestion_state`: Tracks ingestion progress
- `debates`: Stores debate results for sessions

## Future Enhancements

- Scheduled ingestion capabilities
- Advanced filtering and search
- Export functionality for session data
- Detailed analytics and reporting
- User management and permissions
- Processing queue management

## Troubleshooting

If you encounter issues:

1. Verify database connectivity and permissions
2. Check that the opencode session storage paths are accessible
3. Ensure the original agents directory files are accessible
4. Verify that both FastAPI backend and Streamlit frontend are running
5. Check that the API ports are not blocked by firewall