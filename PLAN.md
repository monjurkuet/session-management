# Session Management Dashboard System Plan

## Overview
A comprehensive dashboard system for session management that includes:
- FastAPI backend for API endpoints and WebSocket real-time updates
- Streamlit frontend for user interface and dashboard functionality  
- Manual session ingestion and processing triggers
- Multi-session selection for processing
- Real-time updates using WebSockets
- Session browsing with proper organization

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

## Core Components

### 1. FastAPI Backend (`dashboard/main.py`)
- WebSocket endpoint for real-time updates
- API endpoints for:
  - Session listing and details
  - Manual ingestion triggers
  - Debate processing triggers (single/multiple sessions)
  - Status updates
  - Session content retrieval

### 2. Streamlit Frontend (`streamlit_dashboard.py`)
- **Sidebar Navigation:**
  - Session browser with search and filtering
  - Manual ingestion trigger button
  - Batch processing controls
- **Main Content Area:**
  - Session details view
  - Ingestion status panel
  - Debate processing controls
  - Real-time status updates
  - Session content preview
  - Debate results display

### 3. Processing Engine (`dashboard/core/processor.py`)
- **Ingestion Service:**
  - Manual session ingestion from opencode storage
  - Progress tracking
  - Error handling and reporting
- **Debate Service:**
  - Single/multi-session debate processing
  - Progress tracking for each session
  - Real-time status reporting

### 4. WebSocket System (`dashboard/api/websocket.py`)
- Connection manager for real-time updates
- Broadcast system for:
  - Ingestion progress updates
  - Debate processing status
  - Session processing completion notifications
  - Error notifications

## Key Features

### Session Management
- Browse sessions with search, filtering, and sorting
- View session metadata: ID, title, creation date, status
- Preview session content before processing
- Select single or multiple sessions for processing

### Manual Triggers
- **Ingestion Trigger:** Manually scan and ingest new sessions
- **Debate Processing:** Process selected sessions through debate system
- **Batch Operations:** Process multiple sessions at once with progress tracking

### Real-time Updates
- WebSocket-based status updates
- Progress bars for ongoing operations
- Live notifications for completed tasks
- Real-time log display during processing

### Processing Capabilities
- **Session Ingestion:** Ingest from opencode storage to database
- **Debate Analysis:** Run multi-agent debate analysis on sessions
- **Status Tracking:** Monitor processing status for all operations
- **Error Handling:** Comprehensive error reporting and recovery

### Data Organization
- **Session Browser:** Organize sessions by date, status, and other criteria
- **Filtering:** Filter by date range, status, project, etc.
- **Search:** Search sessions by title or content
- **Status Indicators:** Visual indicators for ingestion and debate status

## API Endpoints

### Session Endpoints
- `GET /api/sessions` - List all sessions with pagination and filtering
- `GET /api/sessions/{session_id}` - Get specific session details
- `GET /api/sessions/{session_id}/content` - Get session content
- `GET /api/sessions/status` - Get overall system status

### Ingestion Endpoints
- `POST /api/ingestion/trigger` - Manually trigger new session ingestion
- `GET /api/ingestion/status` - Get current ingestion status
- `GET /api/ingestion/progress` - Get ingestion progress

### Debate Endpoints
- `POST /api/debates/process` - Process selected sessions (request body with session IDs)
- `GET /api/debates/{session_id}` - Get debate results for a session
- `GET /api/debates/status` - Get current debate processing status
- `GET /api/debates/progress` - Get debate processing progress

### WebSocket Endpoints
- `WS /ws/updates` - Real-time status updates for all operations

## Real-time Update System
- WebSocket connection with automatic reconnect
- Three types of updates:
  1. **Progress Updates:** Processing progress for ingestion/debate
  2. **Status Updates:** Changes in session status
  3. **Notification Updates:** Completion/error messages
- Event-driven architecture with topic-based routing

## Configuration
- Dashboard-specific config file with:
  - Database connection settings
  - Ingestion source paths
  - Processing settings
  - WebSocket settings

## Database Integration
- Use existing `raw_sessions`, `ingestion_state`, and `debates` tables
- Add new tables if needed for dashboard-specific tracking
- Maintain compatibility with existing ingestion and debate systems

## User Interface Features
- **Dashboard View:** Overview of system status and recent activity
- **Session Browser:** Grid/list view of all sessions with filtering
- **Processing Control Panel:** Manual trigger buttons with progress indicators
- **Real-time Log:** Live log of all operations
- **Results Display:** View debate artifacts and analysis results
- **Batch Operations:** Select multiple sessions for bulk processing

## Additional Features to Consider
- **Scheduled Ingestion:** Optional automatic periodic scans
- **Processing Queue:** Queue management for handling multiple requests
- **Export/Import:** Export session results in various formats
- **Admin Panel:** User management and system configuration
- **Performance Monitoring:** Track processing times and system performance
- **Integration Hooks:** Webhooks for external system notifications

## Implementation Priority
1. **Phase 1:** Basic FastAPI backend with session listing
2. **Phase 2:** Streamlit frontend with session browser
3. **Phase 3:** Ingestion trigger functionality
4. **Phase 4:** Debate processing with single session
5. **Phase 5:** WebSocket real-time updates
6. **Phase 6:** Batch processing and multi-session selection
7. **Phase 7:** Advanced features and UI enhancements