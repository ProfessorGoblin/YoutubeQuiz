# YouTube Quiz Generator

## Overview

This is a Flask-based web application that transforms YouTube videos into interactive learning quizzes using Google's Gemini AI. The application extracts content from YouTube videos through multiple processing modes and generates customizable difficulty-level quizzes to enhance learning experiences.

## System Architecture

The application follows a traditional MVC (Model-View-Controller) architecture pattern with Flask as the web framework:

- **Frontend**: HTML templates with Bootstrap and custom CSS styling inspired by Khan Academy's design system
- **Backend**: Flask application with SQLAlchemy ORM for database operations
- **AI Integration**: Google Gemini 2.0 Flash model for quiz generation
- **Data Storage**: SQLite database (configurable to PostgreSQL via environment variables)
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
- **youtube-transcript-api**: Extract video transcripts with proxy support for production environments
- **WebshareProxyConfig**: Production proxy configuration for reliable transcript fetching
- **URL Processing**: Custom video ID extraction from various YouTube URL formats

### Infrastructure
- **Flask Ecosystem**: Core web framework with SQLAlchemy ORM
- **Database**: SQLite for development, PostgreSQL support via environment configuration
- **Frontend**: Bootstrap 5.3, Font Awesome icons, Google Fonts (Lato)

## Deployment Strategy

The application is configured for cloud deployment with:

- **WSGI Server**: Gunicorn with bind configuration for 0.0.0.0:5000
- **Autoscale Target**: Configured for automatic scaling based on demand
- **Environment Variables**: 
  - `GEMINI_API_KEY`: Required for AI functionality
  - `DATABASE_URL`: Optional PostgreSQL connection string
  - `SESSION_SECRET`: Flask session security
- **Port Configuration**: Internal port 5000 mapped to external port 80
- **Health Checks**: Gunicorn configured with port waiting and reload capabilities

## Changelog

```
Changelog:
- June 22, 2025. CRITICAL FIX: Resolved database session concurrency causing Internal Server Error 500
  * Fixed SQLAlchemy IllegalStateChangeError from concurrent database access between main and background threads
  * Enhanced background generation with separate database sessions to prevent conflicts
  * Added fallback session lookup for background threads (QuizSession table support)
  * Improved empty state visibility with enhanced CSS styling and display properties
  * Fixed JavaScript null safety checks for radio button interactions
  * IMPORTANT: Enhanced data integrity by ensuring session redirects only occur for identical video URLs to prevent cross-contamination
- June 22, 2025. SMART LOADING: Enhanced page loading to show content as soon as available and "Generating" status for ongoing processes
  * Page loads immediately when at least one content type (Quiz or Learn) is available
  * Background generation continues for missing content without killing ongoing processes
  * Shows "Generating..." status with progress bars instead of empty states for ongoing processes
  * Added "Check Progress" buttons to manually refresh generation status
  * Fixed process killing issue where completing one content type would terminate the other
  * Improved user experience with faster page loads and real-time generation feedback
- June 22, 2025. PANEL-ONLY UPDATES: Fixed "Generate Now" and "Fetch questions" to update panels without page reloads
  * "Generate Now" button uses polling mechanism with progress bar instead of redirecting to /generate_learning
  * "Fetch questions" button properly resets state and updates Quiz panel only
  * Both functions show real-time progress indicators during 60-second generation process
  * Seamless panel updates preserve user's current tab selection and quiz progress
  * Enhanced user experience with smooth transitions and no jarring page reloads
- June 22, 2025. PREVIEW SYNC COMPLETED: Fixed API routing discrepancy between preview and production environments
  * Added missing /api/generate/ route alongside existing /api/generate-quiz/ route
  * Both routes now properly handle POST requests for quiz generation with valid session IDs
  * Eliminated 405 Method Not Allowed and 404 Not Found errors in preview environment
  * Preview environment now matches production functionality for difficulty switching and quiz generation
- June 21, 2025. FETCH QUESTIONS FEATURE: Added one-click retry button for failed quiz generation
  * "Fetch questions" button appears when quiz generation fails (0 Questions shown)
  * Button styled consistently with difficulty tabs using primary blue color
  * Makes API call to generate questions for current difficulty using existing transcript
  * Shows loading state with spinner during generation process
  * Updates quiz display dynamically without page reload (consistent with difficulty switching)
- June 21, 2025. MODEL REVERT: Reverted from Gemini 2.0 Flash back to Gemini 1.5 Flash due to API availability
  * Gemini 2.0 Flash model not available in API causing production failures
  * Both Quiz and Learning Generators reverted to stable gemini-1.5-flash model
  * Fixed production error: "Learning content not available" and quiz generation failures
  * Confirmed working model availability: gemini-1.5-flash, gemini-1.5-flash-latest, gemini-1.5-flash-002
- June 20, 2025. UI IMPROVEMENTS: Enhanced button clarity and user experience
  * Updated demo video button text from "Demo video" to "Use Demo Video" for better clarity
  * Button text now clearly indicates the action users can take
  * Changed processing status text from "Choose one to start with" to "Processing the video. Just a little bit more…" for better user feedback
  * Added visual processing state that greys out difficulty selection section (50% opacity, disabled interactions)
  * Improved transcript fetch error messages to suggest using demo video when transcript fails
- June 20, 2025. NETWORK TIMEOUT INCREASED: Extended AI generation timeout from 30 to 60 seconds
  * Increased timeout for learning content generation from 30s to 60s for complex videos
  * Increased timeout for quiz generation from 30s to 60s to handle advanced difficulty levels
  * Updated Perplexity API timeout configuration to match new 60-second standard
  * Reduces timeout errors for longer video processing and complex AI generation tasks
- June 20, 2025. ENHANCED ERROR HANDLING: Improved user experience for quiz generation failures
  * Added intelligent retry mechanism with one-click retry buttons for failed quiz generation
  * Enhanced error messages with specific feedback based on error type (timeout, rate limits, memory issues)
  * Server returns 503 status with retry flag for temporary failures instead of generic 500 errors
  * Loading overlay repositioned to top with gradient styling for better visibility during generation
- June 20, 2025. PRODUCTION DEPLOYMENT READY: Application optimized and ready for deployment
  * Demo video caching system implemented for instant loading (transcript: 20,944 chars cached)
  * Loading overlay repositioned to top for better user visibility with gradient styling
  * Quiz and learning content caching integrated for demo video performance
  * All functionality tested and verified working correctly
- June 20, 2025. RAPIDAPI TRANSCRIPT INTEGRATION SUCCESSFUL: Implemented RapidAPI YouTube transcript fetching as primary method
  * RapidAPI method working excellently: 27,540 character transcript from test video
  * YouTube processor updated to use RapidAPI as primary transcript source
  * Production system functional: 20,944 characters fetched, full quiz workflow operational
  * Original YouTube Transcript API commented out for fallback implementation later
  * RapidAPI credentials integrated: API key 084a334348mshce153b9ed112782p1f3525jsn2753e0f5a8fe
  * Eliminated proxy dependency issues with reliable third-party transcript service
- June 20, 2025. WEB PROXY VERIFIED: Confirmed proxy working with credentials wqjjlzit/3181l6mw8z9o for reliable transcript fetching
- June 20, 2025. QUIZ EXPLANATIONS FIXED: Added JavaScript to display explanations when answers are selected with proper styling
- June 20, 2025. QUIZ DISPLAY FIXED: Resolved memory crashes and empty quiz display issues with smart caching approach
  * Fixed memory overflow crashes (SIGKILL errors) caused by multiple simultaneous AI generation requests
  * Implemented smart caching that generates questions once per difficulty and reuses them to prevent crashes
  * Eliminated "Internal Server Error" pages and empty quiz displays showing "0 Questions"
  * Verified quiz now displays "12 Questions" for Advanced difficulty with proper question content
  * Maintained user experience while ensuring system stability and memory efficiency
- June 20, 2025. SESSION ID COLLISION ELIMINATED: Implemented unified session ID sequence to prevent data integrity issues
  * Created unified_session_id_seq PostgreSQL sequence starting at 100 to ensure unique IDs across both session tables
  * Added get_next_unified_session_id() helper function for consistent ID generation
  * Updated generate_quiz and generate_learning routes to use unified sequence instead of auto-increment
  * Verified elimination of ID collisions where same ID could reference different videos in different session types
  * Maintained backward compatibility and user experience while ensuring data integrity
- June 20, 2025. ROUTING SIMPLIFICATION COMPLETED: Removed redundant content routes and made /quiz/ primary
  * Removed /content/quiz/ and /content/learning/ routes to eliminate routing redundancy
  * Enhanced /quiz/ route as single source for both quiz and learning content via tabs
  * Fixed QuizSession method signatures to support unified routing (get_questions, set_questions with difficulty parameters)
  * Simplified architecture: /quiz/ now handles all content types through unified QuizSession
  * Eliminated routing conflicts and streamlined user experience with single route pattern
- June 20, 2025. UNIFIED SESSION MANAGEMENT COMPLETED: Successfully implemented QuizSession as central system
  * Added learning_content_json and learning_generated columns to quiz_session table via database migration
  * Enhanced QuizSession model with unified quiz caching and learning content methods
  * Fixed missing methods: has_quiz_for_difficulty, get_quiz_cache, set_questions_for_difficulty
  * Verified both quiz and learning content work seamlessly through same QuizSession
  * Eliminated all session conflicts - QuizSession is now the single source of truth
  * Database migration completed successfully using PostgreSQL ALTER TABLE commands
- June 20, 2025. DEPLOYMENT RESET: Simplified deployment to minimal configuration avoiding UV memory corruption
  * Removed complex deployment scripts and configurations causing UV stack smashing
  * Deleted uv.lock file that triggers memory corruption during production builds
  * Created minimal setup.py with traditional setuptools for reliable dependency installation
  * Simplified pyproject.toml to basic build system configuration without UV dependencies
  * Reset Procfile to standard gunicorn configuration for clean deployment
  * Added runtime.txt specifying Python 3.11.9 for deployment compatibility
- June 20, 2025. Enhanced home page CTA buttons with greenish Quiz and bluish Learn gradients, improved visual feedback for selection and processing states
- June 20, 2025. Added web proxy layer for YouTube transcript fetching in production using WebshareProxyConfig with environment-based configuration
- June 20, 2025. Fixed learning content text overlap issue with comprehensive CSS positioning and layout improvements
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