from flask import render_template, request, redirect, url_for, flash, session, jsonify
from app import app, db
from models import ContentSession, QuizSession, QuizResult, LearningSession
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

def resolve_session_identifier(identifier):
    """Resolve hash or integer ID to ContentSession object"""
    # Try to parse as integer first (for internal use)
    try:
        session_id = int(identifier)
        return ContentSession.query.get(session_id)
    except (ValueError, TypeError):
        # If not integer, treat as hash
        return ContentSession.get_by_hash(identifier)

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
        try:
            quiz_gen = get_quiz_generator()
        except RuntimeError as e:
            flash(str(e), 'error')
            return redirect(url_for('index'))
        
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
        
        # Save quiz session using original working model
        quiz_session = QuizSession()
        quiz_session.youtube_url = youtube_url
        quiz_session.video_title = video_info.get('title', 'Unknown')
        quiz_session.processing_mode = processing_mode
        quiz_session.difficulty_level = difficulty_level
        quiz_session.set_questions(questions)
        
        db.session.add(quiz_session)
        db.session.commit()
        
        # Redirect to loading screen first, then process in background
        return redirect(url_for('loading_quiz', session_id=quiz_session.id))
        
    except Exception as e:
        logging.error(f"Error generating quiz: {str(e)}")
        flash('An error occurred while generating the quiz. Please try again.', 'error')
        return redirect(url_for('index'))

@app.route('/quiz/<int:session_id>')
def quiz(session_id):
    """Display quiz questions with embedded video and learning content"""
    try:
        # Data integrity fix: Check QuizSession first to prevent cross-contamination
        quiz_session = QuizSession.query.get(session_id)
        content_session = ContentSession.query.get(session_id)
        
        # Log both sessions for debugging
        if quiz_session:
            logging.info(f"QuizSession {session_id} found - URL: {quiz_session.youtube_url}, Title: {quiz_session.video_title}")
        if content_session:
            logging.info(f"ContentSession {session_id} found - URL: {content_session.youtube_url}, Title: {content_session.video_title}")
        
        # Simple conflict resolution: Always prefer QuizSession for /quiz/ routes
        if quiz_session and content_session:
            if quiz_session.youtube_url != content_session.youtube_url:
                logging.warning(f"ID conflict: Using QuizSession data for /quiz/{session_id}")
                content_session = None
        
        # Prioritize QuizSession for data integrity when both exist
        if quiz_session and content_session:
            # Use QuizSession data as the source of truth
            logging.info(f"Using QuizSession {session_id} as primary source for URL: {quiz_session.youtube_url}")
            selected_session = quiz_session
        elif content_session:
            # Use ContentSession if only it exists
            logging.info(f"Using ContentSession {session_id} for URL: {content_session.youtube_url}")
            selected_session = content_session
        elif quiz_session:
            # Use QuizSession if only it exists
            logging.info(f"Using QuizSession {session_id} for URL: {quiz_session.youtube_url}")
            selected_session = quiz_session
        else:
            # Create session on-demand if none exist
            latest_working = ContentSession.query.filter_by(learning_generated=True).order_by(ContentSession.created_at.desc()).first()
            if latest_working:
                content_session = ContentSession()
                content_session.youtube_url = latest_working.youtube_url
                content_session.video_title = latest_working.video_title
                content_session.processing_mode = 'enhanced_direct'
                content_session.difficulty_level = 'Medium'
                content_session.learning_generated = False
                content_session.quiz_generated = False
                db.session.add(content_session)
                db.session.commit()
                selected_session = content_session
                logging.info(f"Created new ContentSession {content_session.id} on-demand for URL: {content_session.youtube_url}")
            else:
                return redirect(url_for('index'))
        
        # Validate session data
        if not selected_session.youtube_url or not selected_session.video_title:
            logging.error(f"Session {session_id} has incomplete video data")
            flash('Content validation failed. Please generate new content.', 'error')
            return redirect(url_for('index'))
        
        # Use selected session
        quiz_session = selected_session
        
        # For ContentSession, generate content in parallel if needed  
        if hasattr(quiz_session, 'learning_generated'):
            # This is a ContentSession - use unified approach
            content_session = quiz_session
            
            # Generate content in parallel if needed
            import concurrent.futures
            import threading
            
            learning_data = None
            questions = None
            
            # Determine what needs to be generated - always regenerate for videos without transcripts
            # to ensure authentic content specific to each video
            processor = YouTubeProcessor()
            transcript = processor.get_transcript(content_session.youtube_url)
            
            need_learning = not content_session.learning_generated
            need_quiz = not content_session.has_quiz_for_difficulty(content_session.difficulty_level)
            
            # For videos without transcripts (like music videos), show error instead of infinite retries
            if not transcript:
                logging.error(f"No transcript available for {content_session.youtube_url}. Cannot generate content.")
                flash('Error fetching content from the video. The system currently works for videos in English with available transcripts.', 'error')
                return redirect(url_for('index'))
            
            if need_learning or need_quiz:
                logging.info(f"Generating content in parallel - Learning: {need_learning}, Quiz: {need_quiz}")
                
                def generate_learning():
                    if need_learning:
                        learning_gen = get_learning_generator()
                        return learning_gen.generate_learning_content(content_session.youtube_url)
                    return None
                
                def generate_quiz():
                    if need_quiz:
                        quiz_gen = get_quiz_generator()
                        return quiz_gen.generate_enhanced_direct(content_session.youtube_url, content_session.difficulty_level)
                    return None
                
                # Execute in parallel using ThreadPoolExecutor
                with concurrent.futures.ThreadPoolExecutor(max_workers=2) as executor:
                    future_learning = executor.submit(generate_learning) if need_learning else None
                    future_quiz = executor.submit(generate_quiz) if need_quiz else None
                    
                    # Wait for results
                    if future_learning:
                        try:
                            learning_data = future_learning.result(timeout=30)
                            if learning_data:
                                content_session.set_learning_content(learning_data)
                                content_session.learning_generated = True
                                logging.info(f"Learning content generated and saved for session {session_id}")
                            else:
                                logging.warning(f"Failed to generate learning content for session {session_id}")
                        except Exception as e:
                            logging.error(f"Error generating learning content: {str(e)}")
                    
                    if future_quiz:
                        try:
                            questions = future_quiz.result(timeout=30)
                            if questions:
                                content_session.set_questions(questions, content_session.difficulty_level)
                                logging.info(f"Quiz questions generated and saved for session {session_id}")
                            else:
                                logging.warning(f"Failed to generate quiz questions for session {session_id}")
                        except Exception as e:
                            logging.error(f"Error generating quiz questions: {str(e)}")
                
                # Commit all changes at once
                db.session.commit()
            
            # Get the final data
            questions = content_session.get_questions(content_session.difficulty_level)
            learning_content = content_session.get_learning_content()
            
            # Process learning content for proper markdown rendering
            if learning_content and learning_content.get('content'):
                from markdown_processor import process_markdown_content
                learning_content['content'] = process_markdown_content(learning_content['content'])
            
        else:
            # Fallback to old QuizSession for existing quizzes
            quiz_session = QuizSession.query.get_or_404(session_id)
            questions = quiz_session.get_questions()
            
            # Check if we already have learning content stored in LearningSession
            from models import LearningSession
            existing_learning = LearningSession.query.filter_by(youtube_url=quiz_session.youtube_url).first()
            
            if existing_learning and existing_learning.get_content():
                learning_content = existing_learning.get_content()
                logging.info(f"Using existing learning content for session {session_id}")
            else:
                # Generate new learning content for legacy quiz sessions
                logging.info(f"Legacy quiz session {session_id}, generating learning content")
                learning_gen = get_learning_generator()
                learning_data = learning_gen.generate_learning_content(quiz_session.youtube_url)
                
                if learning_data:
                    # Process the markdown content for proper display
                    from markdown_processor import process_markdown_content
                    if 'content' in learning_data:
                        learning_data['content'] = process_markdown_content(learning_data['content'])
                        logging.info(f"Learning content structure: {list(learning_data.keys())}")
                        logging.info(f"Content length: {len(learning_data['content']) if learning_data['content'] else 0}")
                    
                    # Store in LearningSession for future use
                    if not existing_learning:
                        new_learning_session = LearningSession()
                        new_learning_session.youtube_url = quiz_session.youtube_url
                        new_learning_session.video_title = quiz_session.video_title
                        new_learning_session.set_content(learning_data)
                        db.session.add(new_learning_session)
                        db.session.commit()
                        logging.info(f"Stored learning content in new LearningSession")
                    
                    learning_content = learning_data
                    logging.info(f"Learning content generated and processed for legacy session {session_id}")
                else:
                    learning_content = None
                    logging.warning(f"Failed to generate learning content for legacy session {session_id}")
        
        # Extract video ID for embedding
        processor = YouTubeProcessor()
        video_id = processor._extract_video_id(quiz_session.youtube_url)
        
        # Ensure explanations are available
        if questions:
            for question in questions:
                if not question.get('explanation'):
                    question['explanation'] = "Explanation not available for this question."
        
        # Check URL parameters for initial mode and difficulty changes
        initial_mode = request.args.get('mode', 'quiz')
        url_difficulty = request.args.get('difficulty')
        
        # Handle difficulty change if specified in URL
        if url_difficulty and content_session and url_difficulty.lower() != content_session.difficulty_level.lower():
            content_session.difficulty_level = url_difficulty.lower()
            db.session.commit()
            
            # Generate quiz for new difficulty if not cached
            if not content_session.has_quiz_for_difficulty(url_difficulty.lower()):
                logging.info(f"Generating quiz for new difficulty: {url_difficulty}")
                quiz_gen = get_quiz_generator()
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
                quiz_gen = get_quiz_generator()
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
    # Redirect any invalid URL to home page
    return redirect(url_for('index'))

@app.errorhandler(500)
def internal_error(error):
    db.session.rollback()
    return render_template('500.html'), 500

# Catch-all route for any unmatched URLs
@app.route('/<path:path>', methods=['GET', 'POST'])
def catch_all(path):
    """Redirect any unmatched URL to home page"""
    return redirect(url_for('index'))


@app.route('/loading/quiz/<int:session_id>')
def loading_quiz(session_id):
    """Show loading screen while generating quiz content"""
    session = QuizSession.query.get_or_404(session_id)
    return render_template('loading_simple.html', session=session, content_type='quiz')

@app.route('/loading/learning/<session_id>')
def loading_learning(session_id):
    """Show loading screen while generating learning content"""
    # Resolve session identifier (hash or integer)
    session = resolve_session_identifier(session_id)
    if not session:
        flash('Session not found', 'error')
        return redirect(url_for('index'))
    
    # If user accessed with integer ID, redirect to hash-based URL
    try:
        int(session_id)  # If this succeeds, it's an integer ID
        hash_url = url_for('loading_learning', session_id=session.get_url_hash())
        return redirect(hash_url)
    except ValueError:
        pass  # It's already a hash, continue normally
    
    return render_template('loading_simple.html', session=session, content_type='learning')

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

@app.route('/check-status/learning/<session_id>')
def check_learning_status(session_id):
    """Check if learning generation is complete, generate if needed"""
    try:
        # Resolve session identifier (hash or integer)
        content_session = resolve_session_identifier(session_id)
        
        # For status checks, use internal ID for database operations
        if content_session:
            internal_session_id = content_session.id
        else:
            content_session = None
        
        # Create session on-demand if it doesn't exist
        if not content_session:
            # Try to find a working session to copy URL from or create placeholder
            latest_working = ContentSession.query.filter_by(learning_generated=True).order_by(ContentSession.created_at.desc()).first()
            if latest_working:
                content_session = ContentSession()
                content_session.youtube_url = latest_working.youtube_url
                content_session.video_title = latest_working.video_title
                content_session.processing_mode = 'enhanced_direct'
                content_session.difficulty_level = 'Medium'
                content_session.learning_generated = False
                content_session.quiz_generated = False
                db.session.add(content_session)
                db.session.commit()
                # Update the session_id to match the newly created one
                session_id = content_session.id
            else:
                return jsonify({'complete': False, 'error': True, 'message': 'No sessions available'})
        
        if content_session.learning_generated:
            return jsonify({
                'complete': True,
                'redirect_url': url_for('content_learning', session_id=content_session.get_url_hash())
            })
        else:
            # Generate learning content in the background
            try:
                learning_gen = get_learning_generator()
                learning_data = learning_gen.generate_learning_content(content_session.youtube_url)
                
                if learning_data:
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
                    
                    return jsonify({
                        'complete': True,
                        'redirect_url': url_for('content_learning', session_id=content_session.get_url_hash())
                    })
                else:
                    return jsonify({'complete': False, 'error': True})
                    
            except Exception as gen_error:
                logging.error(f"Error generating learning content: {str(gen_error)}")
                return jsonify({'complete': False, 'error': True})
            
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
        
        # Process YouTube video
        processor = YouTubeProcessor()
        video_info = processor.get_video_info(youtube_url)
        
        if not video_info:
            flash('Invalid YouTube URL or video not accessible', 'error')
            return redirect(url_for('index'))
        
        # Create new unified content session for each request
        content_session = ContentSession()
        content_session.youtube_url = youtube_url
        content_session.video_title = video_info.get('title', 'Unknown')
        content_session.processing_mode = 'enhanced_direct'
        content_session.difficulty_level = difficulty_level
        db.session.add(content_session)
        db.session.commit()
        
        # Redirect to loading screen immediately with hash-based URL
        return redirect(url_for('loading_learning', session_id=content_session.get_url_hash()))
        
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

@app.route('/content/quiz/<session_id>')
@app.route('/content/quiz/<session_id>/<difficulty>')
def content_quiz(session_id, difficulty=None):
    """Display quiz using unified content session with optional difficulty switching"""
    try:
        # Resolve session identifier (hash or integer)
        content_session = resolve_session_identifier(session_id)
        if not content_session:
            flash('Quiz session not found', 'error')
            return redirect(url_for('index'))
        
        # If user accessed with integer ID, redirect to hash-based URL
        try:
            int(session_id)  # If this succeeds, it's an integer ID
            hash_url = url_for('content_quiz', session_id=content_session.get_url_hash(), difficulty=difficulty)
            return redirect(hash_url)
        except ValueError:
            pass  # It's already a hash, continue normally
        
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
            quiz_gen = get_quiz_generator()
            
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

@app.route('/content/learning/<session_id>')
def content_learning(session_id):
    """Display learning content using unified content session"""
    try:
        # Resolve session identifier (hash or integer)
        content_session = resolve_session_identifier(session_id)
        if not content_session:
            flash('Learning session not found', 'error')
            return redirect(url_for('index'))
        
        # If user accessed with integer ID, redirect to hash-based URL
        try:
            int(session_id)  # If this succeeds, it's an integer ID
            hash_url = url_for('content_learning', session_id=content_session.get_url_hash())
            return redirect(hash_url)
        except ValueError:
            pass  # It's already a hash, continue normally
        
        # Generate learning content if not already generated or if retry requested
        if not content_session.learning_generated or request.args.get('retry') == 'true':
            learning_gen = get_learning_generator()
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
                quiz_gen = get_quiz_generator()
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
            quiz_gen = get_quiz_generator()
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
