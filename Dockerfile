FROM python:3.11-slim

# Set working directory
WORKDIR /app

# Set environment variables to force pip usage
ENV PIP_NO_CACHE_DIR=1
ENV PIP_DISABLE_PIP_VERSION_CHECK=1
ENV PYTHONUNBUFFERED=1
ENV UV_SYSTEM_PYTHON=1

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    g++ \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# Copy dependency files first for better caching
COPY pyproject.toml setup.py ./

# Install Python dependencies using pip (not uv) to avoid memory corruption
RUN pip install --upgrade pip setuptools wheel
RUN pip install --no-cache-dir \
    email-validator==2.2.0 \
    flask==3.1.1 \
    flask-sqlalchemy==3.1.1 \
    google-generativeai==0.8.5 \
    gunicorn==23.0.0 \
    markdown==3.8 \
    openai==1.88.0 \
    psycopg2-binary==2.9.10 \
    requests==2.32.4 \
    sqlalchemy==2.0.41 \
    werkzeug==3.1.3 \
    youtube-transcript-api==1.1.0

# Copy application code
COPY . .

# Expose port
EXPOSE 5000

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:5000/ || exit 1

# Run the application
CMD ["gunicorn", "--bind", "0.0.0.0:5000", "--workers", "2", "--timeout", "120", "main:app"]