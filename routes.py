from flask import render_template, request, redirect, url_for, flash, session, jsonify
from app import app, db
from models import ContentSession, QuizSession, QuizResult, LearningSession
from youtube_processor import YouTubeProcessor
from quiz_generator import QuizGenerator
from learning_generator import LearningGenerator
from markdown_processor import process_markdown_content
import logging

@app.route('/')
def index():
    """Main page with YouTube URL input and options"""
    return render_template('index.html')

@app.route('/generate_quiz', methods=['POST'])
def generate_quiz():
    """Process YouTube URL and generate quiz"""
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
        
        # Generate quiz based on processing mode
        quiz_gen = QuizGenerator()
        
        if processing_mode == 'direct_video':
            questions = quiz_gen.generate_from_video_direct(youtube_url, difficulty_level)
        elif processing_mode == 'transcript':
            transcript = processor.get_transcript(youtube_url)
            if not transcript:
                flash('Could not extract transcript from video', 'error')
                return redirect(url_for('index'))
            questions = quiz_gen.generate_from_transcript(transcript, difficulty_level)
        elif processing_mode == 'enhanced_direct':
            questions = quiz_gen.generate_enhanced_direct(youtube_url, difficulty_level)
        else:
            flash('Invalid processing mode', 'error')
            return redirect(url_for('index'))
        
        if not questions:
            flash('Could not generate quiz questions', 'error')
            return redirect(url_for('index'))
        
        # Generate hash-based session ID and save quiz session
        session_id = QuizSession.generate_hash_id(youtube_url)
        quiz_session = QuizSession()
        quiz_session.id = session_id
        quiz_session.youtube_url = youtube_url
        quiz_session.video_title = video_info.get('title', 'Unknown')
        quiz_session.processing_mode = processing_mode
        quiz_session.difficulty_level = difficulty_level
        quiz_session.set_questions(questions)
        
        db.session.add(quiz_session)
        db.session.commit()
        
        # Redirect to loading screen first, then process in background
        return redirect(url_for('loading_quiz', session_id=session_id))
        
    except Exception as e:
        logging.error(f"Error generating quiz: {str(e)}")
        flash('An error occurred while generating the quiz. Please try again.', 'error')
        return redirect(url_for('index'))

@app.route('/quiz/<session_id>')
def quiz(session_id):
    """Display quiz questions with embedded video and learning content"""
    try:
        # Get QuizSession using hash-based ID
        quiz_session = QuizSession.query.get(session_id)
        
        if not quiz_session:
            flash('Quiz session not found. Please generate a new quiz.', 'error')
            return redirect(url_for('index'))
        
        # Get quiz questions
        questions = quiz_session.get_questions()
        
        if not questions:
            flash('No questions found for this quiz session', 'error')
            return redirect(url_for('index'))
        
        # Generate fresh learning content for each video
        learning_content = None
        try:
            learning_gen = LearningGenerator()
            learning_data = learning_gen.generate_learning_content(quiz_session.youtube_url)
            
            if learning_data:
                learning_content = learning_data
                
                # Process learning content for proper markdown rendering
                if learning_content and learning_content.get('content'):
                    learning_content['content'] = process_markdown_content(learning_content['content'])
        except Exception as e:
            logging.error(f"Error generating learning content: {str(e)}")
            learning_content = None
        
        # Render the quiz page with both quiz and learning content
        return render_template('quiz.html', 
                             quiz_session=quiz_session,
                             questions=questions,
                             learning_content=learning_content,
                             session_id=session_id)
        
    except Exception as e:
        logging.error(f"Error in quiz route: {str(e)}")
        flash('Quiz session not found', 'error')
        return redirect(url_for('index'))

@app.route('/submit_quiz/<session_id>', methods=['POST'])
def submit_quiz(session_id):
    """Process quiz submission and calculate score"""
    try:
        quiz_session = QuizSession.query.get_or_404(session_id)
        questions = quiz_session.get_questions()
        
        user_answers = []
        score = 0
        
        for i, question in enumerate(questions):
            user_answer = request.form.get(f'question_{i}')
            correct_answer = question.get('correct_answer')
            
            is_correct = user_answer == correct_answer
            if is_correct:
                score += 1
                
            user_answers.append({
                'question_index': i,
                'user_answer': user_answer,
                'correct_answer': correct_answer,
                'is_correct': is_correct
            })
        
        # Save quiz result
        result = QuizResult()
        result.session_id = session_id
        result.set_user_answers(user_answers)
        result.score = score
        result.total_questions = len(questions)
        
        db.session.add(result)
        db.session.commit()
        
        return redirect(url_for('results', result_id=result.id))
        
    except Exception as e:
        logging.error(f"Error submitting quiz: {str(e)}")
        flash('Error submitting quiz', 'error')
        return redirect(url_for('index'))

@app.route('/results/<int:result_id>')
def results(result_id):
    """Display quiz results with explanations"""
    try:
        result = QuizResult.query.get_or_404(result_id)
        quiz_session = result.session
        questions = quiz_session.get_questions()
        user_answers = result.get_user_answers()
        
        return render_template('results.html',
                             result=result,
                             quiz_session=quiz_session,
                             questions=questions,
                             user_answers=user_answers)
    except Exception as e:
        logging.error(f"Error displaying results: {str(e)}")
        flash('Results not found', 'error')
        return redirect(url_for('index'))

@app.route('/generate_learning', methods=['POST'])
def generate_learning():
    """Process YouTube URL and generate learning content"""
    try:
        youtube_url = request.form.get('youtube_url')
        
        if not youtube_url:
            flash('Please provide a YouTube URL', 'error')
            return redirect(url_for('index'))
        
        # Process YouTube video
        processor = YouTubeProcessor()
        video_info = processor.get_video_info(youtube_url)
        
        if not video_info:
            flash('Invalid YouTube URL or video not accessible', 'error')
            return redirect(url_for('index'))
        
        # Generate hash-based session ID for learning content
        session_id = QuizSession.generate_hash_id(youtube_url)
        
        # Create learning session
        learning_session = LearningSession()
        learning_session.id = session_id
        learning_session.youtube_url = youtube_url
        learning_session.video_title = video_info.get('title', 'Unknown')
        
        # Generate learning content
        learning_gen = LearningGenerator()
        learning_data = learning_gen.generate_learning_content(youtube_url)
        
        if not learning_data:
            flash('Could not generate learning content', 'error')
            return redirect(url_for('index'))
        
        learning_session.set_content(learning_data)
        db.session.add(learning_session)
        db.session.commit()
        
        return redirect(url_for('content_learning', session_id=session_id))
        
    except Exception as e:
        logging.error(f"Error generating learning content: {str(e)}")
        flash('An error occurred while generating learning content. Please try again.', 'error')
        return redirect(url_for('index'))

@app.route('/content/learning/<session_id>')
def content_learning(session_id):
    """Display learning content using unified content session"""
    try:
        learning_session = LearningSession.query.get(session_id)
        
        if not learning_session:
            flash('Learning session not found. Please generate new content.', 'error')
            return redirect(url_for('index'))
        
        learning_content = learning_session.get_content()
        
        if not learning_content:
            flash('No learning content found', 'error')
            return redirect(url_for('index'))
        
        # Process learning content for proper markdown rendering
        if learning_content and learning_content.get('content'):
            learning_content['content'] = process_markdown_content(learning_content['content'])
        
        # Extract video ID for embedding
        video_id = None
        if learning_session.youtube_url:
            import re
            match = re.search(r'(?:v=|\/)([0-9A-Za-z_-]{11}).*', learning_session.youtube_url)
            if match:
                video_id = match.group(1)
        
        return render_template('content_learning.html',
                             content_session=learning_session,
                             learning_content=learning_content,
                             video_id=video_id,
                             session_id=session_id)
        
    except Exception as e:
        logging.error(f"Error displaying learning content: {str(e)}")
        flash('Learning content not found', 'error')
        return redirect(url_for('index'))

@app.route('/content/quiz/<session_id>')
def content_quiz(session_id):
    """Display quiz using unified content session with optional difficulty switching"""
    try:
        # Try to find existing quiz session first
        quiz_session = QuizSession.query.get(session_id)
        
        if not quiz_session:
            # If no quiz session exists, redirect to generate one
            flash('Quiz session not found. Please generate a new quiz.', 'error')
            return redirect(url_for('index'))
        
        # Get quiz questions
        questions = quiz_session.get_questions()
        
        if not questions:
            flash('No questions found for this quiz session', 'error')
            return redirect(url_for('index'))
        
        # Generate fresh learning content for each video
        learning_content = None
        try:
            learning_gen = LearningGenerator()
            learning_data = learning_gen.generate_learning_content(quiz_session.youtube_url)
            
            if learning_data:
                learning_content = learning_data
                
                # Process learning content for proper markdown rendering
                if learning_content and learning_content.get('content'):
                    learning_content['content'] = process_markdown_content(learning_content['content'])
        except Exception as e:
            logging.error(f"Error generating learning content: {str(e)}")
            learning_content = None
        
        # Extract video ID for embedding
        video_id = None
        if quiz_session.youtube_url:
            import re
            match = re.search(r'(?:v=|\/)([0-9A-Za-z_-]{11}).*', quiz_session.youtube_url)
            if match:
                video_id = match.group(1)
        
        # Render the unified quiz page with both quiz and learning content
        return render_template('content_quiz.html', 
                             content_session=quiz_session,
                             questions=questions,
                             learning_content=learning_content,
                             video_id=video_id,
                             session_id=session_id)
        
    except Exception as e:
        logging.error(f"Error in content_quiz route: {str(e)}")
        flash('Quiz session not found', 'error')
        return redirect(url_for('index'))

@app.route('/loading/quiz/<session_id>')
def loading_quiz(session_id):
    """Show loading screen while generating quiz content"""
    session = QuizSession.query.get_or_404(session_id)
    return render_template('loading_simple.html', session=session, content_type='quiz')

@app.errorhandler(404)
def not_found_error(error):
    return render_template('404.html'), 404

@app.errorhandler(500)
def internal_error(error):
    db.session.rollback()
    return render_template('500.html'), 500

@app.route('/<path:path>')
def catch_all(path):
    """Redirect any unmatched URL to home page"""
    return redirect(url_for('index'))