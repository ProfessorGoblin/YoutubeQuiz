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

# Configure the database - temporarily use SQLite until PostgreSQL is fixed
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///quiz_generator.db"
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
    
    # Initialize session counter if it doesn't exist
    from models import SessionCounter
    if not SessionCounter.query.first():
        initial_counter = SessionCounter()
        initial_counter.last_id = 0
        db.session.add(initial_counter)
        db.session.commit()
        print("Initialized unified session counter")
    
    # Migration: Add columns if they don't exist (SQLite compatible)
    try:
        from sqlalchemy import text, inspect
        inspector = inspect(db.engine)
        
        # Check if tables exist and add missing columns
        try:
            # Add learning content columns to QuizSession if table exists
            if 'quiz_session' in inspector.get_table_names():
                columns = [col['name'] for col in inspector.get_columns('quiz_session')]
                
                with db.engine.connect() as conn:
                    if 'learning_content_json' not in columns:
                        conn.execute(text("ALTER TABLE quiz_session ADD COLUMN learning_content_json TEXT"))
                        print("Added learning_content_json column to quiz_session table")
                    
                    if 'learning_generated' not in columns:
                        conn.execute(text("ALTER TABLE quiz_session ADD COLUMN learning_generated BOOLEAN DEFAULT 0"))
                        print("Added learning_generated column to quiz_session table")
                        
                    conn.commit()
                
        except Exception as e:
            print(f"Column migration info: {e}")
                    
    except Exception as e:
        print(f"Migration error (likely already applied): {e}")

# Import routes
import routes
