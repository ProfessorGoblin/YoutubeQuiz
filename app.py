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

# Configure the database for production performance
app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get("DATABASE_URL", "sqlite:///quiz_generator.db")
app.config["SQLALCHEMY_ENGINE_OPTIONS"] = {
    "pool_recycle": 300,
    "pool_pre_ping": True,
    "pool_size": 20,
    "max_overflow": 30,
    "pool_timeout": 30,
}

# Production optimizations
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["TEMPLATES_AUTO_RELOAD"] = False
app.config["SEND_FILE_MAX_AGE_DEFAULT"] = 31536000  # 1 year cache for static files

# Initialize the app with the extension
db.init_app(app)

with app.app_context():
    # Import models to ensure tables are created
    import models
    db.create_all()
    
    # Migration: Add columns if they don't exist
    try:
        from sqlalchemy import text
        with db.engine.connect() as conn:
            # Check ContentSession columns
            try:
                result = conn.execute(text("PRAGMA table_info(content_session)"))
                content_columns = [row[1] for row in result.fetchall()]
                
                if 'quiz_cache_json' not in content_columns:
                    conn.execute(text("ALTER TABLE content_session ADD COLUMN quiz_cache_json TEXT"))
                    conn.commit()
                    print("Added quiz_cache_json column to content_session table")
            except:
                pass  # Table might not exist in PostgreSQL
            
            # Add learning content columns to QuizSession
            try:
                # Try PostgreSQL first
                conn.execute(text("ALTER TABLE quiz_session ADD COLUMN learning_content_json TEXT"))
                print("Added learning_content_json column to quiz_session table")
            except:
                pass  # Column might already exist
                
            try:
                conn.execute(text("ALTER TABLE quiz_session ADD COLUMN learning_generated BOOLEAN DEFAULT FALSE"))
                print("Added learning_generated column to quiz_session table")
            except:
                pass  # Column might already exist
                
            conn.commit()
                    
    except Exception as e:
        print(f"Migration error (likely already applied): {e}")

# Import routes
import routes
