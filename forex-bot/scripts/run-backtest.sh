#!/bin/bash
# Run backtest script

set -e

echo "📊 Running Forex Bot Backtest..."

# Load environment
if [ -f "config/.env" ]; then
    export $(cat config/.env | grep -v '^#' | xargs)
fi

cd backend

# Activate venv if exists
if [ -d "venv" ]; then
    source venv/bin/activate
fi

# Parse arguments
SYMBOL=${1:-EURUSD}
TIMEFRAME=${2:-H1}
START=${3:-2024-01-01}
END=${4:-2024-12-31}
BALANCE=${5:-10000}

echo "Parameters:"
echo "  Symbol: $SYMBOL"
echo "  Timeframe: $TIMEFRAME"
echo "  Start: $START"
echo "  End: $END"
echo "  Initial Balance: \$$BALANCE"
echo ""

# Run backtest
python backtest.py --symbol "$SYMBOL" --timeframe "$TIMEFRAME" --start "$START" --end "$END" --balance "$BALANCE"