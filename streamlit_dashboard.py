import streamlit as st
import asyncio
import websockets
import json
import requests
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
            return response.json()
        else:
            st.error(f"Failed to fetch sessions: {response.status_code}")
            return []
    except Exception as e:
        st.error(f"Error fetching sessions: {str(e)}")
        return []


def trigger_ingestion():
    """Trigger manual ingestion"""
    try:
        response = requests.post(
            f"http://localhost:{config.api_port}/api/ingestion/trigger"
        )
        if response.status_code == 200:
            st.success("Ingestion triggered successfully!")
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


def get_session_content(session_id: str) -> Optional[str]:
    """Get session content"""
    try:
        response = requests.get(
            f"http://localhost:{config.api_port}/api/sessions/{session_id}/content"
        )
        if response.status_code == 200:
            return response.json().get("content", "")
        else:
            st.error(f"Failed to fetch session content: {response.status_code}")
            return None
    except Exception as e:
        st.error(f"Error fetching session content: {str(e)}")
        return None


def get_debate_result(session_id: str) -> Optional[Dict]:
    """Get debate result for a session"""
    try:
        response = requests.get(
            f"http://localhost:{config.api_port}/api/debates/{session_id}"
        )
        if response.status_code == 200:
            return response.json()
        elif response.status_code == 404:
            # Session doesn't have debate results yet
            return None
        else:
            st.error(f"Failed to fetch debate result: HTTP {response.status_code}")
            return None
    except requests.exceptions.ConnectionError:
        st.error(
            "Unable to connect to the API server. Please make sure the backend is running."
        )
        return None
    except requests.exceptions.Timeout:
        st.error("Request timed out while fetching debate results.")
        return None
    except Exception as e:
        st.error(f"Error fetching debate result: {str(e)}")
        return None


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
            trigger_ingestion()

        # Session selection and batch processing
        st.subheader("Batch Processing")
        if st.button(
            "⚡ Process Selected Sessions",
            disabled=len(st.session_state.selected_sessions) == 0,
            use_container_width=True,
        ):
            if st.session_state.selected_sessions:
                trigger_debate_processing(st.session_state.selected_sessions)

        st.write(f"Selected: {len(st.session_state.selected_sessions)} sessions")

        # Real-time updates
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

    # Fetch session data
    if not st.session_state.session_data:
        st.session_state.session_data = fetch_sessions()

    # Summary cards
    col1, col2, col3, col4 = st.columns(4)

    total_sessions = len(st.session_state.session_data)
    processed_sessions = len(
        [
            s
            for s in st.session_state.session_data
            if s.get("debate_status") == "completed"
        ]
    )
    unprocessed_sessions = total_sessions - processed_sessions

    with col1:
        st.metric("Total Sessions", total_sessions)
    with col2:
        st.metric("Processed", processed_sessions)
    with col3:
        st.metric("Unprocessed", unprocessed_sessions)
    with col4:
        st.metric(
            "Completion Rate",
            f"{(processed_sessions / total_sessions * 100):.1f}%"
            if total_sessions > 0
            else "0%",
        )

    # Recent activity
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
                    st.caption(f"Ingestion: {status}")
                with col4:
                    status = session.get("debate_status", "pending")
                    st.caption(f"Debate: {status}")
                st.divider()
    else:
        st.info("No sessions found. Trigger new ingestion to get started.")


def display_sessions():
    """Display sessions with selection and filtering"""
    st.title("📋 Session Browser")

    # Fetch session data
    if not st.session_state.session_data:
        st.session_state.session_data = fetch_sessions()

    # Filters
    col1, col2, col3 = st.columns(3)
    with col1:
        search_term = st.text_input("Search sessions", "")
    with col2:
        status_filter = st.selectbox(
            "Filter by status", ["All", "pending", "ingested", "processed"]
        )
    with col3:
        date_filter = st.date_input("Filter by date", value=None)

    # Apply filters
    filtered_sessions = st.session_state.session_data
    if search_term:
        filtered_sessions = [
            s
            for s in filtered_sessions
            if search_term.lower() in (s.get("title", "").lower() or "")
            or search_term.lower() in (s.get("session_id", "").lower() or "")
        ]

    if status_filter != "All":
        filtered_sessions = [
            s for s in filtered_sessions if s.get("debate_status") == status_filter
        ]

    # Display sessions
    st.subheader(f"Sessions ({len(filtered_sessions)})")

    for i, session in enumerate(filtered_sessions):
        # Create a container for each session
        with st.container():
            # Use columns for layout
            col1, col2, col3, col4 = st.columns([3, 2, 1, 1])

            with col1:
                # Session title and ID
                st.write(f"**{session.get('title', 'No Title')}**")
                st.caption(f"ID: {session.get('session_id', 'N/A')}")

            with col2:
                # Directory and creation date
                st.write(f"📁 {session.get('directory', 'N/A')}")
                st.caption(f"📅 {session.get('created_at', 'N/A')}")

            with col3:
                # Ingestion status
                ingestion_status = session.get("ingestion_status", "pending")
                status_emoji = (
                    "🔴"
                    if ingestion_status == "pending"
                    else "🟡"
                    if ingestion_status == "processing"
                    else "🟢"
                )
                st.write(f"{status_emoji} Ingestion: {ingestion_status}")

            with col4:
                # Debate status
                debate_status = session.get("debate_status", "pending")
                status_emoji = (
                    "🔴"
                    if debate_status == "pending"
                    else "🟡"
                    if debate_status == "processing"
                    else "🟢"
                )
                st.write(f"{status_emoji} Debate: {debate_status}")

            # Selection checkbox and action buttons
            col_check, col_preview, col_detail = st.columns([1, 1, 1])

            with col_check:
                # Selection checkbox
                checkbox_key = f"select_{session.get('session_id')}"
                if st.checkbox(
                    "Select for processing",
                    key=checkbox_key,
                    value=session.get("session_id")
                    in st.session_state.selected_sessions,
                ):
                    if (
                        session.get("session_id")
                        not in st.session_state.selected_sessions
                    ):
                        st.session_state.selected_sessions.append(
                            session.get("session_id")
                        )
                else:
                    if session.get("session_id") in st.session_state.selected_sessions:
                        st.session_state.selected_sessions.remove(
                            session.get("session_id")
                        )

            with col_preview:
                # Preview content button
                session_id_value = session.get("session_id")
                if session_id_value and st.button(
                    f"Preview Content", key=f"preview_{i}"
                ):
                    content = get_session_content(session_id_value)
                    if content:
                        with st.expander("Session Content Preview"):
                            st.code(
                                content[:1000] + "..."
                                if len(content) > 1000
                                else content,
                                language="text",
                            )

            with col_detail:
                # View details button
                if st.button(f"View Details", key=f"detail_{i}"):
                    st.session_state.current_view = "session_detail"
                    st.session_state.current_session_id = session.get("session_id")
                    st.rerun()

            st.divider()


def display_session_detail():
    """Display detailed view of a selected session"""
    session_id = st.session_state.get("current_session_id")
    if not session_id:
        st.error("No session selected")
        return

    st.title(f"Session Details: {session_id}")

    # Get session data
    session_data = None
    for session in st.session_state.session_data:
        if session.get("session_id") == session_id:
            session_data = session
            break

    if not session_data:
        st.error("Session not found")
        return

    # Display session metadata
    col1, col2 = st.columns(2)
    with col1:
        st.write(f"**Title:** {session_data.get('title', 'N/A')}")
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
    content = get_session_content(session_id)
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

    # Action buttons
    col1, col2 = st.columns(2)
    with col1:
        if st.button("← Back to Sessions"):
            st.session_state.current_view = "sessions"
            st.rerun()
    with col2:
        if st.button("🔄 Process for Debate"):
            trigger_debate_processing([session_id])


async def websocket_listener():
    """Listen for WebSocket updates with reconnection capability"""
    while True:
        try:
            uri = f"ws://localhost:{config.api_port}/ws/updates"
            async with websockets.connect(uri) as websocket:
                st.session_state.websocket_connected = True
                st.session_state.websocket_error = None

                while True:
                    message = await websocket.recv()
                    data = json.loads(message)

                    # Update session state based on message type
                    if data.get("type") == "ingestion_progress":
                        st.session_state.ingestion_status = data.get("data", {})
                    elif data.get("type") == "debate_progress":
                        st.session_state.debate_status = data.get("data", {})
                    elif data.get("type") == "ingestion_complete":
                        # Refresh session data
                        st.session_state.session_data = fetch_sessions()
                    elif data.get("type") == "debate_complete":
                        # Refresh session data
                        st.session_state.session_data = fetch_sessions()

        except websockets.exceptions.ConnectionClosed:
            st.session_state.websocket_connected = False
            st.session_state.websocket_error = "WebSocket connection closed by server"
            # Wait before attempting to reconnect
            await asyncio.sleep(5)
            continue
        except Exception as e:
            st.session_state.websocket_connected = False
            st.session_state.websocket_error = f"WebSocket connection error: {str(e)}"
            # Wait before attempting to reconnect
            await asyncio.sleep(10)
            continue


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

    # Start WebSocket listener in a non-blocking way
    if not st.session_state.get("websocket_connected", False):
        try:
            # Try to start WebSocket listener
            asyncio.create_task(websocket_listener())
        except Exception as e:
            # If we can't start the task (e.g., in some Streamlit environments),
            # we'll just show a connection status
            if "websocket_error" not in st.session_state:
                st.session_state.websocket_error = str(e)


if __name__ == "__main__":
    main()
