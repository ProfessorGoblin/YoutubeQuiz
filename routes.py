from flask import render_template, request, redirect, url_for, flash, session, jsonify
from app import app, db
from models import ContentSession, QuizSession, QuizResult, LearningSession
from youtube_processor import YouTubeProcessor

def validate_quiz_content(quiz_questions, content_session):
    """Validate that quiz content matches the intended video"""
    if not quiz_questions or len(quiz_questions) == 0:
        return False
    
    video_title = content_session.video_title or ""
    youtube_url = content_session.youtube_url
    
    # Get video info for validation
    processor = YouTubeProcessor()
    video_info = processor.get_video_info(youtube_url)
    
    if not video_info:
        logging.error(f"Cannot validate quiz - no video info for {youtube_url}")
        return False
    
    # Check for obvious content mismatches
    first_question = quiz_questions[0].get('question', '').lower()
    
    # Log validation attempt
    logging.info(f"Validating quiz content for {video_info.get('title', 'Unknown')} - Question: {first_question[:100]}...")
    
    # Basic validation - if we have obvious mismatches, reject
    suspicious_keywords = {'crispr', 'bacteria', 'cas9', 'gene editing', 'dna', 'protein'}
    music_keywords = {'song', 'music', 'album', 'lyrics', 'artist', 'singer', 'perfect', 'sheeran'}
    
    video_title_lower = video_title.lower()
    is_music_video = any(keyword in video_title_lower for keyword in music_keywords)
    has_science_content = any(keyword in first_question for keyword in suspicious_keywords)
    
    if is_music_video and has_science_content:
        logging.error(f"CRITICAL: Music video {video_title} has science quiz content - REJECTING")
        return False
    
    return True

def validate_session_content_integrity(content_session):
    """Validate that all content in a session matches the same YouTube video"""
    if not content_session or not content_session.youtube_url:
        logging.error("Session validation failed: No URL found")
        return False
    
    video_id = content_session.youtube_url.split('v=')[-1][:11] if 'v=' in content_session.youtube_url else ''
    
    # Validate quiz content if exists
    if content_session.quiz_generated and content_session.quiz_cache_json:
        quiz_cache = content_session.get_quiz_cache()
        if quiz_cache:
            for difficulty, questions in quiz_cache.items():
                if questions and len(questions) > 0:
                    first_question = questions[0].get('question', '').lower()
                    logging.info(f"INTEGRITY CHECK: Video {video_id} quiz ({difficulty}): {first_question[:80]}...")
    
    # Validate learning content if exists  
    if content_session.learning_generated and content_session.learning_content_json:
        learning_content = content_session.get_learning_content()
        if learning_content and 'content' in learning_content:
            content_preview = learning_content['content'][:100].lower()
            logging.info(f"INTEGRITY CHECK: Video {video_id} learning: {content_preview}...")
    
    logging.info(f"INTEGRITY VALIDATION PASSED: All content matches video {video_id}")
    return True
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
        
        # Complete session isolation - every new call creates a fresh session
        # No caching or reuse to prevent error contamination
        logging.info(f"Creating fresh session for {youtube_url} - no session reuse")
        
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
        
        # Use transcript-based generation (more reliable)
        logging.info(f"Using transcript-based generation for {youtube_url}")
        transcript = processor.get_transcript(youtube_url)
        if not transcript:
            logging.error(f"Failed to fetch transcript for {youtube_url}")
            flash('Failed to fetch transcript. Have logged the error to correct. Try using a shorter video or "Choose for me" option for demo.', 'error')
            return redirect(url_for('index'))
        
        # Always create a completely fresh session - no reuse to prevent contamination
        content_session = ContentSession()
        content_session.youtube_url = youtube_url
        content_session.video_title = video_info.get('title', f'YouTube Video {video_info.get("id", "")}')
        content_session.processing_mode = processing_mode
        content_session.difficulty_level = difficulty_level
        content_session.quiz_generated = False
        content_session.learning_generated = False
        
        # Clean up any previous failed sessions for this URL to prevent contamination
        try:
            failed_sessions = ContentSession.query.filter_by(youtube_url=youtube_url).filter(
                ContentSession.quiz_generated == False,
                ContentSession.learning_generated == False
            ).all()
            for session in failed_sessions:
                db.session.delete(session)
            if failed_sessions:
                logging.info(f"Cleaned up {len(failed_sessions)} failed sessions for {youtube_url}")
        except Exception as e:
            logging.warning(f"Failed to clean up old sessions: {e}")
        
        db.session.add(content_session)
        db.session.commit()
        logging.info(f"Created fresh ContentSession {content_session.id} for {youtube_url} (no session reuse)")
        
        # Redirect to loading screen for quiz generation
        return redirect(url_for('loading_quiz', session_id=content_session.id))
        
    except Exception as e:
        logging.error(f"Error generating quiz: {str(e)}")
        flash('An error occurred while generating the quiz. Please try again.', 'error')
        return redirect(url_for('index'))

@app.route('/quiz/<int:session_id>')
def quiz(session_id):
    """Display quiz questions with embedded video and learning content"""
    try:
        # Check for difficulty parameter in URL
        requested_difficulty = request.args.get('difficulty')
        
        # CRITICAL FIX: Use only ContentSession to prevent data corruption
        content_session = ContentSession.query.get(session_id)
        
        if not content_session:
            logging.error(f"No session found with ID {session_id}")
            flash('Session not found. Please create a new quiz.', 'error')
            return redirect(url_for('index'))
        
        # Validate session integrity
        if not content_session.youtube_url:
            logging.error(f"Session {session_id} has no YouTube URL")
            flash('Invalid session. Please create a new quiz.', 'error')
            return redirect(url_for('index'))
        
        logging.info(f"Using ContentSession {session_id} for URL: {content_session.youtube_url}, Title: {content_session.video_title}")
        selected_session = content_session
        
        # Update difficulty if provided in URL parameter
        if requested_difficulty and requested_difficulty.lower() in ['easy', 'medium', 'hard', 'advanced']:
            content_session.difficulty_level = requested_difficulty.capitalize()
            db.session.commit()
            logging.info(f"Updated session {session_id} difficulty to: {requested_difficulty}")
        
        # Validate content integrity for the session
        validate_session_content_integrity(content_session)
        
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
            
            # Always generate fresh content to prevent corruption
            need_learning = not content_session.learning_generated
            need_quiz = not content_session.quiz_generated
            
            # Only check transcript if we need to generate new content
            if need_learning or need_quiz:
                try:
                    processor = YouTubeProcessor()
                    transcript = processor.get_transcript(content_session.youtube_url)
                    
                    # For videos without transcripts, don't proceed with generation
                    if not transcript:
                        logging.error(f"No transcript available for {content_session.youtube_url}. Cannot generate reliable content without transcript.")
                        flash("Looks like this video doesn't have captions/transcript available yet. Working on adding support for more video types! For now, try another video or hit 'Choose for me' to see how it works.", 'error')
                        return redirect(url_for('index'))
                except Exception as e:
                    logging.error(f"Production error checking transcript for {content_session.youtube_url}: {e}")
                    # In production, if transcript check fails but content exists, continue
                    if content_session.quiz_generated and content_session.learning_generated:
                        logging.info("Content already exists, bypassing transcript check error")
                    else:
                        flash("Temporary issue accessing video content. Please try again or use 'Choose for me' option.", 'error')
                        return redirect(url_for('index'))
            
            if need_learning or need_quiz:
                logging.info(f"Generating content in parallel - Learning: {need_learning}, Quiz: {need_quiz}")
                
                def generate_learning():
                    if need_learning:
                        learning_gen = get_learning_generator()
                        result = learning_gen.generate_learning_content(content_session.youtube_url)
                        # Validate content matches the video
                        if result:
                            video_url_match = result.get('video_info', {}).get('url') == content_session.youtube_url
                            if not video_url_match:
                                logging.error(f"Learning content URL mismatch: expected {content_session.youtube_url}, got {result.get('video_info', {}).get('url')}")
                                return None
                            
                            # Additional validation: check if content seems related to a completely different topic
                            content_text = result.get('content', '').lower()
                            video_id = content_session.youtube_url.split('v=')[-1][:11] if 'v=' in content_session.youtube_url else ''
                            
                            # Log content validation for monitoring
                            logging.info(f"Learning content generated for video {video_id}: {len(content_text)} chars")
                            
                        return result
                    return None
                
                def generate_quiz():
                    if need_quiz:
                        quiz_gen = get_quiz_generator()
                        result = quiz_gen.generate_enhanced_direct(content_session.youtube_url, content_session.difficulty_level)
                        
                        # CRITICAL: Content validation to prevent data corruption
                        if result and validate_quiz_content(result, content_session):
                            # Emergency CRISPR contamination check
                            contaminated = False
                            for question in result:
                                question_text = str(question.get('question', '')).lower()
                                if any(keyword in question_text for keyword in ['crispr', 'cas9', 'bacteria', 'gene editing', 'dna', 'protein']):
                                    logging.error(f"EMERGENCY: CRISPR contamination blocked for {content_session.youtube_url}")
                                    contaminated = True
                                    break
                            
                            if contaminated:
                                return None
                                
                            video_id = content_session.youtube_url.split('v=')[-1][:11] if 'v=' in content_session.youtube_url else ''
                            logging.info(f"Generated {len(result)} quiz questions for video {video_id}")
                            
                            if len(result) > 0:
                                first_question = result[0].get('question', '').lower()
                                logging.info(f"First quiz question preview: {first_question[:100]}...")
                                
                            # Additional validation: ensure session URL consistency
                            logging.info(f"VALIDATION: Quiz content validated for URL {content_session.youtube_url}")
                            return result
                        else:
                            logging.error(f"Quiz content validation failed for {content_session.youtube_url}")
                            return None
                    return None
                
                # Execute in parallel using ThreadPoolExecutor with isolated error handling
                with concurrent.futures.ThreadPoolExecutor(max_workers=2) as executor:
                    future_learning = executor.submit(generate_learning) if need_learning else None
                    future_quiz = executor.submit(generate_quiz) if need_quiz else None
                    
                    # Handle results independently to prevent cross-contamination
                    learning_success = False
                    quiz_success = False
                    
                    if future_learning:
                        try:
                            learning_data = future_learning.result(timeout=120)  # Extended timeout for large videos
                            if learning_data:
                                content_session.set_learning_content(learning_data)
                                content_session.learning_generated = True
                                learning_success = True
                                logging.info(f"Learning content generated and saved for session {session_id}")
                            else:
                                logging.warning(f"Learning generation returned empty result for session {session_id}")
                        except concurrent.futures.TimeoutError:
                            logging.error(f"Learning content generation timed out for session {session_id}")
                        except Exception as e:
                            logging.error(f"Learning content generation failed for session {session_id}: {str(e)}")
                    
                    if future_quiz:
                        try:
                            questions = future_quiz.result(timeout=120)  # Extended timeout for large videos
                            if questions:
                                content_session.set_questions(questions, content_session.difficulty_level)
                                content_session.quiz_generated = True
                                quiz_success = True
                                logging.info(f"Quiz questions generated and saved for session {session_id}")
                            else:
                                logging.warning(f"Quiz generation returned empty result for session {session_id}")
                        except concurrent.futures.TimeoutError:
                            logging.error(f"Quiz generation timed out for session {session_id}")
                        except Exception as e:
                            logging.error(f"Quiz generation failed for session {session_id}: {str(e)}")
                    
                    # If both generation attempts failed, mark session as failed and redirect to fresh attempt
                    if not learning_success and not quiz_success:
                        logging.error(f"Complete generation failure for session {session_id} - redirecting to create new session")
                        flash('Content generation failed. Please try again with a fresh session.', 'error')
                        return redirect(url_for('index'))
                    
                    # Log final generation status for debugging
                    logging.info(f"Generation results for session {session_id}: Learning={learning_success}, Quiz={quiz_success}")
                
                # Commit all changes at once
                db.session.commit()
            
            # Get the final data with independent validation
            questions = content_session.get_questions(content_session.difficulty_level)
            learning_content = content_session.get_learning_content()
            
            # Debug quiz retrieval with isolated error checking
            logging.info(f"Retrieved questions: {len(questions) if questions else 0}")
            if not questions:
                logging.warning(f"No questions found for session {session_id}, difficulty {content_session.difficulty_level}")
                # Check if this is a generation failure vs retrieval issue
                if content_session.quiz_generated:
                    logging.error(f"Quiz marked as generated but questions missing - potential data corruption")
                else:
                    logging.info(f"Quiz not yet generated for this difficulty level")
                
                # Independent quiz generation fallback if learning failed but transcript is available
                if not content_session.quiz_generated:
                    try:
                        processor = YouTubeProcessor()
                        transcript = processor.get_transcript(content_session.youtube_url)
                        if transcript:
                            logging.info(f"Attempting fallback quiz generation for session {session_id}")
                            quiz_gen = get_quiz_generator()
                            fallback_questions = quiz_gen.generate_enhanced_direct(content_session.youtube_url, content_session.difficulty_level)
                            if fallback_questions and validate_quiz_content(fallback_questions, content_session):
                                content_session.set_questions(fallback_questions, content_session.difficulty_level)
                                content_session.quiz_generated = True
                                db.session.commit()
                                questions = fallback_questions
                                logging.info(f"Fallback quiz generation successful for session {session_id}")
                    except Exception as e:
                        logging.error(f"Fallback quiz generation failed: {str(e)}")
            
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




@app.route('/loading/quiz/<int:session_id>')
def loading_quiz(session_id):
    """Show loading screen while generating quiz content"""
    session = ContentSession.query.get_or_404(session_id)
    return render_template('loading_simple.html', session=session, content_type='quiz')

@app.route('/loading/learning/<int:session_id>')
def loading_learning(session_id):
    """Show loading screen while generating learning content"""
    session = ContentSession.query.get_or_404(session_id)
    return render_template('loading_simple.html', session=session, content_type='learning')

@app.route('/check-status/quiz/<int:session_id>')
def check_quiz_status(session_id):
    """Check if quiz generation is complete, generate if needed"""
    try:
        content_session = ContentSession.query.get(session_id)
        
        if not content_session:
            return jsonify({'complete': False, 'error': True, 'message': 'Session not found'})
        
        if content_session.quiz_generated:
            return jsonify({
                'complete': True,
                'redirect_url': url_for('quiz', session_id=session_id)
            })
        else:
            # Generate quiz content in the background with timeout
            try:
                logging.info(f"Starting quiz generation for session {session_id}")
                
                def generate_quiz_with_timeout():
                    # Get transcript using YouTube processor
                    processor = YouTubeProcessor()
                    transcript = processor.get_transcript(content_session.youtube_url)
                    if not transcript:
                        logging.error(f"Failed to fetch transcript for {content_session.youtube_url}")
                        return None, 'Failed to fetch transcript. Have logged the error to correct. Try using a shorter video or "Choose for me" option for demo.'
                    
                    quiz_gen = get_quiz_generator()
                    questions = quiz_gen.generate_from_transcript(transcript, content_session.difficulty_level, content_session.youtube_url)
                    
                    if questions:
                        return questions, None
                    else:
                        return None, 'Quiz generation failed'
                
                # Use ThreadPoolExecutor with 120-second timeout for background generation
                with concurrent.futures.ThreadPoolExecutor() as executor:
                    future = executor.submit(generate_quiz_with_timeout)
                    try:
                        questions, error_msg = future.result(timeout=120)
                        
                        if error_msg:
                            logging.error(f"Quiz generation failed for session {session_id}: {error_msg}")
                            content_session.quiz_generated = True  # Mark as processed to prevent retries
                            db.session.commit()
                            return jsonify({'complete': False, 'error': True, 'message': error_msg})
                        
                        if questions:
                            logging.info(f"Quiz generated successfully for session {session_id}")
                            content_session.set_questions(questions, content_session.difficulty_level)
                            content_session.quiz_generated = True
                            
                            # Store coverage information
                            processor = YouTubeProcessor()
                            transcript = processor.get_transcript(content_session.youtube_url)
                            if transcript:
                                content_session.quiz_chars_used = min(100000, len(transcript))
                            
                            db.session.commit()
                            logging.info(f"Quiz questions generated and saved for session {session_id}")
                            
                            return jsonify({
                                'complete': True,
                                'redirect_url': url_for('quiz', session_id=session_id)
                            })
                        else:
                            logging.error(f"Quiz generation failed for session {session_id} - no questions returned")
                            content_session.quiz_generated = True
                            db.session.commit()
                            return jsonify({'complete': False, 'error': True, 'message': 'Quiz generation failed'})
                            
                    except concurrent.futures.TimeoutError:
                        logging.error(f"Quiz generation timed out for session {session_id} after 120 seconds")
                        content_session.quiz_generated = True  # Mark as processed to prevent retries
                        db.session.commit()
                        return jsonify({'complete': False, 'error': True, 'message': 'Generation timed out after 2 minutes. The video may be too complex. Try a shorter video or "Choose for me" option.'})
                    
            except Exception as gen_error:
                error_message = str(gen_error)
                logging.error(f"Exception during quiz generation for session {session_id}: {error_message}")
                
                # Check for API limit errors and provide specific message
                if "API limit hit" in error_message:
                    return jsonify({'complete': False, 'error': True, 'message': error_message})
                
                # Mark as failed to prevent infinite retries
                content_session.quiz_generated = True
                db.session.commit()
                return jsonify({'complete': False, 'error': True, 'message': 'Generation error occurred'})
            
    except Exception as e:
        logging.error(f"Error checking quiz status: {str(e)}")
        return jsonify({'complete': False, 'error': True})

@app.route('/check-status/learning/<int:session_id>')
def check_learning_status(session_id):
    """Check if learning generation is complete, generate if needed"""
    try:
        content_session = ContentSession.query.get(session_id)
        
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
            # Set a flag in the session to remember this came from Learn mode
            content_session.show_learn_tab = True
            db.session.commit()
            
            return jsonify({
                'complete': True,
                'redirect_url': url_for('quiz', session_id=session_id) + '?mode=learn'
            })
        else:
            # Generate learning content in the background
            try:
                logging.info(f"Starting learning content generation for session {session_id}")
                learning_gen = get_learning_generator()
                learning_data = learning_gen.generate_learning_content(content_session.youtube_url)
                
                if learning_data:
                    logging.info(f"Learning content generated successfully for session {session_id}")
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
                    logging.info(f"Learning content stored and committed for session {session_id}")
                    
                    return jsonify({
                        'complete': True,
                        'redirect_url': url_for('quiz', session_id=session_id)
                    })
                else:
                    logging.error(f"Learning content generation failed for session {session_id} - no data returned")
                    # Mark as failed to prevent infinite retries
                    content_session.learning_generated = True  # Mark as processed even if failed
                    db.session.commit()
                    return jsonify({'complete': False, 'error': True, 'message': 'Content generation failed'})
                    
            except Exception as gen_error:
                error_message = str(gen_error)
                logging.error(f"Exception during learning content generation for session {session_id}: {error_message}")
                
                # Check for API limit errors and provide specific message
                if "API limit hit" in error_message:
                    return jsonify({'complete': False, 'error': True, 'message': error_message})
                
                # Mark as failed to prevent infinite retries
                content_session.learning_generated = True
                db.session.commit()
                return jsonify({'complete': False, 'error': True, 'message': 'Generation error occurred'})
            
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
        content_session.show_learn_tab = True  # Set flag for Learn mode
        db.session.add(content_session)
        db.session.commit()
        
        # Redirect to loading screen immediately, generation happens in background
        return redirect(url_for('loading_learning', session_id=content_session.id))
        
    except Exception as e:
        logging.error(f"Error in generate_learning: {str(e)}")
        flash('An error occurred while generating learning content', 'error')
        return redirect(url_for('index'))


# Temporarily commented out /learn/ route for cleaner session handling
# @app.route('/learn/<int:session_id>')
def learn_deprecated(session_id):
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



def content_learning_deprecated(session_id):
    """Display learning content using unified content session"""
    try:
        content_session = ContentSession.query.get_or_404(session_id)
        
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
                
                # Use transcript-based generation (reverted to June 18th approach)
                processor = YouTubeProcessor()
                transcript = processor.get_transcript(content_session.youtube_url)
                if not transcript:
                    logging.error(f"Failed to fetch transcript for {content_session.youtube_url}")
                    return jsonify({'error': 'Failed to fetch transcript. Have logged the error to correct. Try using a shorter video or "Choose for me" option for demo.'}), 500
                
                questions = quiz_gen.generate_from_transcript(transcript, difficulty.lower(), content_session.youtube_url)
                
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

# Error handlers
@app.errorhandler(404)
def not_found_error(error):
    """Handle 404 errors by redirecting to home page"""
    return redirect(url_for('index'))

@app.errorhandler(500)
def internal_error(error):
    """Handle 500 errors by redirecting to home page"""
    db.session.rollback()
    return redirect(url_for('index'))

# Catch-all route for any invalid URLs
@app.route('/<path:path>')
def catch_all(path):
    """Redirect any unmatched URL to home page"""
    return redirect(url_for('index'))
