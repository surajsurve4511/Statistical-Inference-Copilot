#!/bin/bash

echo "========================================"
echo "Statistical Inference Copilot - Startup"
echo "========================================"
echo

# Function to check if a command exists
command_exists() {
    command -v "$1" >/dev/null 2>&1
}

# Check prerequisites
echo "Checking prerequisites..."
if ! command_exists python3; then
    echo "❌ Python 3 not found. Please install Python 3.8+"
    exit 1
fi

if ! command_exists Rscript; then
    echo "❌ R not found. Please install R 4.0+"
    exit 1
fi

if ! command_exists ollama; then
    echo "❌ Ollama not found. Please install Ollama from https://ollama.ai"
    exit 1
fi

echo "✅ All prerequisites found"
echo

# Start R Plumber Service
echo "Starting R Plumber Service..."
cd r_service
Rscript start_plumber.R &
R_PID=$!
cd ..
sleep 3

# Start Ollama Service
echo "Starting Ollama Service..."
ollama serve &
OLLAMA_PID=$!
sleep 3

# Start FastAPI Application
echo "Starting FastAPI Application..."
python3 main.py &
FASTAPI_PID=$!
sleep 3

echo
echo "========================================"
echo "All services are starting..."
echo "========================================"
echo
echo "R Service: http://localhost:8001"
echo "Ollama: http://localhost:11434"
echo "FastAPI: http://localhost:8000"
echo "API Docs: http://localhost:8000/docs"
echo

# Function to cleanup on exit
cleanup() {
    echo
    echo "Shutting down services..."
    kill $R_PID 2>/dev/null
    kill $OLLAMA_PID 2>/dev/null
    kill $FASTAPI_PID 2>/dev/null
    echo "All services stopped"
    exit 0
}

# Set trap for cleanup
trap cleanup SIGINT SIGTERM

# Wait for user input
echo "Press Ctrl+C to stop all services"
echo "Opening API documentation in browser..."
sleep 2

# Try to open browser (cross-platform)
if command_exists xdg-open; then
    xdg-open http://localhost:8000/docs
elif command_exists open; then
    open http://localhost:8000/docs
elif command_exists start; then
    start http://localhost:8000/docs
fi

# Keep script running
wait
