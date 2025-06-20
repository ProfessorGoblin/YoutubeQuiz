"""
Gemini API setup and configuration module
Handles Google Generative AI imports and initialization with proper error handling
"""
import os
import logging

# Global variables to store import status
GEMINI_AVAILABLE = False
genai = None

def setup_gemini_imports():
    """Setup Google Generative AI imports with error handling"""
    global GEMINI_AVAILABLE, genai
    
    try:
        import google.generativeai as genai_module
        genai = genai_module
        GEMINI_AVAILABLE = True
        logging.info("Google Generative AI imported successfully")
        return True
    except ImportError as e:
        logging.error(f"Google Generative AI import failed: {e}")
        GEMINI_AVAILABLE = False
        return False
    except Exception as e:
        logging.error(f"Unexpected error importing Google Generative AI: {e}")
        GEMINI_AVAILABLE = False
        return False

def get_gemini_model(api_key=None):
    """Get configured Gemini model"""
    global genai, GEMINI_AVAILABLE
    
    if not GEMINI_AVAILABLE or genai is None:
        raise RuntimeError("Google Generative AI is not available")
    
    if not api_key:
        api_key = os.environ.get("GEMINI_API_KEY")
        if not api_key:
            raise ValueError("GEMINI_API_KEY environment variable is required")
    
    try:
        genai.configure(api_key=api_key)
        model = genai.GenerativeModel('gemini-1.5-flash')
        logging.info("Gemini model configured successfully")
        return model
    except AttributeError as e:
        logging.error(f"Gemini API attribute error - package may not be fully installed: {e}")
        raise RuntimeError("Google Generative AI package is not properly installed")
    except Exception as e:
        logging.error(f"Failed to configure Gemini model: {e}")
        raise

def is_gemini_available():
    """Check if Gemini is available"""
    return GEMINI_AVAILABLE

# Initialize on import
setup_gemini_imports()