#!/usr/bin/env python3
"""
Fix for Google Generative AI import issues by setting up proper library paths
"""
import os
import sys
import ctypes
import logging

def setup_library_environment():
    """Set up the environment for Google Generative AI to work properly"""
    try:
        # Set library paths
        lib_paths = [
            '/usr/lib/x86_64-linux-gnu',
            '/lib/x86_64-linux-gnu',
            '/usr/lib',
            '/lib'
        ]
        
        current_path = os.environ.get('LD_LIBRARY_PATH', '')
        new_path = ':'.join(lib_paths + [current_path] if current_path else lib_paths)
        os.environ['LD_LIBRARY_PATH'] = new_path
        
        # Try to preload the standard C++ library
        try:
            ctypes.CDLL('/usr/lib/x86_64-linux-gnu/libstdc++.so.6', mode=ctypes.RTLD_GLOBAL)
        except OSError:
            pass
            
        return True
    except Exception as e:
        logging.error(f"Failed to setup library environment: {e}")
        return False

def test_gemini_import():
    """Test if Google Generative AI can be imported"""
    try:
        import google.generativeai as genai
        return True
    except ImportError as e:
        logging.error(f"Failed to import Google Generative AI: {e}")
        return False

if __name__ == "__main__":
    setup_library_environment()
    success = test_gemini_import()
    if success:
        print("SUCCESS: Google Generative AI import working")
    else:
        print("FAILED: Google Generative AI import still not working")
        sys.exit(1)