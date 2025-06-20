#!/usr/bin/env python3
"""
Main entry point for YouTube Quiz Generator
Configures environment for stable deployment and starts the Flask application
"""
import os
import sys

# Configure environment variables before importing app to prevent build issues
def setup_deployment_environment():
    """Set up environment variables to prevent stack smashing and memory issues during deployment"""
    # Disable package caching which may cause memory issues during build
    os.environ.setdefault('UV_NO_CACHE', '1')
    os.environ.setdefault('PIP_NO_CACHE_DIR', '1')
    
    # Keep development dependencies to resolve dependency conflicts
    os.environ.setdefault('UV_DEV', '1')
    
    # Use pip instead of uv for more stable package installation
    os.environ.setdefault('UV_SYSTEM_PYTHON', '1')
    os.environ.setdefault('PIP_DISABLE_PIP_VERSION_CHECK', '1')
    
    # Switch to simpler Python module configuration to reduce build complexity
    os.environ.setdefault('PYTHONDONTWRITEBYTECODE', '1')
    os.environ.setdefault('PYTHONUNBUFFERED', '1')
    os.environ.setdefault('PYTHONIOENCODING', 'utf-8')
    
    # Memory optimization to prevent stack smashing
    os.environ.setdefault('MALLOC_TRIM_THRESHOLD_', '100000')
    os.environ.setdefault('MALLOC_MMAP_THRESHOLD_', '131072')

# Setup environment before importing Flask app
setup_deployment_environment()

from app import app

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
