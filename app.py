import os
import sys
import logging
import ctypes
from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy.orm import DeclarativeBase
from werkzeug.middleware.proxy_fix import ProxyFix

# Comprehensive fix for Google Generative AI system library dependencies
def setup_gemini_environment():
    """Set up environment for Google Generative AI to work properly"""
    try:
        # Set multiple library search paths
        lib_paths = [
            '/usr/lib/x86_64-linux-gnu',
            '/lib/x86_64-linux-gnu',
            '/usr/lib',
            '/lib',
            '/usr/local/lib'
        ]
        
        current_path = os.environ.get('LD_LIBRARY_PATH', '')
        new_paths = [p for p in lib_paths if os.path.exists(p)]
        if current_path:
            new_paths.append(current_path)
        os.environ['LD_LIBRARY_PATH'] = ':'.join(new_paths)
        
        # Pre-load essential libraries using ctypes with RTLD_GLOBAL
        essential_libs = [
            '/usr/lib/x86_64-linux-gnu/libstdc++.so.6',
            '/lib/x86_64-linux-gnu/libgcc_s.so.1',
            '/lib/x86_64-linux-gnu/libc.so.6'
        ]
        
        for lib_path in essential_libs:
            if os.path.exists(lib_path):
                try:
                    ctypes.CDLL(lib_path, mode=ctypes.RTLD_GLOBAL)
                except OSError:
                    continue
                    
        return True
    except Exception as e:
        logging.error(f"Failed to setup Gemini environment: {e}")
        return False

# Set up the environment before any other imports
setup_gemini_environment()

# Set up logging
logging.basicConfig(level=logging.DEBUG)

class Base(DeclarativeBase):
    pass

db = SQLAlchemy(model_class=Base)

# Create the app
app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "dev-secret-key-change-in-production")
app.wsgi_app = ProxyFix(app.wsgi_app, x_proto=1, x_host=1)

# Production environment detection
IS_PRODUCTION = (
    os.environ.get('REPLIT_DEPLOYMENT') == '1' or 
    os.environ.get('REPL_DEPLOYMENT') == '1' or
    'replit.app' in os.environ.get('REPLIT_DOMAINS', '')
)

# Configure the database with production-ready settings
database_url = os.environ.get("DATABASE_URL", "sqlite:///quiz_generator.db")
app.config["SQLALCHEMY_DATABASE_URI"] = database_url

if IS_PRODUCTION:
    logging.info("Production environment detected - applying enhanced configurations")
    app.config["SQLALCHEMY_ENGINE_OPTIONS"] = {
        "pool_recycle": 280,
        "pool_pre_ping": True,
        "pool_timeout": 20,
        "pool_size": 5,
        "max_overflow": 10,
        "connect_args": {"connect_timeout": 30} if "postgresql" in database_url else {}
    }
    # Production security settings
    app.config['SESSION_COOKIE_SECURE'] = True
    app.config['SESSION_COOKIE_HTTPONLY'] = True
    app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'
else:
    logging.info("Development environment detected")
    app.config["SQLALCHEMY_ENGINE_OPTIONS"] = {
        "pool_recycle": 300,
        "pool_pre_ping": True,
    }

# Initialize the app with the extension
db.init_app(app)

with app.app_context():
    # Import models to ensure tables are created
    import models
    db.create_all()
    
    # Migration: Add quiz_cache_json column if it doesn't exist
    # Production-ready database migration
    try:
        from sqlalchemy import text, inspect
        inspector = inspect(db.engine)
        
        # Check if content_session table exists and get its columns
        if inspector.has_table('content_session'):
            columns = [col['name'] for col in inspector.get_columns('content_session')]
            
            if 'quiz_cache_json' not in columns:
                with db.engine.connect() as conn:
                    # Use PostgreSQL compatible syntax
                    conn.execute(text("ALTER TABLE content_session ADD COLUMN quiz_cache_json TEXT"))
                    conn.commit()
                    print("Added quiz_cache_json column to content_session table")
    except Exception as e:
        print(f"Migration error (likely already applied): {e}")

# Import routes
import routes
