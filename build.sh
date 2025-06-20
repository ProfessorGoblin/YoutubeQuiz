#!/bin/bash
# Build script for stable deployment
# Prevents stack smashing during package installation

set -e

echo "Setting up stable build environment..."

# Set environment variables to prevent memory issues
export UV_NO_CACHE=1
export PIP_NO_CACHE_DIR=1
export PYTHONDONTWRITEBYTECODE=1
export PYTHONUNBUFFERED=1
export UV_SYSTEM_PYTHON=1
export PIP_DISABLE_PIP_VERSION_CHECK=1
export MALLOC_TRIM_THRESHOLD_=100000
export MALLOC_MMAP_THRESHOLD_=131072

echo "Installing dependencies with pip for stability..."

# Use pip instead of uv for more stable package installation
pip install --no-cache-dir --upgrade pip setuptools wheel

# Install dependencies from pyproject.toml using pip
pip install --no-cache-dir -e .

echo "Build completed successfully!"