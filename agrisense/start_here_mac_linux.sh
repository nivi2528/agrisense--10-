#!/usr/bin/env bash
cd "$(dirname "$0")"
echo "============================================"
echo "  AgriSense - first time setup"
echo "============================================"
if ! command -v python3 &> /dev/null; then
    echo "python3 not found. Install it from https://www.python.org/downloads/"
    exit 1
fi
echo "Installing dependencies..."
pip3 install -r requirements.txt
echo ""
echo "Starting AgriSense..."
echo "Once you see 'Running on http://127.0.0.1:5000', open that link in your browser."
echo ""
python3 app.py
