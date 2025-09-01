# YouTube Quiz Generator

## Overview
This Flask-based web application generates interactive quizzes from YouTube videos using Google's Gemini AI. It aims to enhance learning by extracting video content and creating customizable quizzes across various difficulty levels. The project envisions transforming passive video consumption into active learning experiences, with potential for broader educational and training applications.

## User Preferences
Preferred communication style: Simple, everyday language.

## System Architecture
The application uses a Model-View-Controller (MVC) architecture with Flask. The frontend features HTML templates styled with Bootstrap and custom CSS, drawing inspiration from Khan Academy's design system. The backend is a Flask application utilizing SQLAlchemy for ORM, connecting to a SQLite database by default (with PostgreSQL support). Google's Gemini 2.0 Flash model handles AI-powered quiz generation. Key modules include `app.py` for configuration, `models.py` for database schema, `routes.py` for request handling, `quiz_generator.py` for AI integration, and `youtube_processor.py` for video content extraction. The system supports multiple quiz difficulty levels (Easy, Medium, Hard, Advanced) and integrates interactive elements for quiz presentation and result processing. Deployment is configured for Gunicorn with autoscale capabilities.

## External Dependencies
*   **AI Services**: Google Gemini API (gemini-2.0-flash model).
*   **YouTube Integration**: `youtube-transcript-api` for transcript extraction, custom logic for video ID extraction from various YouTube URL formats.
*   **Web Technologies**: Flask, SQLAlchemy, Bootstrap 5.3, Font Awesome, Google Fonts (Lato).
*   **Database**: SQLite (default), PostgreSQL (configurable).