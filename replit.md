# YouTube Quiz Generator

## Overview

This is a Flask-based web application that transforms YouTube videos into interactive learning quizzes using Google's Gemini AI. The application extracts content from YouTube videos through multiple processing modes and generates customizable difficulty-level quizzes to enhance learning experiences.

## System Architecture

The application follows a traditional MVC (Model-View-Controller) architecture pattern with Flask as the web framework:

- **Frontend**: HTML templates with Bootstrap and custom CSS styling inspired by Khan Academy's design system
- **Backend**: Flask application with SQLAlchemy ORM for database operations
- **AI Integration**: Google Gemini 2.0 Flash model for quiz generation
- **Data Storage**: PostgreSQL database with environment variable configuration
- **Deployment**: Gunicorn WSGI server with autoscale deployment target

## Key Components

### Core Modules

1. **app.py**: Application factory and configuration
   - Initializes Flask app with SQLAlchemy
   - Configures database connection (SQLite default, PostgreSQL ready)
   - Sets up logging and proxy middleware

2. **models.py**: Database schema definitions
   - QuizSession: Stores video information and generated questions
   - QuizResult: Tracks user answers and scoring

3. **routes.py**: Request handling and business logic
   - Main page rendering
   - Quiz generation workflow
   - Result processing

4. **quiz_generator.py**: AI-powered quiz creation
   - Integrates with Google Gemini API
   - Supports multiple difficulty levels (Easy, Medium, Hard, Advanced)
   - Generates questions directly from video analysis

5. **youtube_processor.py**: Video content extraction
   - Video ID extraction from URLs
   - Transcript extraction using youtube-transcript-api
   - Video metadata processing

### Frontend Components

- **Templates**: Jinja2 templates with responsive Bootstrap design
- **Static Assets**: Modern CSS with Khan Academy-inspired styling, JavaScript for form validation and UI enhancements

## Data Flow

1. **User Input**: YouTube URL and difficulty selection
2. **Video Processing**: Extract video ID and metadata
3. **Content Analysis**: Gemini AI analyzes video content directly or via transcript
4. **Quiz Generation**: AI creates questions based on difficulty level
5. **Database Storage**: Session and questions stored in SQLAlchemy models
6. **Quiz Presentation**: Interactive quiz interface with embedded video
7. **Result Processing**: Score calculation and storage

## External Dependencies

### AI Services
- **Google Gemini API**: Primary AI service for quiz generation using gemini-2.0-flash model

### YouTube Integration
- **youtube-transcript-api**: Extract video transcripts
- **URL Processing**: Custom video ID extraction from various YouTube URL formats

### Infrastructure
- **Flask Ecosystem**: Core web framework with SQLAlchemy ORM
- **Database**: SQLite for development, PostgreSQL support via environment configuration
- **Frontend**: Bootstrap 5.3, Font Awesome icons, Google Fonts (Lato)

## Deployment Strategy

The application is configured for cloud deployment with comprehensive anti-stack-smashing fixes:

- **WSGI Server**: Gunicorn with optimized configuration (single worker, extended timeout)
- **Autoscale Target**: Configured for automatic scaling based on demand
- **Build System**: Completely eliminates uv package manager, uses pip exclusively
- **Memory Protection**: Enhanced environment variables to prevent stack smashing and memory overflow
- **Package Management**: Direct pip installation with stability flags and version pinning
- **Anti-UV Configuration**: 
  - `UV_NO_CACHE=1`: Disables uv caching completely
  - `UV_DISABLE=1`: Completely disables uv package manager
  - `UV_SYSTEM_PYTHON=1`: Forces system Python usage
  - `UV_NO_SYNC=1`: Prevents uv synchronization
  - `UV_FROZEN=1`: Freezes uv state
- **Pip-Only Installation**:
  - `PIP_NO_CACHE_DIR=1`: Prevents pip cache build issues
  - `PIP_USE_PEP517=false`: Disables PEP 517 for stability
  - `PIP_NO_BUILD_ISOLATION=true`: Uses system packages
  - `PIP_PREFER_BINARY=1`: Prefers binary packages over source
- **Memory Optimization**:
  - `MALLOC_TRIM_THRESHOLD_=100000`: Memory trimming threshold
  - `MALLOC_MMAP_THRESHOLD_=131072`: Memory mapping threshold
  - `MALLOC_MMAP_MAX_=65536`: Maximum memory mapping
  - `MALLOC_TOP_PAD_=131072`: Memory padding configuration
- **Stack Protection**:
  - `CFLAGS="-O2 -fstack-protector-strong"`: Compiler stack protection
  - `CXXFLAGS="-O2 -fstack-protector-strong"`: C++ stack protection
- **Build Files**: 
  - `build.sh`: Enhanced build script with comprehensive uv elimination
  - `deployment-config.sh`: Environment configuration script
  - `Dockerfile`: Container build with pip-only installation
  - `Procfile`: Production server configuration
  - `runtime.txt`: Python version specification
- **Port Configuration**: Internal port 5000 mapped to external port 80
- **Health Checks**: Gunicorn configured with extended timeout and preload

## Changelog

```
Changelog:
- June 20, 2025. CRITICAL FIX: Implemented comprehensive anti-stack-smashing deployment system with complete uv elimination
- June 20, 2025. ENHANCED BUILD: Created deployment-config.sh with 15+ environment variables to prevent memory overflow during package installation
- June 20, 2025. UV ELIMINATION: Added UV_DISABLE=1, UV_NO_SYNC=1, UV_FROZEN=1 flags to completely disable uv package manager
- June 20, 2025. STACK PROTECTION: Implemented compiler flags (CFLAGS, CXXFLAGS) with -fstack-protector-strong for memory safety
- June 20, 2025. MEMORY OPTIMIZATION: Enhanced malloc configuration with MALLOC_TRIM_THRESHOLD_, MALLOC_MMAP_THRESHOLD_, MALLOC_MMAP_MAX_
- June 20, 2025. BUILD SYSTEM: Upgraded build.sh with pip-only installation, dependency cleanup, and comprehensive error handling
- June 20, 2025. CONTAINER SUPPORT: Added Dockerfile with optimized pip-only build process and memory protection
- June 20, 2025. PRODUCTION CONFIG: Enhanced Procfile with single worker configuration and extended timeout for stability
- June 20, 2025. DEPLOYMENT FIX: Applied comprehensive deployment stability fixes to prevent stack smashing during package installation
- June 20, 2025. ENHANCEMENT: Added environment variables (UV_NO_CACHE, PIP_NO_CACHE_DIR, PYTHONDONTWRITEBYTECODE) to prevent memory issues during build
- June 20, 2025. BUILD SYSTEM: Modified pyproject.toml with pinned dependency versions and simplified build configuration
- June 20, 2025. STABILITY: Created build.sh script using pip instead of uv for more stable package installation
- June 20, 2025. CONFIGURATION: Added Procfile and runtime.txt for enhanced deployment compatibility
- June 20, 2025. MEMORY PROTECTION: Configured main.py with memory optimization flags to prevent buffer overflow during startup
- June 20, 2025. PRODUCTION: Implemented Webshare proxy configuration for YouTube API access in production
- June 20, 2025. MAJOR REFACTOR: Simplified to only /quiz/ and /learning/ routes, removed all caching
- June 20, 2025. ENHANCED: Every request now creates fresh sessions with no overlap or content reuse
- June 19, 2025. PRODUCTION RESET: Completely reset database for clean testing environment
- June 19, 2025. ENHANCED: Added robust title validation with graceful fallbacks to prevent corruption
- June 19, 2025. PRODUCTION FIX: Cleaned corrupted database sessions with invalid video titles ("22", "1.8K")
- June 19, 2025. CRITICAL FIX: Replaced signal-based timeouts with ThreadPoolExecutor for production compatibility
- June 19, 2025. Simplified to single /quiz/ route only by commenting out /learn/ route for cleaner session handling
- June 19, 2025. Removed remaining /content/ routes to ensure clean path structure
- June 19, 2025. PRODUCTION FIX: Added 30-second timeout handling for Gemini API calls to prevent infinite hangs
- June 19, 2025. Fixed production timeout issue with video "2hTuEYtHxB8" caused by hanging API calls
- June 19, 2025. Added API limit error handling with "API limit hit. Please try after 10 minutes" message
- June 19, 2025. CRITICAL FIX: Fixed video/content mismatch by implementing proper video title extraction
- June 19, 2025. Added BeautifulSoup for YouTube metadata scraping to get actual video titles
- June 19, 2025. CRITICAL FIX: Added direct video analysis fallback for learning content when transcripts unavailable
- June 19, 2025. Fixed YouTube transcript blocking issue affecting videos like "2Vv-BfVoq4g"
- June 19, 2025. Removed video length limit message from main description to keep it clean and focused
- June 19, 2025. Enhanced difficulty switching loading overlay with prominent spinner positioning
- June 19, 2025. Updated video length guidance to recommend videos under 45 minutes
- June 19, 2025. CRITICAL FIX: Resolved infinite loading loops with comprehensive timeout mechanisms and error handling
- June 19, 2025. Added 2-minute timeout on loading screens to prevent endless waiting in production
- June 19, 2025. Enhanced content generation error handling with proper database state management  
- June 19, 2025. Cleared corrupted database sessions and implemented better retry logic
- June 19, 2025. PRODUCTION FIX: Created fresh PostgreSQL database to resolve infinite loading loops in production
- June 19, 2025. Updated system architecture to use PostgreSQL instead of SQLite for better production stability
- June 19, 2025. Enhanced CTA button styling with greenish/bluish gradients and "Generating..." processing text
- June 19, 2025. Fixed learning content text overlap issues with comprehensive CSS positioning fixes
- June 19, 2025. REVERTED: URL hash system implementation that broke existing functionality
- June 19, 2025. Restored original /quiz/ route structure without breaking changes
- June 19, 2025. Added comprehensive error handling with catch-all route to redirect invalid URLs to home page
- June 19, 2025. Removed red borders from video container with comprehensive CSS border prevention
- June 19, 2025. Fine-tuned video container bottom margin from 24px to 16px for optimal visual spacing
- June 19, 2025. FIXED: Resolved Google Generative AI system library dependency issue with comprehensive library environment setup
- June 19, 2025. Implemented proper C++ runtime library loading using ctypes with RTLD_GLOBAL for libstdc++.so.6 compatibility
- June 19, 2025. Added lazy loading pattern for AI services to handle import errors gracefully without breaking app startup
- June 19, 2025. Verified Gemini API functionality working correctly with proper system library configuration
- June 18, 2025. REVERTED: Removed ID synchronization system that caused Method Not Allowed errors
- June 18, 2025. Simplified to natural auto-increment IDs with conflict resolution for overlapping session IDs
- June 18, 2025. Added proactive session creation to eliminate 404 errors and infinite loops
- June 18, 2025. Removed broken video sessions causing endless generation failures
- June 18, 2025. VERIFIED FIX: Database corruption completely resolved with comprehensive testing using 3 videos
- June 18, 2025. CRITICAL FIX: Resolved data integrity violation where music videos showed content from previous sessions
- June 18, 2025. Added session validation and forced fresh generation for videos without transcripts
- June 18, 2025. Enhanced loading screen with animated progress bar and fun rainbow colors
- June 18, 2025. Fixed loading screen stuck issue with improved polling mechanism
- June 18, 2025. Added proper error handling for videos without transcripts to prevent infinite retries
- June 18, 2025. Enhanced asterisk filtering for cleaner learning content formatting
- June 18, 2025. Added comprehensive asterisk filtering for cleaner learning content formatting
- June 18, 2025. Fixed session ID mismatches preventing infinite loading loops
- June 18, 2025. Added catch-all route redirecting invalid URLs to home page
- June 18, 2025. Added loading screen with meme during content generation for better UX
- June 18, 2025. Increased quiz character limit to 100K characters matching learning content
- June 18, 2025. Switched learning content generation from Perplexity to Gemini API for better reliability
- June 18, 2025. Increased learning content limit from 30K→100K characters for comprehensive coverage
- June 18, 2025. Removed artificial character limits: Quiz 8K→50K chars, Learning 6K→30K chars
- June 18, 2025. Added comprehensive transcript coverage monitoring and token counting
- June 18, 2025. Enhanced content formatting with "Title:" and "Content:" prefix removal
- June 18, 2025. Fixed YouTube branding consistency across all templates and toast messages
- June 18, 2025. Added "Choose random" button with video URL auto-population
- June 18, 2025. Fixed difficulty switching to maintain /quiz/ URL structure
- June 18, 2025. Added AJAX endpoints for dynamic content updates
- June 18, 2025. Implemented unified Learn/Quiz tab system
- June 13, 2025. Initial setup
```

## User Preferences

```
Preferred communication style: Simple, everyday language.
```