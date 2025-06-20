from flask import render_template, request, redirect, url_for, flash, jsonify
from app import app, db
from models import ContentSession
from youtube_processor import YouTubeProcessor
from markdown_processor import process_markdown_content
import logging
import concurrent.futures

# Lazy imports to handle system library issues
_quiz_generator = None
_learning_generator = None

def get_quiz_generator():
    global _quiz_generator
    if _quiz_generator is None:
        try:
            from quiz_generator import QuizGenerator
            _quiz_generator = QuizGenerator()
        except ImportError as e:
            logging.error(f"Failed to import QuizGenerator: {e}")
            raise RuntimeError("Quiz generation service is currently unavailable. Please check system dependencies.")
    return _quiz_generator

def get_learning_generator():
    global _learning_generator
    if _learning_generator is None:
        try:
            from learning_generator import LearningGenerator
            _learning_generator = LearningGenerator()
        except ImportError as e:
            logging.error(f"Failed to import LearningGenerator: {e}")
            raise RuntimeError("Learning content generation service is currently unavailable. Please check system dependencies.")
    return _learning_generator


@app.route('/')
def index():
    """Main page with YouTube URL input and options"""
    return render_template('index.html')


@app.route('/quiz/', methods=['GET', 'POST'])
def quiz_route():
    """Handle quiz generation and display"""
    if request.method == 'POST':
        # Process form submission
        try:
            youtube_url = request.form.get('youtube_url')
            processing_mode = request.form.get('processing_mode')
            difficulty_level = request.form.get('difficulty_level')
            
            if not youtube_url or not processing_mode or not difficulty_level:
                flash('Please fill in all fields', 'error')
                return redirect(url_for('index'))
            
            # Process YouTube video
            processor = YouTubeProcessor()
            video_info = processor.get_video_info(youtube_url)
            
            if not video_info:
                flash('Invalid YouTube URL or video not accessible', 'error')
                return redirect(url_for('index'))
            
            # Always create a completely new session - no reuse or overlap
            content_session = ContentSession()
            content_session.youtube_url = youtube_url
            content_session.video_title = video_info.get('title', f'YouTube Video {processor._extract_video_id(youtube_url)}')
            content_session.processing_mode = processing_mode
            content_session.difficulty_level = difficulty_level
            
            db.session.add(content_session)
            db.session.commit()
            logging.info(f"Created fresh quiz session {content_session.id} for {youtube_url}")
            
            # Generate quiz questions immediately
            try:
                quiz_gen = get_quiz_generator()
                questions = quiz_gen.generate_enhanced_direct(youtube_url, difficulty_level)
                
                if questions:
                    content_session.set_questions(questions, difficulty_level)
                    content_session.quiz_generated = True
                    db.session.commit()
                    logging.info(f"Quiz generated for session {content_session.id}")
                else:
                    flash('Could not generate quiz questions', 'error')
                    return redirect(url_for('index'))
                    
            except Exception as e:
                logging.error(f"Error generating quiz: {str(e)}")
                flash('Error generating quiz. Please try again.', 'error')
                return redirect(url_for('index'))
            
            return redirect(url_for('quiz_route', session_id=content_session.id))
            
        except Exception as e:
            logging.error(f"Error in quiz route: {str(e)}")
            flash('An error occurred. Please try again.', 'error')
            return redirect(url_for('index'))
    
    # GET request - display quiz
    session_id = request.args.get('session_id')
    if not session_id:
        return redirect(url_for('index'))
    
    try:
        content_session = ContentSession.query.get_or_404(session_id)
        questions = content_session.get_questions(content_session.difficulty_level)
        
        if not questions:
            flash('Quiz not found', 'error')
            return redirect(url_for('index'))
        
        # Extract video ID for embedding
        processor = YouTubeProcessor()
        video_id = processor._extract_video_id(content_session.youtube_url)
        
        return render_template('quiz.html', 
                             quiz_session=content_session, 
                             questions=questions,
                             video_id=video_id,
                             learning_content=None)
        
    except Exception as e:
        logging.error(f"Error displaying quiz: {str(e)}")
        flash('Error loading quiz', 'error')
        return redirect(url_for('index'))


@app.route('/quiz/submit/<int:session_id>', methods=['POST'])
def submit_quiz(session_id):
    """Handle quiz submission and scoring"""
    try:
        content_session = ContentSession.query.get_or_404(session_id)
        questions = content_session.get_questions(content_session.difficulty_level)
        
        if not questions:
            flash('Quiz not found', 'error')
            return redirect(url_for('index'))
        
        # Calculate score
        user_answers = []
        correct_count = 0
        
        for i, question in enumerate(questions):
            user_answer = request.form.get(f'question_{i}')
            correct_answer = question.get('correct_answer')
            
            is_correct = user_answer == correct_answer
            if is_correct:
                correct_count += 1
                
            user_answers.append({
                'question_index': i,
                'user_answer': user_answer,
                'correct_answer': correct_answer,
                'is_correct': is_correct
            })
        
        score_percentage = int((correct_count / len(questions)) * 100)
        
        # Store result (optional - can be saved to database if needed)
        flash(f'Quiz completed! You scored {correct_count}/{len(questions)} ({score_percentage}%)', 'success')
        
        return redirect(url_for('quiz_route', session_id=session_id, completed=1))
        
    except Exception as e:
        logging.error(f"Error submitting quiz: {str(e)}")
        flash('Error submitting quiz', 'error')
        return redirect(url_for('index'))


@app.route('/learning/', methods=['GET', 'POST'])
def learning_route():
    """Handle learning content generation and display"""
    if request.method == 'POST':
        # Process form submission
        try:
            youtube_url = request.form.get('youtube_url')
            processing_mode = request.form.get('processing_mode', 'enhanced_direct')
            difficulty_level = request.form.get('difficulty_level', 'medium')
            
            if not youtube_url:
                flash('Please provide a YouTube URL', 'error')
                return redirect(url_for('index'))
            
            # Process YouTube video
            processor = YouTubeProcessor()
            video_info = processor.get_video_info(youtube_url)
            
            if not video_info:
                flash('Invalid YouTube URL or video not accessible', 'error')
                return redirect(url_for('index'))
            
            # Always create a completely new session - no reuse or overlap
            content_session = ContentSession()
            content_session.youtube_url = youtube_url
            content_session.video_title = video_info.get('title', f'YouTube Video {processor._extract_video_id(youtube_url)}')
            content_session.processing_mode = processing_mode
            content_session.difficulty_level = difficulty_level
            
            db.session.add(content_session)
            db.session.commit()
            logging.info(f"Created fresh learning session {content_session.id} for {youtube_url}")
            
            # Generate learning content immediately
            try:
                learning_gen = get_learning_generator()
                learning_data = learning_gen.generate_learning_content(youtube_url)
                
                if learning_data:
                    content_session.set_learning_content(learning_data)
                    content_session.learning_generated = True
                    db.session.commit()
                    logging.info(f"Learning content generated for session {content_session.id}")
                else:
                    flash('Could not generate learning content', 'error')
                    return redirect(url_for('index'))
                    
            except Exception as e:
                logging.error(f"Error generating learning content: {str(e)}")
                flash('Error generating learning content. Please try again.', 'error')
                return redirect(url_for('index'))
            
            return redirect(url_for('learning_route', session_id=content_session.id))
            
        except Exception as e:
            logging.error(f"Error in learning route: {str(e)}")
            flash('An error occurred. Please try again.', 'error')
            return redirect(url_for('index'))
    
    # GET request - display learning content
    session_id = request.args.get('session_id')
    if not session_id:
        return redirect(url_for('index'))
    
    try:
        content_session = ContentSession.query.get_or_404(session_id)
        learning_content = content_session.get_learning_content()
        
        if not learning_content:
            flash('Learning content not found', 'error')
            return redirect(url_for('index'))
        
        # Process learning content for proper markdown rendering
        if learning_content.get('content'):
            learning_content['content'] = process_markdown_content(learning_content['content'])
        
        # Extract video ID for embedding
        processor = YouTubeProcessor()
        video_id = processor._extract_video_id(content_session.youtube_url)
        
        return render_template('learning.html', 
                             session=content_session, 
                             learning_content=learning_content,
                             video_id=video_id)
        
    except Exception as e:
        logging.error(f"Error displaying learning content: {str(e)}")
        flash('Error loading learning content', 'error')
        return redirect(url_for('index'))


@app.errorhandler(404)
def not_found_error(error):
    """Handle 404 errors by redirecting to home page"""
    return redirect(url_for('index'))

@app.errorhandler(500)
def internal_error(error):
    """Handle 500 errors by redirecting to home page"""
    return redirect(url_for('index'))

@app.route('/<path:path>')
def catch_all(path):
    """Redirect any unmatched URL to home page"""
    return redirect(url_for('index'))