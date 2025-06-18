from flask import render_template, request, redirect, url_for, flash, session, jsonify
from app import app, db
from models import ContentSession, QuizSession, QuizResult, LearningSession
from youtube_processor import YouTubeProcessor
from quiz_generator import QuizGenerator
from learning_generator import LearningGenerator
from markdown_processor import process_markdown_content
import logging
import threading
import time

@app.route('/')
def index():
    """Main page with YouTube URL input and options"""
    return render_template('index.html')

@app.route('/generate_quiz', methods=['POST'])
def generate_quiz():
    """Create session and redirect to loading screen"""
    try:
        youtube_url = request.form.get('youtube_url')
        difficulty_level = request.form.get('difficulty_level', 'medium')
        
        if not youtube_url:
            flash('Please provide a YouTube URL', 'error')
            return redirect(url_for('index'))
        
        # Always create new session - no caching
        processor = YouTubeProcessor()
        video_info = processor.get_video_info(youtube_url)
        
        if not video_info:
            flash('Invalid YouTube URL or video not accessible', 'error')
            return redirect(url_for('index'))
        
        # Create new content session
        content_session = ContentSession()
        content_session.youtube_url = youtube_url
        content_session.video_title = video_info.get('title', 'Unknown')
        content_session.processing_mode = 'enhanced_direct'
        content_session.difficulty_level = difficulty_level
        db.session.add(content_session)
        db.session.commit()
        
        # Store in Flask session (temporary tracking)
        session['current_session_id'] = content_session.id
        session['video_url'] = youtube_url
        session['video_title'] = content_session.video_title
        
        return redirect(url_for('loading'))
        
    except Exception as e:
        logging.error(f"Error generating content: {str(e)}")
        flash('An error occurred. Please try again.', 'error')
        return redirect(url_for('index'))

@app.route('/loading')
def loading():
    """Show loading screen and trigger background processing"""
    session_id = session.get('current_session_id')
    if not session_id:
        flash('Session expired. Please try again.', 'error')
        return redirect(url_for('index'))
    
    content_session = ContentSession.query.get_or_404(session_id)
    
    # Start background processing if not already done
    if not content_session.quiz_generated or not content_session.learning_generated:
        threading.Thread(target=process_content_background, args=(session_id,), daemon=True).start()
    
    return render_template('loading.html', session=content_session, content_type='both')

@app.route('/quiz')
def quiz():
    """Display quiz and learning content"""
    session_id = session.get('current_session_id')
    if not session_id:
        flash('Session expired. Please try again.', 'error')
        return redirect(url_for('index'))
    
    content_session = ContentSession.query.get_or_404(session_id)
    
    # Get current difficulty or default to medium
    current_difficulty = request.args.get('difficulty', content_session.difficulty_level or 'medium')
    
    # Generate quiz if not cached for this difficulty
    if not content_session.has_quiz_for_difficulty(current_difficulty):
        quiz_gen = QuizGenerator()
        questions = quiz_gen.generate_enhanced_direct(content_session.youtube_url, current_difficulty)
        
        if questions:
            content_session.set_questions(questions, current_difficulty)
            content_session.quiz_generated = True
            db.session.commit()
    
    # Get questions for current difficulty
    questions = content_session.get_questions(current_difficulty)
    
    # Extract video ID for embedding
    processor = YouTubeProcessor()
    video_id = processor._extract_video_id(content_session.youtube_url)
    
    return render_template('content_quiz.html', 
                         content_session=content_session,
                         questions=questions,
                         video_id=video_id)

@app.route('/learning')
def learning():
    """Display learning content"""
    session_id = session.get('current_session_id')
    if not session_id:
        flash('Session expired. Please try again.', 'error')
        return redirect(url_for('index'))
    
    content_session = ContentSession.query.get_or_404(session_id)
    
    # Always generate fresh learning content
    learning_gen = LearningGenerator()
    learning_data = learning_gen.generate_learning_content(content_session.youtube_url)
    
    if learning_data:
        content_session.set_learning_content(learning_data)
        content_session.learning_generated = True
        db.session.commit()
    
    # Get learning content
    learning_content = content_session.get_learning_content()
    
    # Process markdown content for proper rendering
    if learning_content and learning_content.get('raw_content'):
        processed_content = process_markdown_content(learning_content['raw_content'])
        learning_content['processed_content'] = processed_content
    
    # Check if this is an AJAX request
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        if learning_content and learning_content.get('raw_content'):
            processed_content = learning_content.get('processed_content', learning_content.get('raw_content', ''))
            return f'<div class="markdown-content">{processed_content}</div>'
        else:
            return '<div class="text-center text-muted py-4"><i class="fas fa-exclamation-triangle mb-2"></i><br>Learning content not available</div>'
    
    # Extract video ID for embedding
    processor = YouTubeProcessor()
    video_id = processor._extract_video_id(content_session.youtube_url)
    
    return render_template('content_learning_new.html',
                         content_session=content_session,
                         learning_content=learning_content,
                         video_id=video_id)

@app.route('/check-status')
def check_status():
    """Check if content generation is complete"""
    session_id = session.get('current_session_id')
    if not session_id:
        return jsonify({'complete': False, 'error': 'Session expired'})
    
    try:
        content_session = ContentSession.query.get(session_id)
        if content_session and content_session.quiz_generated and content_session.learning_generated:
            return jsonify({
                'complete': True,
                'redirect_url': url_for('quiz')
            })
        else:
            return jsonify({'complete': False})
    except Exception as e:
        logging.error(f"Error checking status: {str(e)}")
        return jsonify({'complete': False, 'error': True})

def process_content_background(session_id):
    """Background processing for content generation"""
    try:
        with app.app_context():
            content_session = ContentSession.query.get(session_id)
            if not content_session:
                return
            
            logging.info(f"Background processing started for session {session_id}")
            
            # Generate quiz if not already done
            if not content_session.quiz_generated:
                quiz_gen = QuizGenerator()
                questions = quiz_gen.generate_enhanced_direct(
                    content_session.youtube_url, 
                    content_session.difficulty_level
                )
                
                if questions:
                    content_session.set_questions(questions, content_session.difficulty_level)
                    content_session.quiz_generated = True
                    logging.info(f"Quiz generated for session {session_id}")
            
            # Generate learning content if not already done
            if not content_session.learning_generated:
                learning_gen = LearningGenerator()
                learning_data = learning_gen.generate_learning_content(content_session.youtube_url)
                
                if learning_data:
                    content_session.set_learning_content(learning_data)
                    content_session.learning_generated = True
                    logging.info(f"Learning content generated for session {session_id}")
            
            db.session.commit()
            logging.info(f"Background processing completed for session {session_id}")
            
    except Exception as e:
        logging.error(f"Background processing error for session {session_id}: {str(e)}")

# Error handlers
@app.errorhandler(404)
def not_found_error(error):
    return render_template('404.html'), 404

@app.errorhandler(500)
def internal_error(error):
    db.session.rollback()
    return render_template('500.html'), 500