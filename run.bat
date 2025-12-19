@echo off
REM Windows batch script for local setup and run

echo AI03 - Fact Extraction ^& Evidence Harvesting
echo ==============================================
echo.

REM Check Python version
python --version

echo.
echo Installing dependencies...
pip install -r requirements.txt

echo.
echo Running tests...
pytest tests\ -v

echo.
echo Starting server...
echo Access the demo at: http://localhost:8000/demo
echo API documentation at: http://localhost:8000/docs
echo.

start http://localhost:8000/demo
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
