#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."

echo "========================================"
echo " Price Prophet Setup"
echo " AI Price Tracker x Bright Data MCP"
echo "========================================"
echo ""

echo "[1/3] Installing dependencies..."
if command -v uv &>/dev/null; then uv pip install -e .; elif command -v pip3 &>/dev/null; then pip3 install -e .; fi

echo "[2/3] Setting up environment..."
[ ! -f .env ] && cp .env.example .env && echo "  Created .env — edit it with your API token and webhook URLs"

echo "[3/3] Creating data directories..."
mkdir -p data/history data/deals

echo ""
echo "========================================"
echo " Setup complete!"
echo ""
echo " 1. Edit .env with your Bright Data API token"
echo " 2. Edit watchlist.yaml with products to track"
echo " 3. Run: python3 agent.py"
echo ""
echo " Or search for a deal:"
echo "   python3 agent.py --search 'noise cancelling headphones'"
echo "========================================"
