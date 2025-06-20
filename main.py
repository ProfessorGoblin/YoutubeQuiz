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
    # Completely disable uv package manager
    os.environ.setdefault('UV_NO_CACHE', '1')
    os.environ.setdefault('UV_DISABLE', '1')
    os.environ.setdefault('UV_SYSTEM_PYTHON', '1')
    
    # Force pip-only installation
    os.environ.setdefault('PIP_NO_CACHE_DIR', '1')
    os.environ.setdefault('PIP_DISABLE_PIP_VERSION_CHECK', '1')
    os.environ.setdefault('PIP_NO_WARN_SCRIPT_LOCATION', '1')
    os.environ.setdefault('PIP_USE_PEP517', 'false')
    os.environ.setdefault('PIP_NO_BUILD_ISOLATION', 'true')
    
    # Python optimization to reduce build complexity
    os.environ.setdefault('PYTHONDONTWRITEBYTECODE', '1')
    os.environ.setdefault('PYTHONUNBUFFERED', '1')
    os.environ.setdefault('PYTHONIOENCODING', 'utf-8')
    
    # Enhanced memory optimization to prevent stack smashing
    os.environ.setdefault('MALLOC_TRIM_THRESHOLD_', '100000')
    os.environ.setdefault('MALLOC_MMAP_THRESHOLD_', '131072')
    os.environ.setdefault('MALLOC_MMAP_MAX_', '65536')
    
    # Build system stability flags
    os.environ.setdefault('SETUPTOOLS_USE_DISTUTILS', 'local')
    os.environ.setdefault('CC', 'gcc')
    os.environ.setdefault('CXX', 'g++')

# Setup environment before importing Flask app
setup_deployment_environment()

from app import app

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
