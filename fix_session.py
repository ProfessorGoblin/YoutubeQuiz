#!/usr/bin/env python3
"""
Quick fix to redirect user to correct Black Holes session and trigger content generation
"""
from app import app, db
from models import ContentSession
import threading
import time

def generate_content_for_session(session_id):
    """Background content generation"""
    with app.app_context():
        from quiz_generator import QuizGenerator
        from learning_generator import LearningGenerator
        
        session = ContentSession.query.get(session_id)
        if not session:
            return
            
        print(f"Background: Generating content for session {session_id}")
        
        # Generate quiz
        if not session.quiz_generated:
            quiz_gen = QuizGenerator()
            questions = quiz_gen.generate_enhanced_direct(session.youtube_url, 'medium')
            if questions:
                session.set_questions(questions, 'medium')
                session.quiz_generated = True
                print(f"Background: Generated {len(questions)} quiz questions")
        
        # Generate learning content
        if not session.learning_generated:
            learning_gen = LearningGenerator()
            learning_data = learning_gen.generate_learning_content(session.youtube_url)
            if learning_data:
                session.set_learning_content(learning_data)
                session.learning_generated = True
                print(f"Background: Generated learning content")
        
        db.session.commit()
        print(f"Background: Session {session_id} content generation complete")

if __name__ == "__main__":
    with app.app_context():
        # Find Black Holes session
        blackhole_session = ContentSession.query.filter(
            ContentSession.youtube_url.like('%e-P5IFTqB98%')
        ).order_by(ContentSession.created_at.desc()).first()
        
        if blackhole_session:
            print(f"Found Black Holes session: {blackhole_session.id}")
            print(f"URL: {blackhole_session.youtube_url}")
            print(f"Starting background content generation...")
            
            # Start background thread
            thread = threading.Thread(target=generate_content_for_session, args=(blackhole_session.id,))
            thread.daemon = True
            thread.start()
            
            print(f"Content generation started for session {blackhole_session.id}")
            print(f"Navigate to: http://localhost:5000/quiz/{blackhole_session.id}")
            
            # Wait a moment for generation to start
            time.sleep(2)
            
        else:
            print("No Black Holes session found")