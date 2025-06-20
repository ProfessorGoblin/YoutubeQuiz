#!/bin/bash
# Deployment script to handle dependencies more reliably

set -e  # Exit on any error

echo "Starting deployment setup..."

# Install dependencies using pip instead of uv to avoid memory corruption
echo "Installing dependencies with pip..."
pip install --no-cache-dir --upgrade pip
pip install --no-cache-dir email-validator>=2.2.0
pip install --no-cache-dir flask>=3.1.1
pip install --no-cache-dir flask-sqlalchemy>=3.1.1
pip install --no-cache-dir google-generativeai>=0.8.5
pip install --no-cache-dir gunicorn>=23.0.0
pip install --no-cache-dir markdown>=3.8
pip install --no-cache-dir openai>=1.88.0
pip install --no-cache-dir psycopg2-binary>=2.9.10
pip install --no-cache-dir requests>=2.32.4
pip install --no-cache-dir sqlalchemy>=2.0.41
pip install --no-cache-dir werkzeug>=3.1.3
pip install --no-cache-dir youtube-transcript-api>=1.1.0

echo "Dependencies installed successfully"

# Start the application
echo "Starting application..."
exec gunicorn --bind 0.0.0.0:5000 main:app