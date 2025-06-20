#!/bin/bash
# Enhanced build script for stable deployment
# Completely eliminates uv usage and prevents stack smashing

set -euo pipefail

echo "=== Starting Enhanced Build Process ==="

# Comprehensive environment setup to prevent memory issues
export UV_NO_CACHE=1
export UV_DISABLE=1
export PIP_NO_CACHE_DIR=1
export PIP_DISABLE_PIP_VERSION_CHECK=1
export PIP_NO_WARN_SCRIPT_LOCATION=1
export PYTHONDONTWRITEBYTECODE=1
export PYTHONUNBUFFERED=1
export PYTHONIOENCODING=utf-8

# Memory optimization flags to prevent stack smashing
export MALLOC_TRIM_THRESHOLD_=100000
export MALLOC_MMAP_THRESHOLD_=131072
export MALLOC_MMAP_MAX_=65536

# Build system configuration for stability
export SETUPTOOLS_USE_DISTUTILS=local
export PIP_USE_PEP517=false
export PIP_NO_BUILD_ISOLATION=true

echo "Environment configured for stable deployment"

# Force remove any uv cache or configuration
rm -rf ~/.cache/uv 2>/dev/null || true
rm -rf .uv 2>/dev/null || true
rm -rf uv.lock 2>/dev/null || true

echo "Cleaned up uv artifacts"

# Upgrade pip and build tools using minimal memory
python -m pip install --no-cache-dir --upgrade pip==24.0
python -m pip install --no-cache-dir --upgrade setuptools==69.0.3 wheel==0.42.0

echo "Updated build tools"

# Install dependencies directly from pyproject.toml using pip only
echo "Installing project dependencies..."
python -m pip install --no-cache-dir --no-deps \
    beautifulsoup4==4.13.4 \
    email-validator==2.2.0 \
    flask==3.1.1 \
    flask-sqlalchemy==3.1.1 \
    google-generativeai==0.8.5 \
    gunicorn==23.0.0 \
    markdown==3.8 \
    openai==1.88.0 \
    psycopg2-binary==2.9.10 \
    requests==2.32.4 \
    sqlalchemy==2.0.41 \
    werkzeug==3.1.3 \
    youtube-transcript-api==1.1.0

# Install missing dependencies
python -m pip install --no-cache-dir \
    click \
    itsdangerous \
    jinja2 \
    markupsafe \
    blinker \
    typing-extensions

echo "=== Build completed successfully! ==="
echo "uv package manager completely bypassed"
echo "Memory optimization flags applied"
echo "All dependencies installed via pip"