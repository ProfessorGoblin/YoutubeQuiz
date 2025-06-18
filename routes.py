from flask import render_template, request, redirect, url_for, flash, session, jsonify
from app import app, db
from models import ContentSession, QuizSession, QuizResult, LearningSession
from youtube_processor import YouTubeProcessor
from quiz_generator import QuizGenerator
from learning_generator import LearningGenerator
from markdown_processor import process_markdown_content
import logging
import threading

@app.route('/')
def index():
    """Main page with YouTube URL input and options"""
    return render_template('index.html')

@app.route('/generate_quiz', methods=['POST'])
def generate_quiz():
    """Create session and redirect to loading screen"""
    try:
        youtube_url = request.form.get('youtube_url')
        processing_mode = request.form.get('processing_mode')
        difficulty_level = request.form.get('difficulty_level')
        
        if not youtube_url or not processing_mode or not difficulty_level:
            flash('Please fill in all fields', 'error')
            return redirect(url_for('index'))
        
        # Basic URL validation
        processor = YouTubeProcessor()
        if not processor.validate_youtube_url(youtube_url):
            flash('Invalid YouTube URL', 'error')
            return redirect(url_for('index'))
        
        # Create session immediately without processing
        quiz_session = QuizSession()
        quiz_session.youtube_url = youtube_url
        quiz_session.video_title = 'Processing...'
        quiz_session.processing_mode = processing_mode
        quiz_session.difficulty_level = difficulty_level
        # Don't set questions yet - will be done in background
        
        db.session.add(quiz_session)
        db.session.commit()
        
        # Store in Flask session and redirect to clean URL
        session['current_quiz_session'] = quiz_session.id
        return redirect(url_for('loading'))
        
    except Exception as e:
        logging.error(f"Error generating quiz: {str(e)}")
        flash('An error occurred while generating the quiz. Please try again.', 'error')
        return redirect(url_for('index'))

# Legacy route removed - now using clean URLs without session IDs
        
        # Handle difficulty change if specified in URL
        if url_difficulty and content_session and url_difficulty.lower() != content_session.difficulty_level.lower():
            content_session.difficulty_level = url_difficulty.lower()
            db.session.commit()
            
            # Generate quiz for new difficulty if not cached
            if not content_session.has_quiz_for_difficulty(url_difficulty.lower()):
                logging.info(f"Generating quiz for new difficulty: {url_difficulty}")
                quiz_gen = QuizGenerator()
                questions = quiz_gen.generate_enhanced_direct(content_session.youtube_url, url_difficulty.lower())
                
                if questions:
                    content_session.set_questions(questions, url_difficulty.lower())
                    db.session.commit()
                    logging.info(f"Generated {len(questions)} questions for {url_difficulty} difficulty")
            
            questions = content_session.get_questions(url_difficulty.lower())
            
        # Handle difficulty change for legacy QuizSession
        elif url_difficulty and not content_session:
            quiz_session = QuizSession.query.get_or_404(session_id)
            if url_difficulty.lower() != quiz_session.difficulty_level.lower():
                # For legacy sessions, create new quiz with different difficulty
                quiz_gen = QuizGenerator()
                questions = quiz_gen.generate_enhanced_direct(quiz_session.youtube_url, url_difficulty.lower())
                
                if questions:
                    # Update the session difficulty and questions
                    quiz_session.difficulty_level = url_difficulty.lower()
                    quiz_session.set_questions(questions)
                    db.session.commit()
                    logging.info(f"Updated legacy session {session_id} to {url_difficulty} with {len(questions)} questions")
        
        return render_template('quiz.html', 
                             quiz_session=quiz_session, 
                             questions=questions,
                             video_id=video_id,
                             learning_content=learning_content,
                             initial_mode=initial_mode)
                             
    except Exception as e:
        logging.error(f"Error in quiz route: {str(e)}")
        flash('Quiz session not found', 'error')
        return redirect(url_for('index'))

@app.route('/submit_quiz/<int:session_id>', methods=['POST'])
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
        
        # Save results
        result = QuizResult()
        result.session_id = session_id
        result.score = score
        result.total_questions = len(questions)
        result.set_user_answers(user_answers)
        
        db.session.add(result)
        db.session.commit()
        
        return redirect(url_for('results', result_id=result.id))
        
    except Exception as e:
        logging.error(f"Error submitting quiz: {str(e)}")
        flash('An error occurred while submitting the quiz. Please try again.', 'error')
        return redirect(url_for('quiz', session_id=session_id))

@app.route('/results/<int:result_id>')
def results(result_id):
    """Display quiz results with explanations"""
    result = QuizResult.query.get_or_404(result_id)
    quiz_session = result.session
    questions = quiz_session.get_questions()
    user_answers = result.get_user_answers()
    
    # Calculate percentage
    percentage = round((result.score / result.total_questions) * 100, 1)
    
    return render_template('results.html',
                         result=result,
                         quiz_session=quiz_session,
                         questions=questions,
                         user_answers=user_answers,
                         percentage=percentage)

@app.errorhandler(404)
def not_found_error(error):
    return render_template('404.html'), 404

@app.errorhandler(500)
def internal_error(error):
    db.session.rollback()
    return render_template('500.html'), 500


@app.route('/loading')
def loading():
    """Show loading screen and trigger background processing"""
    # Check for either quiz or content session
    quiz_session_id = session.get('current_quiz_session')
    content_session_id = session.get('current_content_session')
    
    if content_session_id:
        content_session = ContentSession.query.get_or_404(content_session_id)
        
        # Start background processing if not already done
        if not content_session.quiz_generated or not content_session.learning_generated:
            threading.Thread(target=process_content_background, args=(content_session_id,), daemon=True).start()
        
        return render_template('loading.html', session=content_session, content_type='both')
    
    elif quiz_session_id:
        quiz_session = QuizSession.query.get_or_404(quiz_session_id)
        
        # Start background processing if not already done
        if not quiz_session.questions_json:
            threading.Thread(target=process_quiz_background, args=(quiz_session_id,), daemon=True).start()
        
        return render_template('loading.html', session=quiz_session, content_type='quiz')
    
    else:
        flash('Session expired. Please try again.', 'error')
        return redirect(url_for('index'))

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

@app.route('/quiz')
def quiz():
    """Display quiz and learning content without session ID in URL"""
    session_id = session.get('current_content_session') or session.get('current_quiz_session')
    if not session_id:
        flash('Session expired. Please try again.', 'error')
        return redirect(url_for('index'))
    
    # Try content session first, then quiz session
    content_session = ContentSession.query.get(session_id)
    if content_session:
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
    
    # Fallback to legacy quiz session
    quiz_session = QuizSession.query.get(session_id)
    if quiz_session:
        questions = quiz_session.get_questions()
        processor = YouTubeProcessor()
        video_id = processor._extract_video_id(quiz_session.youtube_url)
        
        return render_template('quiz.html', 
                             quiz_session=quiz_session,
                             questions=questions,
                             video_id=video_id)
    
    flash('Session not found. Please try again.', 'error')
    return redirect(url_for('index'))

@app.route('/learning')
def learning():
    """Display learning content without session ID in URL"""
    session_id = session.get('current_content_session')
    if not session_id:
        flash('Session expired. Please try again.', 'error')
        return redirect(url_for('index'))
    
    content_session = ContentSession.query.get_or_404(session_id)
    
    # Always generate fresh learning content (no caching per user request)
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
    """Check if content generation is complete without session ID in URL"""
    session_id = session.get('current_content_session') or session.get('current_quiz_session')
    if not session_id:
        return jsonify({'complete': False, 'error': 'Session expired'})
    
    try:
        content_session = ContentSession.query.get(session_id)
        if content_session and content_session.quiz_generated and content_session.learning_generated:
            return jsonify({
                'complete': True,
                'redirect_url': url_for('quiz')
            })
        
        # Check quiz session as fallback
        quiz_session = QuizSession.query.get(session_id)
        if quiz_session and quiz_session.questions_json:
            return jsonify({
                'complete': True,
                'redirect_url': url_for('quiz')
            })
        
        return jsonify({'complete': False})
    except Exception as e:
        logging.error(f"Error checking status: {str(e)}")
        return jsonify({'complete': False, 'error': True})

def process_quiz_background(session_id):
    """Background processing for quiz generation"""
    try:
        with app.app_context():
            quiz_session = QuizSession.query.get(session_id)
            if not quiz_session or quiz_session.questions_json:
                return
            
            # Process YouTube video
            processor = YouTubeProcessor()
            video_info = processor.get_video_info(quiz_session.youtube_url)
            
            if video_info:
                quiz_session.video_title = video_info.get('title', 'Unknown')
            
            # Generate quiz based on processing mode
            quiz_gen = QuizGenerator()
            questions = None
            
            if quiz_session.processing_mode == 'direct_video':
                questions = quiz_gen.generate_from_video_direct(quiz_session.youtube_url, quiz_session.difficulty_level)
            elif quiz_session.processing_mode == 'transcript':
                transcript = processor.get_transcript(quiz_session.youtube_url)
                if transcript:
                    questions = quiz_gen.generate_from_transcript(transcript, quiz_session.difficulty_level)
            elif quiz_session.processing_mode == 'enhanced_direct':
                questions = quiz_gen.generate_enhanced_direct(quiz_session.youtube_url, quiz_session.difficulty_level)
            
            if questions:
                quiz_session.set_questions(questions)
                db.session.commit()
                
    except Exception as e:
        logging.error(f"Error in background quiz processing: {str(e)}")

@app.route('/loading/learning/<int:session_id>')
def loading_learning(session_id):
    """Show loading screen and trigger background processing"""
    session = ContentSession.query.get_or_404(session_id)
    
    # Start background processing if not already done
    if not session.learning_generated:
        logging.info(f"Starting background thread for learning generation, session {session_id}")
        import threading
        thread = threading.Thread(target=process_learning_background, args=(session_id,))
        thread.daemon = True
        thread.start()
        logging.info(f"Background thread started for session {session_id}")
    else:
        logging.info(f"Learning content already generated for session {session_id}")
    
    return render_template('loading.html', session=session, content_type='learning')

def process_learning_background(session_id):
    """Background processing for learning content generation"""
    try:
        with app.app_context():
            logging.info(f"Starting background learning processing for session {session_id}")
            content_session = ContentSession.query.get(session_id)
            if not content_session:
                logging.error(f"ContentSession {session_id} not found")
                return
            
            if content_session.learning_generated:
                logging.info(f"Learning content already generated for session {session_id}")
                return
            
            logging.info(f"Generating learning content for URL: {content_session.youtube_url}")
            
            # Generate learning content using Gemini
            learning_gen = LearningGenerator()
            learning_data = learning_gen.generate_learning_content(content_session.youtube_url)
            
            if learning_data:
                logging.info(f"Successfully generated learning content for session {session_id}")
                content_session.set_learning_content(learning_data)
                content_session.learning_generated = True
                
                # Store coverage information if available
                processor = YouTubeProcessor()
                transcript = processor.get_transcript(content_session.youtube_url)
                if transcript and hasattr(processor, 'last_transcript_chars'):
                    content_session.transcript_chars = processor.last_transcript_chars
                    content_session.transcript_duration = getattr(processor, 'last_transcript_duration', None)
                    content_session.video_duration = getattr(processor, 'last_video_duration', None)
                    content_session.learning_chars_used = min(100000, len(transcript))
                    content_session.quiz_chars_used = min(100000, len(transcript))
                
                db.session.commit()
                logging.info(f"Learning content saved to database for session {session_id}")
            else:
                logging.error(f"Failed to generate learning content for session {session_id}")
                
    except Exception as e:
        logging.error(f"Error in background learning processing for session {session_id}: {str(e)}", exc_info=True)

@app.route('/check-status/quiz/<int:session_id>')
def check_quiz_status(session_id):
    """Check if quiz generation is complete"""
    try:
        quiz_session = QuizSession.query.get_or_404(session_id)
        
        if quiz_session.questions_json:
            return jsonify({
                'complete': True,
                'redirect_url': url_for('quiz', session_id=session_id) + '?mode=quiz'
            })
        else:
            return jsonify({'complete': False})
            
    except Exception as e:
        logging.error(f"Error checking quiz status: {str(e)}")
        return jsonify({'complete': False, 'error': True})

@app.route('/check-status/learning/<int:session_id>')
def check_learning_status(session_id):
    """Check if learning generation is complete"""
    try:
        content_session = ContentSession.query.get_or_404(session_id)
        
        if content_session.learning_generated:
            return jsonify({
                'complete': True,
                'redirect_url': url_for('quiz', session_id=session_id) + '?mode=learn'
            })
        else:
            return jsonify({'complete': False})
            
    except Exception as e:
        logging.error(f"Error checking learning status: {str(e)}")
        return jsonify({'complete': False, 'error': True})

@app.route('/generate_learning', methods=['POST'])
def generate_learning():
    """Process YouTube URL and generate learning content"""
    try:
        youtube_url = request.form.get('youtube_url')
        difficulty_level = request.form.get('difficulty_level', 'medium')
        
        if not youtube_url:
            flash('Please provide a YouTube URL', 'error')
            return redirect(url_for('index'))
        
        # Always create a new session - no caching or reuse
        processor = YouTubeProcessor()
        video_info = processor.get_video_info(youtube_url)
        
        if not video_info:
            flash('Invalid YouTube URL or video not accessible', 'error')
            return redirect(url_for('index'))
        
        # Create new unified content session
        content_session = ContentSession()
        content_session.youtube_url = youtube_url
        content_session.video_title = video_info.get('title', 'Unknown')
        content_session.processing_mode = 'enhanced_direct'
        content_session.difficulty_level = difficulty_level
        db.session.add(content_session)
        db.session.commit()
        
        # Store session ID in user's session for temporary tracking
        session['current_content_session'] = content_session.id
        
        # Always redirect to loading screen for immediate feedback
        return redirect(url_for('loading'))
        
    except Exception as e:
        logging.error(f"Error in generate_learning: {str(e)}")
        flash('An error occurred while generating learning content', 'error')
        return redirect(url_for('index'))


@app.route('/learn/<int:session_id>')
def learn(session_id):
    """Display learning content"""
    try:
        learning_session = LearningSession.query.get_or_404(session_id)
        learning_content = learning_session.get_content()
        
        # Extract video ID for embedding
        processor = YouTubeProcessor()
        video_id = processor._extract_video_id(learning_session.youtube_url)
        
        return render_template('learn.html', 
                             learning_session=learning_session,
                             learning_content=learning_content,
                             video_id=video_id)
        
    except Exception as e:
        logging.error(f"Error displaying learning content: {str(e)}")
        flash('Learning session not found', 'error')
        return redirect(url_for('index'))

@app.route('/content/quiz/<int:session_id>')
@app.route('/content/quiz/<int:session_id>/<difficulty>')
def content_quiz(session_id, difficulty=None):
    """Display quiz using unified content session with optional difficulty switching"""
    try:
        content_session = ContentSession.query.get_or_404(session_id)
        
        # If difficulty is specified and different from current, update the session
        if difficulty and difficulty.lower() != content_session.difficulty_level.lower():
            content_session.difficulty_level = difficulty.lower()
            db.session.commit()
        
        current_difficulty = content_session.difficulty_level
        
        # Check if quiz exists for current difficulty level
        logging.info(f"Checking cache for session {session_id}, difficulty: {current_difficulty}")
        
        # Force refresh session from database to get latest cache data
        db.session.refresh(content_session)
        
        if not content_session.has_quiz_for_difficulty(current_difficulty):
            logging.info(f"Cache miss - generating new quiz for difficulty: {current_difficulty}")
            processor = YouTubeProcessor()
            quiz_gen = QuizGenerator()
            
            if content_session.processing_mode == 'enhanced_direct':
                questions = quiz_gen.generate_enhanced_direct(content_session.youtube_url, current_difficulty)
            elif content_session.processing_mode == 'transcript':
                transcript = processor.get_transcript(content_session.youtube_url)
                if not transcript:
                    flash('Could not extract transcript from video', 'error')
                    return redirect(url_for('index'))
                questions = quiz_gen.generate_from_transcript(transcript, current_difficulty)
            else:  # direct_video
                questions = quiz_gen.generate_from_video_direct(content_session.youtube_url, current_difficulty)
            
            if not questions:
                flash('Could not generate quiz questions', 'error')
                return redirect(url_for('index'))
            
            content_session.set_questions(questions, current_difficulty)
            db.session.commit()
        else:
            logging.info(f"Cache hit - using cached quiz for difficulty: {current_difficulty}")
        
        # Get quiz questions for current difficulty
        questions = content_session.get_questions(current_difficulty)
        
        # Extract video ID for embedding
        processor = YouTubeProcessor()
        video_id = processor._extract_video_id(content_session.youtube_url)
        
        return render_template('content_quiz.html', 
                             content_session=content_session,
                             questions=questions,
                             video_id=video_id)
        
    except Exception as e:
        logging.error(f"Error in content_quiz: {str(e)}")
        flash('An error occurred while loading the quiz', 'error')
        return redirect(url_for('index'))

@app.route('/content/learning/<int:session_id>')
def content_learning(session_id):
    """Display learning content using unified content session"""
    try:
        content_session = ContentSession.query.get_or_404(session_id)
        
        # Always generate learning content fresh for now (treating each session as new)
        if True:  # Force fresh generation for all sessions
            learning_gen = LearningGenerator()
            learning_data = learning_gen.generate_learning_content(content_session.youtube_url)
            
            if learning_data:
                content_session.set_learning_content(learning_data)
                content_session.learning_generated = True
                db.session.commit()
            else:
                # Mark as failed but don't redirect - show error state with retry option
                content_session.learning_generated = False
                db.session.commit()
        
        # Get learning content
        learning_content = content_session.get_learning_content()
        
        # Process markdown content for proper rendering
        if learning_content and learning_content.get('raw_content'):
            processed_content = process_markdown_content(learning_content['raw_content'])
            learning_content['processed_content'] = processed_content
        
        # Extract video ID for embedding
        processor = YouTubeProcessor()
        video_id = processor._extract_video_id(content_session.youtube_url)
        
        # Check if this is an AJAX request (for loading content in unified page)
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest' or 'application/json' in request.headers.get('Accept', ''):
            # Return just the learning content as HTML fragment
            if learning_content and learning_content.get('raw_content'):
                processed_content = learning_content.get('processed_content', learning_content.get('raw_content', ''))
                return f'<div class="markdown-content">{processed_content}</div>'
            else:
                return '<div class="text-center text-muted py-4"><i class="fas fa-exclamation-triangle mb-2"></i><br>Learning content not available<br><small>Unable to generate learning content for this video.</small></div>'
        
        # Calculate transcript token count for display
        transcript_token_count = None
        transcript = processor.get_transcript(content_session.youtube_url)
        if transcript:
            transcript_token_count = len(transcript.split())
        
        return render_template('content_learning_new.html',
                             content_session=content_session,
                             learning_content=learning_content,
                             video_id=video_id,
                             transcript_token_count=transcript_token_count)
        
    except Exception as e:
        logging.error(f"Error in content_learning: {str(e)}")
        flash('An error occurred while loading learning content', 'error')
        return redirect(url_for('index'))

@app.route('/api/quiz-cache-status/<int:session_id>/<difficulty>')
def quiz_cache_status(session_id, difficulty):
    """Check if quiz exists for specific difficulty level"""
    try:
        # Check both ContentSession and QuizSession for compatibility
        content_session = ContentSession.query.get(session_id)
        
        if content_session:
            has_cache = content_session.has_quiz_for_difficulty(difficulty)
        else:
            # For legacy quiz sessions, check if current difficulty matches
            quiz_session = QuizSession.query.get(session_id)
            if quiz_session and quiz_session.difficulty_level.lower() == difficulty.lower():
                has_cache = True
            else:
                has_cache = False
        
        return jsonify({
            'has_cache': has_cache,
            'difficulty': difficulty,
            'session_id': session_id
        })
    except Exception as e:
        logging.error(f"Error checking quiz cache status: {str(e)}")
        return jsonify({'error': 'Failed to check cache status', 'has_cache': False}), 500

@app.route('/api/generate-quiz/<int:session_id>/<difficulty>', methods=['POST'])
def api_generate_quiz(session_id, difficulty):
    """Generate quiz questions for specified difficulty via AJAX"""
    try:
        # Check both ContentSession and QuizSession for compatibility
        content_session = ContentSession.query.get(session_id)
        
        if content_session:
            # Generate quiz for new difficulty if not cached
            if not content_session.has_quiz_for_difficulty(difficulty.lower()):
                logging.info(f"Generating quiz for session {session_id}, difficulty: {difficulty}")
                quiz_gen = QuizGenerator()
                questions = quiz_gen.generate_enhanced_direct(content_session.youtube_url, difficulty.lower())
                
                if questions:
                    content_session.set_questions(questions, difficulty.lower())
                    content_session.difficulty_level = difficulty.lower()
                    db.session.commit()
                    return jsonify({'success': True, 'message': 'Quiz generated successfully'})
                else:
                    return jsonify({'error': 'Failed to generate quiz questions'}), 500
            else:
                # Update difficulty level
                content_session.difficulty_level = difficulty.lower()
                db.session.commit()
                return jsonify({'success': True, 'message': 'Quiz already cached'})
        else:
            # Handle legacy QuizSession
            quiz_session = QuizSession.query.get(session_id)
            if not quiz_session:
                return jsonify({'error': 'Session not found'}), 404
            
            # For legacy sessions, generate new quiz with different difficulty
            logging.info(f"Generating quiz for legacy session {session_id}, difficulty: {difficulty}")
            quiz_gen = QuizGenerator()
            questions = quiz_gen.generate_enhanced_direct(quiz_session.youtube_url, difficulty.lower())
            
            if questions:
                quiz_session.set_questions(questions)
                quiz_session.difficulty_level = difficulty.lower()
                db.session.commit()
                return jsonify({'success': True, 'message': 'Quiz generated successfully'})
            else:
                return jsonify({'error': 'Failed to generate quiz questions'}), 500
            
    except Exception as e:
        logging.error(f"Error generating quiz: {str(e)}")
        return jsonify({'error': 'Failed to generate quiz'}), 500

@app.route('/api/quiz-content/<int:session_id>/<difficulty>')
def api_quiz_content(session_id, difficulty):
    """Get quiz questions for specified difficulty via AJAX"""
    try:
        # Check both ContentSession and QuizSession for compatibility
        content_session = ContentSession.query.get(session_id)
        
        if content_session:
            questions = content_session.get_questions(difficulty.lower())
            if questions:
                return jsonify({
                    'questions': questions,
                    'difficulty': difficulty.lower(),
                    'session_id': session_id
                })
            else:
                return jsonify({'error': 'No questions found for this difficulty'}), 404
        else:
            # Try legacy QuizSession
            quiz_session = QuizSession.query.get(session_id)
            if quiz_session:
                # For legacy sessions, return questions if difficulty matches current
                if quiz_session.difficulty_level.lower() == difficulty.lower():
                    questions = quiz_session.get_questions()
                    return jsonify({
                        'questions': questions,
                        'difficulty': difficulty.lower(),
                        'session_id': session_id
                    })
                else:
                    # Generate new questions for different difficulty
                    return jsonify({'error': 'Questions not available for this difficulty. Please generate first.'}), 404
            else:
                return jsonify({'error': 'Session not found'}), 404
            
    except Exception as e:
        logging.error(f"Error fetching quiz content: {str(e)}")
        return jsonify({'error': 'Failed to fetch quiz content'}), 500
