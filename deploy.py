#!/usr/bin/env python3
"""
Deployment script to set up environment and start the application
"""
import os
import sys

def setup_environment():
    """Set up environment variables for stable deployment"""
    # Disable caching to prevent memory issues
    os.environ['UV_NO_CACHE'] = '1'
    os.environ['PIP_NO_CACHE_DIR'] = '1'
    os.environ['PYTHONDONTWRITEBYTECODE'] = '1'
    os.environ['PYTHONUNBUFFERED'] = '1'
    
    # Use system Python instead of virtual environment
    os.environ['UV_SYSTEM_PYTHON'] = '1'
    
    # Set build flags for stability
    os.environ['PIP_DISABLE_PIP_VERSION_CHECK'] = '1'
    os.environ['PIP_NO_WARN_SCRIPT_LOCATION'] = '1'

def main():
    """Main deployment function"""
    setup_environment()
    
    # Import and run the Flask app
    try:
        from main import app
        print("Starting YouTube Quiz Generator...")
        app.run(host='0.0.0.0', port=5000, debug=False)
    except Exception as e:
        print(f"Error starting application: {e}")
        sys.exit(1)

if __name__ == '__main__':
    main()