@echo off
echo ========================================
echo Vietnamese Sentiment Analysis Dashboard
echo Quick Start Script
echo ========================================
echo.

echo Checking Python installation...
python --version
if errorlevel 1 (
    echo Error: Python not found. Please install Python 3.10+
    pause
    exit /b 1
)

echo.
echo Step 1: Creating virtual environment...
if not exist venv (
    python -m venv venv
    echo Virtual environment created.
) else (
    echo Virtual environment already exists.
)

echo.
echo Step 2: Activating virtual environment...
call venv\Scripts\activate.bat

echo.
echo Step 3: Installing dependencies...
pip install -r requirements.txt

echo.
echo Step 4: Checking .env file...
if not exist .env (
    echo Creating .env file from template...
    copy .env.example .env
    echo IMPORTANT: Please edit .env file and add your API keys!
    pause
)

echo.
echo Step 5: Initializing database...
python -c "from src.database.db import db; print('Database initialized successfully!')"

echo.
echo ========================================
echo Setup Complete!
echo ========================================
echo.
echo Next steps:
echo 1. Edit .env file and add API keys (optional)
echo 2. Run API: python run_api.py
echo 3. Run Dashboard: python run_dashboard.py
echo 4. Or use Docker: docker-compose up
echo.
echo For more details, see README.md and SETUP_GUIDE.md
echo.
pause
