#!/usr/bin/env python3
"""
Deployment health check to verify all dependencies are working correctly
"""
import sys
import importlib
import traceback

def check_dependency(module_name, import_path=None):
    """Check if a dependency can be imported successfully"""
    try:
        if import_path:
            module = importlib.import_module(import_path)
        else:
            module = importlib.import_module(module_name)
        return True, f"✓ {module_name} imported successfully"
    except ImportError as e:
        return False, f"✗ {module_name} import failed: {e}"
    except Exception as e:
        return False, f"✗ {module_name} error: {e}"

def main():
    """Run comprehensive health checks"""
    print("YouTube Quiz Generator - Deployment Health Check")
    print("=" * 50)
    
    # Core dependencies
    dependencies = [
        ("Flask", "flask"),
        ("SQLAlchemy", "sqlalchemy"),
        ("Flask-SQLAlchemy", "flask_sqlalchemy"),
        ("Gunicorn", "gunicorn"),
        ("Requests", "requests"),
        ("Google Generative AI", "google.generativeai"),
        ("YouTube Transcript API", "youtube_transcript_api"),
        ("Psycopg2", "psycopg2"),
        ("Werkzeug", "werkzeug"),
        ("Email Validator", "email_validator"),
        ("Markdown", "markdown"),
        ("OpenAI", "openai")
    ]
    
    all_passed = True
    for name, module in dependencies:
        passed, message = check_dependency(name, module)
        print(message)
        if not passed:
            all_passed = False
    
    print("\n" + "=" * 50)
    
    # Test core application imports
    print("Testing application modules...")
    app_modules = [
        ("Main App", "main"),
        ("Models", "models"), 
        ("Routes", "routes"),
        ("Quiz Generator", "quiz_generator"),
        ("YouTube Processor", "youtube_processor"),
        ("Learning Generator", "learning_generator")
    ]
    
    for name, module in app_modules:
        passed, message = check_dependency(name, module)
        print(message)
        if not passed:
            all_passed = False
    
    print("\n" + "=" * 50)
    if all_passed:
        print("✓ All health checks passed! Deployment ready.")
        sys.exit(0)
    else:
        print("✗ Some health checks failed. Review errors above.")
        sys.exit(1)

if __name__ == "__main__":
    main()