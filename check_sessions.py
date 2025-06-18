#!/usr/bin/env python3
from app import app, db
from models import ContentSession, QuizSession, LearningSession

with app.app_context():
    print("=== CONTENT SESSIONS ===")
    content_sessions = ContentSession.query.order_by(ContentSession.created_at.desc()).all()
    for session in content_sessions:
        print(f"ID {session.id}: {session.youtube_url} - Learning: {session.learning_generated}")
    
    print("\n=== QUIZ SESSIONS ===")
    quiz_sessions = QuizSession.query.order_by(QuizSession.created_at.desc()).all()
    for session in quiz_sessions:
        print(f"ID {session.id}: {session.youtube_url} - Difficulty: {session.difficulty_level}")
    
    print("\n=== LEARNING SESSIONS ===")
    learning_sessions = LearningSession.query.order_by(LearningSession.created_at.desc()).all()
    for session in learning_sessions:
        print(f"ID {session.id}: {session.youtube_url}")