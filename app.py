import os
import sys
import logging
from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy.orm import DeclarativeBase
from werkzeug.middleware.proxy_fix import ProxyFix

# Set up library path for C++ runtime before any imports that might need it
os.environ['LD_LIBRARY_PATH'] = '/usr/lib/x86_64-linux-gnu:/lib/x86_64-linux-gnu:' + os.environ.get('LD_LIBRARY_PATH', '')

# Force reload of dynamic linker cache
try:
    import ctypes
    libc = ctypes.CDLL("libc.so.6")
except Exception:
    pass

# Set up logging
logging.basicConfig(level=logging.DEBUG)

class Base(DeclarativeBase):
    pass

db = SQLAlchemy(model_class=Base)

# Create the app
app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "dev-secret-key-change-in-production")
app.wsgi_app = ProxyFix(app.wsgi_app, x_proto=1, x_host=1)

# Configure the database
app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get("DATABASE_URL", "sqlite:///quiz_generator.db")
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
    try:
        from sqlalchemy import text
        with db.engine.connect() as conn:
            # Check if column exists
            result = conn.execute(text("PRAGMA table_info(content_session)"))
            columns = [row[1] for row in result.fetchall()]
            
            if 'quiz_cache_json' not in columns:
                conn.execute(text("ALTER TABLE content_session ADD COLUMN quiz_cache_json TEXT"))
                conn.commit()
                print("Added quiz_cache_json column to content_session table")
    except Exception as e:
        print(f"Migration error (likely already applied): {e}")

# Import routes
import routes
