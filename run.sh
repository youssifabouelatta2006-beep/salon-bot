#!/bin/bash

# SalonBot - WhatsApp Automation Setup & Run
echo "✨ SalonBot - WhatsApp Automation"
echo "================================"

# Check Python
if ! command -v python3 &> /dev/null; then
    echo "❌ Python3 not found. Please install Python 3.11+"
    exit 1
fi

echo "✓ Python3 found: $(python3 --version)"

# Create venv if not exists
if [ ! -d "venv" ]; then
    echo "📦 Creating virtual environment..."
    python3 -m venv venv
fi

# Activate
source venv/bin/activate

# Install deps
echo "📥 Installing requirements..."
pip install -q -r requirements.txt

# Check .env
if [ ! -f ".env" ]; then
    cp .env.example .env
    echo "⚠️  Created .env from .env.example — edit it with your API keys"
    echo "   At minimum set OPENAI_API_KEY and TWILIO_* for WhatsApp"
fi

# Run
echo ""
echo "🚀 Starting SalonBot..."
echo "   Dashboard: http://localhost:8000/dashboard"
echo "   API:       http://localhost:8000"
echo "   Health:    http://localhost:8000/health"
echo ""
python3 -m backend.main
