#!/bin/bash

# Local setup and run script

echo "AI03 - Fact Extraction & Evidence Harvesting"
echo "=============================================="
echo ""

# Check Python version
python3 --version || python --version

echo ""
echo "Installing dependencies..."
pip install -r requirements.txt

echo ""
echo "Running tests..."
pytest tests/ -v

echo ""
echo "Starting server..."
echo "Access the demo at: http://localhost:8000/demo"
echo "API documentation at: http://localhost:8000/docs"
echo ""

uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
