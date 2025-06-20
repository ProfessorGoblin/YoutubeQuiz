#!/bin/bash
# Production deployment script with uv memory corruption fix

set -e  # Exit on any error

echo "YouTube Quiz Generator - Production Deployment"
echo "============================================="

# Disable uv and force pip usage
export UV_SYSTEM_PYTHON=0
export PIP_NO_CACHE_DIR=1
export PIP_DISABLE_PIP_VERSION_CHECK=1
export PYTHONUNBUFFERED=1

# Kill any existing uv processes
pkill -f uv || true

echo "Installing dependencies with stable pip..."

# Upgrade pip first
python -m pip install --upgrade pip setuptools wheel

# Install dependencies sequentially to avoid memory spikes
DEPENDENCIES=(
    "email-validator==2.2.0"
    "flask==3.1.1"
    "flask-sqlalchemy==3.1.1"
    "google-generativeai==0.8.5"
    "gunicorn==23.0.0"
    "markdown==3.8"
    "openai==1.88.0"
    "psycopg2-binary==2.9.10"
    "requests==2.32.4"
    "sqlalchemy==2.0.41"
    "werkzeug==3.1.3"
    "youtube-transcript-api==1.1.0"
)

for dep in "${DEPENDENCIES[@]}"; do
    echo "Installing $dep..."
    python -m pip install --no-cache-dir --no-deps "$dep" || {
        echo "Retrying $dep with dependencies..."
        python -m pip install --no-cache-dir "$dep"
    }
done

echo "All dependencies installed successfully!"

# Verify installation
echo "Verifying installation..."
python -c "
import sys
modules = ['flask', 'sqlalchemy', 'google.generativeai', 'gunicorn']
for module in modules:
    try:
        __import__(module)
        print(f'✓ {module}')
    except ImportError as e:
        print(f'✗ {module}: {e}')
        sys.exit(1)
print('All core modules verified!')
"

# Initialize database
echo "Initializing database..."
python -c "
from app import app, db
with app.app_context():
    db.create_all()
    print('Database initialized successfully!')
"

# Start the application
echo "Starting YouTube Quiz Generator..."
exec gunicorn --bind 0.0.0.0:${PORT:-5000} --workers 2 --timeout 120 --preload main:app