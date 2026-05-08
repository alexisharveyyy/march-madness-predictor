#!/bin/bash
set -e

cd "$(dirname "$0")"

echo "=============================================="
echo "  March Madness Predictor - Setup & Launch"
echo "=============================================="
echo ""

# Setup virtual environment
if [ ! -d ".venv" ]; then
    echo "=== Creating virtual environment ==="
    python3 -m venv .venv
fi
source .venv/bin/activate

echo "=== Step 1: Installing Python dependencies ==="
pip install -r requirements.txt
echo ""

echo "=== Step 2: Scraping current season data ==="
cd src && python data_pipeline.py && cd ..
echo ""

echo "=== Step 3: Training model ==="
cd src && python model.py && cd ..
echo ""

echo "=== Step 4: Starting API server ==="
cd src && python api.py &
API_PID=$!
cd ..

# Cleanup API on exit
trap "kill $API_PID 2>/dev/null" EXIT

sleep 3
echo "API server running (PID: $API_PID)"
echo ""

echo "=== Step 5: Installing frontend dependencies ==="
cd frontend && npm install
echo ""

echo "=== Step 6: Starting frontend ==="
echo "Open http://localhost:5173 in your browser"
echo ""
npm run dev
