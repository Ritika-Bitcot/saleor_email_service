#!/bin/bash

# Saleor Webhook Email Service Startup Script

echo "Starting Saleor Webhook Email Service..."

# Check if .env file exists
if [ ! -f .env ]; then
    echo "Error: .env file not found. Please create it based on .env.example"
    exit 1
fi

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
fi

# Activate virtual environment
source venv/bin/activate

# Install dependencies
echo "Installing dependencies..."
pip install -r requirements.txt

# Start the FastAPI application
echo "Starting FastAPI application on http://localhost:8000"
uvicorn main:app --reload --host 0.0.0.0 --port 8000
