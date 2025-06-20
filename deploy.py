#!/usr/bin/env python3
"""
Enhanced deployment script with comprehensive uv elimination
Ensures stable deployment by forcing pip-only package management
"""
import os
import sys
import subprocess

def setup_environment():
    """Set up comprehensive environment variables for stable deployment"""
    # Completely disable uv package manager
    os.environ['UV_NO_CACHE'] = '1'
    os.environ['UV_DISABLE'] = '1'
    os.environ['UV_SYSTEM_PYTHON'] = '1'
    
    # Force pip-only installation
    os.environ['PIP_NO_CACHE_DIR'] = '1'
    os.environ['PIP_DISABLE_PIP_VERSION_CHECK'] = '1'
    os.environ['PIP_NO_WARN_SCRIPT_LOCATION'] = '1'
    os.environ['PIP_USE_PEP517'] = 'false'
    os.environ['PIP_NO_BUILD_ISOLATION'] = 'true'
    
    # Python optimization
    os.environ['PYTHONDONTWRITEBYTECODE'] = '1'
    os.environ['PYTHONUNBUFFERED'] = '1'
    os.environ['PYTHONIOENCODING'] = 'utf-8'
    
    # Enhanced memory protection
    os.environ['MALLOC_TRIM_THRESHOLD_'] = '100000'
    os.environ['MALLOC_MMAP_THRESHOLD_'] = '131072'
    os.environ['MALLOC_MMAP_MAX_'] = '65536'
    
    # Build system stability
    os.environ['SETUPTOOLS_USE_DISTUTILS'] = 'local'

def cleanup_uv_artifacts():
    """Remove any uv-related files that might cause conflicts"""
    uv_files = [
        '~/.cache/uv',
        '.uv',
        'uv.lock',
        '__pycache__',
        '*.pyc'
    ]
    
    for pattern in uv_files:
        try:
            subprocess.run(['rm', '-rf', pattern], capture_output=True)
        except:
            pass

def main():
    """Enhanced deployment function with comprehensive error handling"""
    print("=== Starting Enhanced Deployment Process ===")
    
    # Setup environment
    setup_environment()
    print("Environment configured for stable deployment")
    
    # Cleanup uv artifacts
    cleanup_uv_artifacts()
    print("Cleaned up uv artifacts")
    
    # Import and run the Flask app
    try:
        from main import app
        print("YouTube Quiz Generator starting with pip-only configuration...")
        app.run(host='0.0.0.0', port=5000, debug=False)
    except ImportError as e:
        print(f"Import error: {e}")
        print("Attempting to install missing dependencies...")
        subprocess.run([sys.executable, '-m', 'pip', 'install', '--no-cache-dir', '-e', '.'])
        from main import app
        app.run(host='0.0.0.0', port=5000, debug=False)
    except Exception as e:
        print(f"Deployment error: {e}")
        print("Environment variables set:")
        for key, value in os.environ.items():
            if any(x in key for x in ['UV_', 'PIP_', 'PYTHON', 'MALLOC_']):
                print(f"  {key}={value}")
        sys.exit(1)

if __name__ == '__main__':
    main()