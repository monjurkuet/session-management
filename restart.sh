#!/bin/bash

# Restart script for Session Management Dashboard
# This script kills any processes using the required ports and starts both the API and UI

set -e

echo "Restarting Session Management Dashboard..."

# Function to kill processes on specific ports
kill_port() {
    local port=$1
    echo "Checking for processes on port $port..."
    local pids=$(lsof -t -i:$port)
    if [ -n "$pids" ]; then
        echo "Killing processes on port $port (PIDs: $pids)..."
        kill -9 $pids 2>/dev/null || true
        sleep 2  # Wait a moment for the port to be released
    else
        echo "No processes found on port $port"
    fi
}

# Kill processes on dashboard ports
kill_port 8000  # FastAPI backend
kill_port 8502  # Streamlit frontend (as specified in start.sh)

# Also kill any general uvicorn or streamlit processes that might be running
echo "Killing any existing uvicorn/streamlit processes..."
pkill -f "uvicorn" 2>/dev/null || true
pkill -f "streamlit" 2>/dev/null || true
sleep 3  # Wait for processes to be fully terminated

# Function to start the FastAPI backend
start_backend() {
    echo "Starting FastAPI backend..."
    cd dashboard
    # Use uv to run the backend
    uv run uvicorn main:app --host 0.0.0.0 --port 8000 --reload &
    BACKEND_PID=$!
    cd ..
    echo "Backend started with PID: $BACKEND_PID"
}

# Function to start the Streamlit frontend
start_frontend() {
    echo "Starting Streamlit frontend..."
    # Use uv to run streamlit
    uv run streamlit run streamlit_dashboard.py --server.port=8502 --server.address=0.0.0.0 &
    FRONTEND_PID=$!
    echo "Frontend started with PID: $FRONTEND_PID"
}

# Function to stop all processes
stop_all() {
    echo "Stopping all processes..."
    if [ ! -z "$BACKEND_PID" ]; then
        kill $BACKEND_PID 2>/dev/null || true
    fi
    if [ ! -z "$FRONTEND_PID" ]; then
        kill $FRONTEND_PID 2>/dev/null || true
    fi
    # Kill any remaining uvicorn/streamlit processes
    pkill -f "uvicorn" 2>/dev/null || true
    pkill -f "streamlit" 2>/dev/null || true
    echo "All processes stopped."
}

# Set up signal handling
trap stop_all INT TERM

# Check if uv is available, install if not
if ! command -v uv &> /dev/null; then
    echo "Installing uv..."
    pip install uv
fi

# Check if required packages are installed
echo "Checking requirements..."
if ! python -c "import fastapi" 2>/dev/null; then
    echo "Installing requirements with uv..."
    uv pip install -r requirements.txt
fi

# Check if streamlit is available
if ! python -c "import streamlit" 2>/dev/null; then
    echo "Installing requirements with uv..."
    uv pip install -r requirements.txt
fi

echo "Starting services..."
start_backend
sleep 5  # Give backend time to start
start_frontend

echo "Services started successfully!"
echo "Backend: http://localhost:8000"
echo "Frontend: http://localhost:8502"
echo ""
echo "Press Ctrl+C to stop all services"

# Wait for both processes
wait $BACKEND_PID $FRONTEND_PID