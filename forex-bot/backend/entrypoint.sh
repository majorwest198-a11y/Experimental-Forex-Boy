#!/bin/bash
# Backend entrypoint script for Docker

set -e

echo "🚀 Starting Forex Bot Backend..."

# Wait for MT5 terminal if needed (optional)
# This would be needed if running MT5 in the same container

# Run database migrations if any (future)
# alembic upgrade head

# Start the application
exec python main.py