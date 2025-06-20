#!/usr/bin/env python3
"""
Environment setup script to configure deployment variables
This script sets up environment variables to prevent stack smashing during package installation
"""
import os

def configure_deployment_environment():
    """Configure environment variables to prevent build failures and memory issues"""
    
    # Disable package caching to prevent memory issues during build
    os.environ.setdefault('UV_NO_CACHE', '1')
    os.environ.setdefault('PIP_NO_CACHE_DIR', '1')
    os.environ.setdefault('UV_CACHE_DIR', '/tmp/uv-cache')
    
    # Keep development dependencies to resolve dependency conflicts
    os.environ.setdefault('UV_DEV', '1')
    os.environ.setdefault('PYTHONPATH', '.')
    
    # Use pip instead of uv for more stable package installation
    os.environ.setdefault('UV_SYSTEM_PYTHON', '1')
    os.environ.setdefault('PIP_DISABLE_PIP_VERSION_CHECK', '1')
    
    # Reduce build complexity with simpler Python module configuration
    os.environ.setdefault('PYTHONDONTWRITEBYTECODE', '1')
    os.environ.setdefault('PYTHONUNBUFFERED', '1')
    os.environ.setdefault('PYTHONIOENCODING', 'utf-8')
    
    # Memory optimization flags
    os.environ.setdefault('MALLOC_TRIM_THRESHOLD_', '100000')
    os.environ.setdefault('MALLOC_MMAP_THRESHOLD_', '131072')
    
    # Build optimization flags
    os.environ.setdefault('SETUPTOOLS_USE_DISTUTILS', 'local')
    os.environ.setdefault('PIP_NO_WARN_SCRIPT_LOCATION', '1')
    os.environ.setdefault('PIP_DISABLE_PIP_VERSION_CHECK', '1')

if __name__ == '__main__':
    configure_deployment_environment()
    print("Environment configured for stable deployment")