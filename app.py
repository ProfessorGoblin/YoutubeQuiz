import os
import sys
import logging
import ctypes
import time
from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy.exc import OperationalError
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

def initialize_database_with_retry(app, db, max_retries=5, base_delay=2):
    """Initialize database with retry logic to handle temporary disconnections"""
    for attempt in range(max_retries):
        try:
            with app.app_context():
                # Import models to ensure tables are created
                import models
                from sqlalchemy import text
                
                # Test database connection first
                with db.engine.connect() as conn:
                    conn.execute(text("SELECT 1"))
                
                # Create tables
                db.create_all()
                logging.info("Database tables created successfully")
                
                # Run migrations safely
                run_database_migrations(db)
                return True
                
        except OperationalError as e:
            if "endpoint has been disabled" in str(e).lower():
                logging.error(f"Database endpoint is disabled. Please enable it in the Database tab. Attempt {attempt + 1}/{max_retries}")
            else:
                logging.error(f"Database connection failed: {e}. Attempt {attempt + 1}/{max_retries}")
            
            if attempt < max_retries - 1:
                delay = base_delay * (2 ** attempt)  # Exponential backoff
                logging.info(f"Retrying in {delay} seconds...")
                time.sleep(delay)
            else:
                logging.error("Max retries reached. Starting app without database initialization.")
                return False
        except Exception as e:
            logging.error(f"Unexpected error during database initialization: {e}")
            if attempt < max_retries - 1:
                delay = base_delay * (2 ** attempt)
                time.sleep(delay)
            else:
                return False
    return False

def run_database_migrations(db):
    """Run database migrations safely with proper error handling"""
    try:
        from sqlalchemy import text, inspect
        
        with db.engine.connect() as conn:
            inspector = inspect(db.engine)
            
            # Check if we're using PostgreSQL or SQLite
            is_postgresql = db.engine.url.drivername.startswith('postgresql')
            
            # Handle ContentSession table migrations
            if 'content_session' in inspector.get_table_names():
                columns = [col['name'] for col in inspector.get_columns('content_session')]
                
                if 'quiz_cache_json' not in columns:
                    try:
                        conn.execute(text("ALTER TABLE content_session ADD COLUMN quiz_cache_json TEXT"))
                        conn.commit()
                        logging.info("Added quiz_cache_json column to content_session table")
                    except Exception as e:
                        logging.warning(f"Could not add quiz_cache_json column: {e}")
            
            # Handle QuizSession table migrations
            if 'quiz_session' in inspector.get_table_names():
                columns = [col['name'] for col in inspector.get_columns('quiz_session')]
                
                if 'learning_content_json' not in columns:
                    try:
                        conn.execute(text("ALTER TABLE quiz_session ADD COLUMN learning_content_json TEXT"))
                        conn.commit()
                        logging.info("Added learning_content_json column to quiz_session table")
                    except Exception as e:
                        logging.warning(f"Could not add learning_content_json column: {e}")
                
                if 'learning_generated' not in columns:
                    try:
                        conn.execute(text("ALTER TABLE quiz_session ADD COLUMN learning_generated BOOLEAN DEFAULT FALSE"))
                        conn.commit()
                        logging.info("Added learning_generated column to quiz_session table")
                    except Exception as e:
                        logging.warning(f"Could not add learning_generated column: {e}")
                        
    except Exception as e:
        logging.error(f"Migration error: {e}")
        # Don't fail the app if migrations fail

class Base(DeclarativeBase):
    pass

db = SQLAlchemy(model_class=Base)

# Create the app
app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "dev-secret-key-change-in-production")
app.wsgi_app = ProxyFix(app.wsgi_app, x_proto=1, x_host=1)

# Configure the database with improved connection settings
app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get("DATABASE_URL", "sqlite:///quiz_generator.db")
app.config["SQLALCHEMY_ENGINE_OPTIONS"] = {
    "pool_recycle": 300,
    "pool_pre_ping": True,
    "connect_args": {
        "connect_timeout": 10,
        "application_name": "youtube_quiz_generator"
    } if os.environ.get("DATABASE_URL") else {},
    "pool_timeout": 30,
    "pool_size": 10,
    "max_overflow": 20
}

# Initialize the app with the extension
db.init_app(app)

# Initialize database with retry logic (safe startup)
database_initialized = initialize_database_with_retry(app, db)

if not database_initialized:
    logging.warning("App started without database initialization. Database operations may fail until connection is restored.")

# Import routes
import routes
