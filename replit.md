# YouTube Quiz Generator

## Overview

This Flask-based web application transforms YouTube videos into interactive learning quizzes using Google's Gemini AI. It extracts content from YouTube videos, processes it, and generates customizable quizzes at various difficulty levels to enhance the learning experience. The project aims to provide an engaging educational tool with broad market potential for self-learners and educators.

## User Preferences

Preferred communication style: Simple, everyday language.

## System Architecture

The application employs a traditional MVC architecture using Flask:

-   **Frontend**: HTML templates styled with Bootstrap and custom CSS, inspired by Khan Academy's design system, focusing on responsive and clean UI/UX.
-   **Backend**: Flask handles core application logic, leveraging SQLAlchemy ORM for database interactions.
-   **AI Integration**: Google Gemini 2.0 Flash model is central to quiz generation, supporting multiple difficulty levels (Easy, Medium, Hard, Advanced) by analyzing video content.
-   **Data Storage**: Utilizes SQLite for development, with configurable support for PostgreSQL via environment variables.
-   **Deployment**: Designed for cloud deployment using Gunicorn WSGI server with autoscale capabilities.
-   **Technical Implementations**:
    -   Application factory pattern for Flask app and SQLAlchemy initialization.
    -   Database schema defines `QuizSession` (video info, questions) and `QuizResult` (user answers, scores).
    -   Robust request handling and business logic implemented in routes.
    -   AI-powered quiz generation module integrates with Gemini API.
    -   YouTube processor module extracts video IDs and transcripts.
    -   Jinja2 templates with Bootstrap for responsive design, custom CSS for styling, and JavaScript for UI enhancements.
    -   Unified session management using `QuizSession` for both quiz and learning content, including caching mechanisms to prevent regeneration and ensure stability.
    -   Simplified routing, with `/quiz/` serving as the primary route for all content types through tabs.

## External Dependencies

-   **AI Services**: Google Gemini API (gemini-2.0-flash model) for quiz generation.
-   **YouTube Integration**: `youtube-transcript-api` for transcript extraction, with proxy support for production. Custom URL processing handles various YouTube URL formats.
-   **Web Framework**: Flask, including SQLAlchemy ORM.
-   **Database**: SQLite (default), PostgreSQL (configurable).
-   **Frontend Libraries**: Bootstrap 5.3, Font Awesome, Google Fonts (Lato).