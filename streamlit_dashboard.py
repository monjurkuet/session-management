import streamlit as st
import asyncio
import websockets
import json
import requests
import threading
import queue
from typing import Dict, List, Any, Optional
import os
import sys
from datetime import datetime

# Add the session-management directory to the Python path
project_root = os.path.dirname(os.path.abspath(__file__))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from config_dashboard import config


# Set page configuration
st.set_page_config(
    page_title="Session Management Dashboard",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Initialize session state
if "websocket_connected" not in st.session_state:
    st.session_state.websocket_connected = False
if "ingestion_status" not in st.session_state:
    st.session_state.ingestion_status = {}
if "debate_status" not in st.session_state:
    st.session_state.debate_status = {}
if "selected_sessions" not in st.session_state:
    st.session_state.selected_sessions = []
if "session_data" not in st.session_state:
    st.session_state.session_data = []
if "current_view" not in st.session_state:
    st.session_state.current_view = (
        "dashboard"  # dashboard, session_detail, debate_results
    )


def fetch_sessions() -> List[Dict]:
    """Fetch sessions from API"""
    try:
        response = requests.get(
            f"http://localhost:{config.api_port}/api/sessions?limit=100"
        )
        if response.status_code == 200:
            return response.json()  # API returns a list directly
        else:
            st.error(f"Failed to fetch sessions: {response.status_code}")
            return []
    except Exception as e:
        st.error(f"Error fetching sessions: {str(e)}")
        return []


def fetch_session_content(session_id: str) -> Optional[str]:
    """Fetch content for a specific session"""
    try:
        response = requests.get(
            f"http://localhost:{config.api_port}/api/sessions/{session_id}/content"
        )
        if response.status_code == 200:
            return response.text
        else:
            return None
    except Exception:
        return None


def get_debate_result(session_id: str) -> Optional[Dict]:
    """Get debate result for a session"""
    try:
        response = requests.get(
            f"http://localhost:{config.api_port}/api/debates/{session_id}"
        )
        if response.status_code == 200:
            return response.json()
        else:
            return None
    except Exception as e:
        st.error(f"Error fetching debate result: {str(e)}")
        return None


def trigger_new_ingestion():
    """Trigger new session ingestion"""
    try:
        response = requests.post(
            f"http://localhost:{config.api_port}/api/ingestion/trigger"
        )
        if response.status_code == 200:
            st.success("Ingestion triggered successfully!")
            # Refresh session data
            st.session_state.session_data = fetch_sessions()
        else:
            st.error(f"Failed to trigger ingestion: {response.status_code}")
    except Exception as e:
        st.error(f"Error triggering ingestion: {str(e)}")


def trigger_debate_processing(session_ids: List[str]):
    """Trigger debate processing for selected sessions"""
    try:
        response = requests.post(
            f"http://localhost:{config.api_port}/api/debates/process", json=session_ids
        )
        if response.status_code == 200:
            st.success(f"Debate processing triggered for {len(session_ids)} sessions!")
        else:
            st.error(f"Failed to trigger debate processing: {response.status_code}")
    except Exception as e:
        st.error(f"Error triggering debate processing: {str(e)}")


class WebSocketClient:
    """Thread-based WebSocket client for real-time updates"""

    def __init__(self, api_port: int, message_queue: queue.Queue):
        self.api_port = api_port
        self.message_queue = message_queue
        self.uri = f"ws://localhost:{api_port}/ws/updates"
        self.stop_event = threading.Event()
        self.thread = None

    def start(self):
        """Start the WebSocket client in a separate thread"""
        if self.thread and self.thread.is_alive():
            return

        self.thread = threading.Thread(target=self._run, daemon=True)
        self.thread.start()

    def stop(self):
        """Stop the WebSocket client"""
        self.stop_event.set()
        if self.thread and self.thread.is_alive():
            self.thread.join(timeout=2)

    def _run(self):
        """Main thread function - runs the asyncio event loop"""
        asyncio.run(self._websocket_loop())

    async def _websocket_loop(self):
        """Async WebSocket connection loop"""
        try:
            async with websockets.connect(self.uri) as websocket:
                self.message_queue.put(
                    {
                        "type": "connection",
                        "status": "connected",
                        "message": f"Connected to {self.uri}",
                    }
                )

                while not self.stop_event.is_set():
                    try:
                        message = await asyncio.wait_for(websocket.recv(), timeout=1.0)
                        data = json.loads(message)
                        self.message_queue.put(data)
                    except asyncio.TimeoutError:
                        continue
                    except websockets.exceptions.ConnectionClosed:
                        break
        except Exception as e:
            self.message_queue.put(
                {"type": "error", "message": f"WebSocket error: {str(e)}"}
            )


def display_sidebar():
    """Display the sidebar with navigation and controls"""
    with st.sidebar:
        st.title("📊 Session Dashboard")

        # Navigation
        if st.button("🏠 Dashboard"):
            st.session_state.current_view = "dashboard"
        if st.button("📋 Sessions"):
            st.session_state.current_view = "sessions"
        if st.button("💬 Debate Results"):
            st.session_state.current_view = "debate_results"

        st.divider()

        # Manual triggers
        st.subheader("Manual Triggers")
        if st.button("🔄 Trigger New Ingestion", use_container_width=True):
            trigger_new_ingestion()

        # Batch processing
        st.subheader("Batch Processing")
        if st.button(
            "⚡ Process Selected Sessions",
            disabled=len(st.session_state.selected_sessions) == 0,
            use_container_width=True,
        ):
            if st.session_state.selected_sessions:
                trigger_debate_processing(st.session_state.selected_sessions)
            else:
                st.warning("Please select at least one session to process.")

        st.write(f"Selected: {len(st.session_state.selected_sessions)} sessions")

        # Live status
        st.subheader("Live Status")
        with st.expander("Ingestion Status"):
            status = st.session_state.ingestion_status or {}
            st.json(status)
        with st.expander("Debate Status"):
            status = st.session_state.debate_status or {}
            st.json(status)

        # WebSocket connection status
        if st.session_state.get("websocket_connected", False):
            st.success("🟢 WebSocket: Connected")
        else:
            st.error("🔴 WebSocket: Disconnected")
            if "websocket_error" in st.session_state:
                st.caption(f"Error: {st.session_state.websocket_error}")


def display_dashboard():
    """Display the main dashboard view"""
    st.title("📋 Session Management Dashboard")

    # Fetch session data if not present
    if not st.session_state.session_data:
        st.session_state.session_data = fetch_sessions()

    # Calculate stats
    total_sessions = len(st.session_state.session_data)
    processed_sessions = len(
        [
            s
            for s in st.session_state.session_data
            if s.get("debate_status") == "completed"
        ]
    )
    unprocessed_sessions = total_sessions - processed_sessions
    completion_rate = (
        (processed_sessions / total_sessions * 100) if total_sessions > 0 else 0
    )

    # Display stats
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("Total Sessions", total_sessions)
    with col2:
        st.metric("Processed", processed_sessions)
    with col3:
        st.metric("Unprocessed", unprocessed_sessions)
    with col4:
        st.metric("Completion Rate", f"{completion_rate:.1f}%")

    # Recent sessions
    st.subheader("Recent Sessions")
    if st.session_state.session_data:
        # Show latest 10 sessions
        recent_sessions = st.session_state.session_data[:10]
        for session in recent_sessions:
            with st.container():
                col1, col2, col3, col4 = st.columns([3, 2, 1, 1])
                with col1:
                    st.write(f"**{session.get('title', 'No Title')}**")
                    st.caption(f"ID: {session.get('session_id', 'N/A')}")
                with col2:
                    st.write(f"📁 {session.get('directory', 'N/A')}")
                    st.caption(f"📅 {session.get('created_at', 'N/A')}")
                with col3:
                    status = session.get("ingestion_status", "pending")
                    color = (
                        "#00FF00"  # green
                        if status == "ingested"
                        else "#FFA500"  # orange
                        if status == "processing"
                        else "#FF0000"  # red
                    )
                    st.caption(f"Ingestion: {status}")
                    st.color_picker(
                        f"Ingestion Color",
                        value=color,
                        key=f"ing_{session.get('session_id')}",
                        disabled=True,
                    )
                with col4:
                    status = session.get("debate_status", "pending")
                    color = (
                        "#00FF00"  # green
                        if status == "completed"
                        else "#FFA500"  # orange
                        if status == "processing"
                        else "#FF0000"  # red
                    )
                    st.caption(f"Debate: {status}")
                    st.color_picker(
                        f"Debate Color",
                        value=color,
                        key=f"deb_{session.get('session_id')}",
                        disabled=True,
                    )
                st.divider()
    else:
        st.info("No sessions found. Trigger new ingestion to get started.")


def display_sessions():
    """Display all sessions with selection and filtering"""
    st.title("📋 All Sessions")

    # Fetch session data if not present
    if not st.session_state.session_data:
        st.session_state.session_data = fetch_sessions()

    # Controls
    col1, col2, col3 = st.columns([2, 1, 1])
    with col1:
        search_term = st.text_input("Search sessions", "")
    with col2:
        status_filter = st.selectbox(
            "Filter by status",
            ["All", "ingested", "pending", "processing", "completed"],
        )
    with col3:
        sort_by = st.selectbox("Sort by", ["created_at", "title"])

    # Filter and sort sessions
    filtered_sessions = st.session_state.session_data

    if search_term:
        filtered_sessions = [
            s
            for s in filtered_sessions
            if search_term.lower() in s.get("title", "").lower()
            or search_term in s.get("session_id", "")
        ]

    if status_filter != "All":
        filtered_sessions = [
            s
            for s in filtered_sessions
            if s.get("ingestion_status") == status_filter
            or s.get("debate_status") == status_filter
        ]

    filtered_sessions.sort(key=lambda x: x.get(sort_by, ""), reverse=True)

    # Selection controls
    select_all = st.checkbox("Select All Displayed Sessions")
    if select_all:
        st.session_state.selected_sessions = [
            s["session_id"] for s in filtered_sessions
        ]
    elif len(filtered_sessions) == 0:
        st.session_state.selected_sessions = []

    # Display sessions
    for session in filtered_sessions:
        session_id = session["session_id"]
        is_selected = session_id in st.session_state.selected_sessions

        col1, col2, col3, col4, col5 = st.columns([1, 3, 1, 1, 1])
        with col1:
            if st.checkbox(
                f"Select {session_id}", value=is_selected, key=f"chk_{session_id}"
            ):
                if session_id not in st.session_state.selected_sessions:
                    st.session_state.selected_sessions.append(session_id)
            else:
                if session_id in st.session_state.selected_sessions:
                    st.session_state.selected_sessions.remove(session_id)
        with col2:
            st.write(f"**{session.get('title', 'No Title')}**")
            st.caption(f"ID: {session_id}")
            st.write(f"📁 {session.get('directory', 'N/A')}")
        with col3:
            status = session.get("ingestion_status", "pending")
            color = (
                "#00FF00"  # green
                if status == "ingested"
                else "#FFA500"  # orange
                if status == "processing"
                else "#FF0000"  # red
            )
            st.caption(f"Ingestion: {status}")
        with col4:
            status = session.get("debate_status", "pending")
            color = (
                "#00FF00"  # green
                if status == "completed"
                else "#FFA500"  # orange
                if status == "processing"
                else "#FF0000"  # red
            )
            st.caption(f"Debate: {status}")
        with col5:
            if st.button("View Details", key=f"view_{session_id}"):
                st.session_state.current_view = "session_detail"
                st.session_state.current_session_id = session_id
                st.rerun()


def display_session_detail():
    """Display detailed view for a specific session"""
    session_id = st.session_state.get("current_session_id")
    if not session_id:
        st.error("No session selected")
        return

    # Fetch session data
    session_data = None
    for session in st.session_state.session_data:
        if session.get("session_id") == session_id:
            session_data = session
            break

    if not session_data:
        st.error("Session not found")
        return

    st.title(f"📋 Session: {session_data.get('title', 'No Title')}")

    # Session info
    col1, col2 = st.columns(2)
    with col1:
        st.write(f"**Session ID:** {session_id}")
        st.write(f"**Directory:** {session_data.get('directory', 'N/A')}")
        st.write(f"**Project ID:** {session_data.get('project_id', 'N/A')}")
    with col2:
        st.write(f"**Created:** {session_data.get('created_at', 'N/A')}")
        st.write(f"**Updated:** {session_data.get('updated_at', 'N/A')}")
        st.write(f"**Version:** {session_data.get('version', 'N/A')}")

    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Additions", session_data.get("additions", 0))
    with col2:
        st.metric("Deletions", session_data.get("deletions", 0))
    with col3:
        st.metric("Files", session_data.get("files", 0))

    # Content preview
    st.subheader("Content Preview")
    content = fetch_session_content(session_id)
    if content:
        st.code(content, language="text")
    else:
        st.warning("Content not available")

    # Debate results
    st.subheader("Debate Results")
    debate_result = get_debate_result(session_id)
    if debate_result:
        # Create tabs for different aspects of the debate
        tab_overview, tab_critiques, tab_synthesis = st.tabs(
            ["📊 Overview", "⚖️ Critiques", "🔍 Analysis"]
        )

        with tab_overview:
            if isinstance(debate_result, dict) and "initial_analysis" in debate_result:
                st.write("### Initial Analysis")
                st.write(debate_result["initial_analysis"])
            elif isinstance(debate_result, dict) and "summary" in debate_result:
                st.write("### Summary")
                st.write(debate_result["summary"])
            elif isinstance(debate_result, dict):
                # If it's the new format from the API
                if "meta_score" in debate_result.get("synthesis", {}).get(
                    "final_report", {}
                ):
                    meta_score = debate_result["synthesis"]["final_report"][
                        "meta_score"
                    ]
                    st.metric("Meta Score", f"{meta_score:.2f}")

                if "original_summary" in debate_result.get("synthesis", {}).get(
                    "final_report", {}
                ):
                    original_summary = debate_result["synthesis"]["final_report"][
                        "original_summary"
                    ]
                    st.write("### Objective")
                    st.write(original_summary.get("objective", "N/A"))

                    st.write("### Solutions Implemented")
                    for i, solution in enumerate(original_summary.get("solutions", [])):
                        st.write(f"{i + 1}. {solution}")

        with tab_critiques:
            if isinstance(debate_result, dict) and "critiques" in debate_result:
                for i, critique in enumerate(debate_result["critiques"]):
                    score = critique.get("score", 0)
                    critique_text = critique.get("critique", "")

                    with st.expander(
                        f"Critique {i + 1} (Score: {score:.2f})", expanded=False
                    ):
                        st.write(f"**Score:** {score:.2f}")
                        st.write(f"**Analysis:**")
                        st.write(critique_text)
            else:
                st.info("No individual critiques available")

        with tab_synthesis:
            if isinstance(debate_result, dict) and "synthesis" in debate_result:
                synthesis = debate_result["synthesis"]
                st.write("### Final Synthesis")

                if "final_report" in synthesis:
                    final_report = synthesis["final_report"]

                    if "critique_synthesis" in final_report:
                        consensus = final_report["critique_synthesis"].get(
                            "consensus", []
                        )
                        if consensus:
                            st.write("#### Consensus Points")
                            for point in consensus:
                                st.write(f"- {point}")

                        disagreements = final_report["critique_synthesis"].get(
                            "disagreements_and_improvements", []
                        )
                        if disagreements:
                            st.write("#### Areas for Improvement")
                            for item in disagreements:
                                area = item.get("area", "General")
                                concerns = item.get("concerns", [])
                                st.write(f"**{area}**:")
                                for concern in concerns:
                                    st.write(f"- {concern}")

                if "final_strategy_summary" in debate_result.get("synthesis", {}).get(
                    "final_report", {}
                ):
                    st.write("#### Strategy Summary")
                    st.write(
                        debate_result["synthesis"]["final_report"][
                            "final_strategy_summary"
                        ]
                    )
            else:
                st.info("No synthesis available")
    else:
        st.info("No debate results available for this session")


def main():
    """Main function"""
    # Display sidebar
    display_sidebar()

    # Display content based on current view
    if st.session_state.current_view == "dashboard":
        display_dashboard()
    elif st.session_state.current_view == "sessions":
        display_sessions()
    elif st.session_state.current_view == "session_detail":
        display_session_detail()
    elif st.session_state.current_view == "debate_results":
        st.title("💬 Debate Results")

        # Fetch session data to get debate results
        if not st.session_state.session_data:
            st.session_state.session_data = fetch_sessions()

        # Filter sessions that have debate results
        debate_sessions = [
            s
            for s in st.session_state.session_data
            if s.get("debate_status") == "completed"
        ]

        if debate_sessions:
            st.subheader(f"Completed Debate Results ({len(debate_sessions)})")

            for session in debate_sessions:
                session_id = session.get("session_id")
                if session_id:  # Ensure session_id is not None
                    with st.expander(
                        f"📋 {session.get('title', 'No Title')} - {session_id}"
                    ):
                        # Display debate results for this session
                        debate_result = get_debate_result(session_id)
                        if debate_result:
                            # Show a summary of the debate results
                            if isinstance(debate_result, dict):
                                # If it's the new format with synthesis
                                if (
                                    "synthesis" in debate_result
                                    and "final_report" in debate_result["synthesis"]
                                ):
                                    final_report = debate_result["synthesis"][
                                        "final_report"
                                    ]
                                    meta_score = final_report.get("meta_score", 0)
                                    st.metric("Meta Score", f"{meta_score:.2f}")

                                    # Show objective if available
                                    if "original_summary" in final_report:
                                        objective = final_report[
                                            "original_summary"
                                        ].get("objective", "")
                                        if objective:
                                            st.write(
                                                f"**Objective:** {objective[:100]}{'...' if len(objective) > 100 else ''}"
                                            )

                                    # Show number of critiques
                                    if "critiques" in debate_result:
                                        st.write(
                                            f"**Critiques:** {len(debate_result['critiques'])} analysis points"
                                        )

                                    # Show key consensus points
                                    if "critique_synthesis" in final_report:
                                        consensus = final_report[
                                            "critique_synthesis"
                                        ].get("consensus", [])
                                        if consensus:
                                            with st.expander(
                                                "Key Consensus Points", expanded=False
                                            ):
                                                for point in consensus[
                                                    :3
                                                ]:  # Show first 3 points
                                                    st.write(f"- {point}")
                        else:
                            st.info("No debate results available for this session")

                        # Show basic session info
                        col1, col2 = st.columns(2)
                        with col1:
                            st.write(
                                f"**Directory:** {session.get('directory', 'N/A')}"
                            )
                            st.write(f"**Created:** {session.get('created_at', 'N/A')}")
                        with col2:
                            st.write(
                                f"**Status:** {session.get('debate_status', 'N/A')}"
                            )
                            st.write(f"**Files:** {session.get('files', 0)}")
        else:
            st.info(
                "No completed debate results found. Process some sessions to see debate results here."
            )

    # Initialize WebSocket components
    if "message_queue" not in st.session_state:
        st.session_state.message_queue = queue.Queue()
    if "websocket_logs" not in st.session_state:
        st.session_state.websocket_logs = []
    if "websocket_client" not in st.session_state:
        st.session_state.websocket_client = None

    # Try to start WebSocket connection if needed
    if not st.session_state.get("websocket_connected", False):
        try:
            # Create WebSocket client for real-time updates based on working AgentLens approach
            ws_client = WebSocketClient(config.api_port, st.session_state.message_queue)
            ws_client.start()
            st.session_state.websocket_client = ws_client
            st.session_state.websocket_connected = True
        except Exception as e:
            st.session_state.websocket_connected = False
            st.session_state.websocket_error = f"WebSocket connection error: {str(e)}"

    # Process WebSocket messages if any
    while not st.session_state.message_queue.empty():
        try:
            message = st.session_state.message_queue.get_nowait()

            # Update session state based on message type
            if message.get("type") == "ingestion_progress":
                st.session_state.ingestion_status = message.get("data", {})
            elif message.get("type") == "debate_progress":
                st.session_state.debate_status = message.get("data", {})
            elif message.get("type") == "ingestion_complete":
                # Refresh session data
                st.session_state.session_data = fetch_sessions()
            elif message.get("type") == "debate_complete":
                # Refresh session data
                st.session_state.session_data = fetch_sessions()
        except queue.Empty:
            break


if __name__ == "__main__":
    main()
