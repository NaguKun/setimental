#!/bin/bash

echo "========================================"
echo "Vietnamese Sentiment Analysis Dashboard"
echo "Quick Start Script"
echo "========================================"
echo ""

echo "Checking Python installation..."
if ! command -v python3 &> /dev/null; then
    echo "Error: Python3 not found. Please install Python 3.10+"
    exit 1
fi
python3 --version

echo ""
echo "Step 1: Creating virtual environment..."
if [ ! -d "venv" ]; then
    python3 -m venv venv
    echo "Virtual environment created."
else
    echo "Virtual environment already exists."
fi

echo ""
echo "Step 2: Activating virtual environment..."
source venv/bin/activate

echo ""
echo "Step 3: Installing dependencies..."
pip install -r requirements.txt

echo ""
echo "Step 4: Checking .env file..."
if [ ! -f ".env" ]; then
    echo "Creating .env file from template..."
    cp .env.example .env
    echo "IMPORTANT: Please edit .env file and add your API keys!"
    read -p "Press enter to continue..."
fi

echo ""
echo "Step 5: Initializing database..."
python -c "from src.database.db import db; print('Database initialized successfully!')"

echo ""
echo "========================================"
echo "Setup Complete!"
echo "========================================"
echo ""
echo "Next steps:"
echo "1. Edit .env file and add API keys (optional)"
echo "2. Run API: python run_api.py"
echo "3. Run Dashboard: python run_dashboard.py"
echo "4. Or use Docker: docker-compose up"
echo ""
echo "For more details, see README.md and SETUP_GUIDE.md"
echo ""
