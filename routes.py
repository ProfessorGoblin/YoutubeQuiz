from flask import render_template, request, redirect, url_for, flash, session, jsonify
from app import app, db
from models import ContentSession, QuizSession, QuizResult, LearningSession
from youtube_processor import YouTubeProcessor
from markdown_processor import process_markdown_content
from sqlalchemy import text
import logging
import concurrent.futures

# Lazy imports to handle system library issues
_quiz_generator = None
_learning_generator = None

def get_or_create_session_id_for_video(youtube_url):
    """Get existing session ID for video or create new one, ensuring single session per video"""
    import os
    import fcntl
    import json
    
    # Use a mapping file to track URL -> session ID relationships
    mapping_file = 'video_sessions.json'
    session_file = 'session_counter.txt'
    
    try:
        # Load existing video -> session mappings
        if os.path.exists(mapping_file):
            with open(mapping_file, 'r') as f:
                video_sessions = json.load(f)
        else:
            video_sessions = {}
        
        # Check if we already have a session for this video
        if youtube_url in video_sessions:
            existing_id = video_sessions[youtube_url]
            logging.info(f"Reusing existing session ID {existing_id} for video: {youtube_url}")
            return existing_id
        
        # Create new session ID for this video
        try:
            # Use file locking to ensure thread safety
            with open(session_file, 'r+') as f:
                fcntl.flock(f.fileno(), fcntl.LOCK_EX)
                try:
                    current_id = int(f.read().strip())
                except (ValueError, FileNotFoundError):
                    current_id = 599  # Will be incremented to 600
                
                next_id = current_id + 1
                f.seek(0)
                f.write(str(next_id))
                f.truncate()
                fcntl.flock(f.fileno(), fcntl.LOCK_UN)
        except FileNotFoundError:
            # Create file if it doesn't exist, starting from 600
            with open(session_file, 'w') as f:
                f.write('600')
            next_id = 600
        
        # Save the mapping
        video_sessions[youtube_url] = next_id
        with open(mapping_file, 'w') as f:
            json.dump(video_sessions, f)
        
        logging.info(f"Created new session ID {next_id} for video: {youtube_url}")
        return next_id
        
    except Exception as e:
        # Fallback to timestamp-based ID if file operations fail
        import time
        fallback_id = int(time.time()) % 100000 + 600
        logging.warning(f"Session file error: {e}, using fallback ID: {fallback_id}")
        return fallback_id

def get_next_unified_session_id():
    """Legacy function for backward compatibility"""
    import time
    return int(time.time()) % 100000 + 600

def store_content_to_file(session_id, content_type, content_data):
    """Store content to file when database is unavailable"""
    import json
    import os
    
    content_file = f'session_content_{session_id}.json'
    
    try:
        # Load existing content
        if os.path.exists(content_file):
            with open(content_file, 'r') as f:
                session_content = json.load(f)
        else:
            session_content = {}
        
        # Store new content
        session_content[content_type] = content_data
        
        # Save back to file
        with open(content_file, 'w') as f:
            json.dump(session_content, f)
        
        logging.info(f"Stored {content_type} content to file for session {session_id}")
        return True
    except Exception as e:
        logging.error(f"Failed to store content to file: {e}")
        return False

def load_content_from_file(session_id, content_type):
    """Load content from file when database is unavailable"""
    import json
    import os
    
    content_file = f'session_content_{session_id}.json'
    
    try:
        if os.path.exists(content_file):
            with open(content_file, 'r') as f:
                session_content = json.load(f)
            return session_content.get(content_type, None)
    except Exception as e:
        logging.error(f"Failed to load content from file: {e}")
    
    return None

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
    """Process YouTube URL and generate unified content session"""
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
        
        # Get or reuse session ID for this video (ensures single session per video)
        session_id = get_or_create_session_id_for_video(youtube_url)
        
        # Try to create database session, but continue without it if database is unavailable
        try:
            content_session = ContentSession()
            content_session.id = session_id
            content_session.youtube_url = youtube_url
            content_session.video_title = video_info.get('title', 'Unknown')
            content_session.processing_mode = processing_mode
            content_session.difficulty_level = difficulty_level
            content_session.quiz_generated = False
            content_session.learning_generated = False
            
            db.session.add(content_session)
            db.session.commit()
            logging.info(f"Created database session {session_id} for URL: {youtube_url}")
        except Exception as e:
            logging.warning(f"Database unavailable, continuing with session {session_id} without database storage: {e}")
        
        # Store session data in URL parameters as fallback
        mode = 'learn' if processing_mode == 'learning' else 'quiz'
        redirect_url = url_for('quiz', session_id=session_id)
        redirect_url += f'?mode={mode}&url={youtube_url}&title={video_info.get("title", "Unknown")}&difficulty={difficulty_level}&processing_mode={processing_mode}'
        
        return redirect(redirect_url)
        
    except Exception as e:
        logging.error(f"Error generating quiz: {str(e)}")
        flash('An error occurred while generating the quiz. Please try again.', 'error')
        return redirect(url_for('index'))

@app.route('/quiz/<int:session_id>')
def quiz(session_id):
    """Display quiz questions with embedded video and learning content"""
    try:
        # Try to get session from database first
        quiz_session = None
        content_session = None
        
        try:
            # Data integrity fix: Check QuizSession first to prevent cross-contamination
            quiz_session = QuizSession.query.get(session_id)
            content_session = ContentSession.query.get(session_id)
            
            # Log both sessions for debugging
            if quiz_session:
                logging.info(f"QuizSession {session_id} found - URL: {quiz_session.youtube_url}, Title: {quiz_session.video_title}")
            if content_session:
                logging.info(f"ContentSession {session_id} found - URL: {content_session.youtube_url}, Title: {content_session.video_title}")
        except Exception as e:
            logging.warning(f"Database unavailable for session lookup: {e}")
        
        # Fallback to URL parameters if no database session found
        if not quiz_session and not content_session:
            youtube_url = request.args.get('url')
            video_title = request.args.get('title', 'Unknown')
            difficulty_level = request.args.get('difficulty', 'Medium')
            processing_mode = request.args.get('processing_mode', 'quiz')
            
            if youtube_url:
                logging.info(f"Using URL parameters for session {session_id}: {youtube_url}")
                
                # Create a temporary session object that works without database
                class TempSession:
                    def __init__(self):
                        self.id = session_id
                        self.youtube_url = youtube_url
                        self.video_title = video_title
                        self.difficulty_level = difficulty_level
                        self.processing_mode = processing_mode
                        self.quiz_generated = False
                        self.learning_generated = False
                        self.questions_json = ""
                        self.learning_content_json = ""
                    
                    def get_questions(self, difficulty=None):
                        questions = load_content_from_file(self.id, 'quiz_questions')
                        return questions if questions else []
                    
                    def has_quiz_for_difficulty(self, difficulty):
                        questions = load_content_from_file(self.id, 'quiz_questions')
                        return bool(questions)
                    
                    def get_learning_content(self):
                        content = load_content_from_file(self.id, 'learning_content')
                        return content if content else {}
                    
                    def set_learning_content(self, content):
                        store_content_to_file(self.id, 'learning_content', content)
                        self.learning_generated = True
                    
                    def set_questions(self, questions, difficulty=None):
                        store_content_to_file(self.id, 'quiz_questions', questions)
                        self.quiz_generated = True
                    
                    def get_quiz_cache(self):
                        questions = load_content_from_file(self.id, 'quiz_questions')
                        if questions:
                            return {self.difficulty_level.lower(): questions}
                        return {}
                    
                    def set_questions_for_difficulty(self, questions, difficulty):
                        store_content_to_file(self.id, 'quiz_questions', questions)
                        self.quiz_generated = True
                
                content_session = TempSession()
                selected_session = content_session
            else:
                flash('Session not found and no video data provided', 'error')
                return redirect(url_for('index'))
        else:
            # Simple conflict resolution: Always prefer QuizSession for /quiz/ routes
            if quiz_session and content_session:
                if quiz_session.youtube_url != content_session.youtube_url:
                    logging.warning(f"ID conflict: Using QuizSession data for /quiz/{session_id}")
                    content_session = None
            
            # Prioritize QuizSession for data integrity when both exist
            if quiz_session and content_session:
                selected_session = quiz_session
            elif content_session:
                selected_session = content_session
            elif quiz_session:
                selected_session = quiz_session
            else:
                # This should not happen due to the fallback above, but just in case
                flash('Session not found', 'error')
                return redirect(url_for('index'))
        
        # Validate session data
        if not selected_session.youtube_url:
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
                flash('Unable to fetch transcript from this video. This may happen with music videos, non-English content, or videos with restricted access. Try the "Use Demo Video" button for a working example.', 'error')
                return redirect(url_for('index'))
            
            if need_learning or need_quiz:
                logging.info(f"Starting background generation - Learning: {need_learning}, Quiz: {need_quiz}")
                
                # Check if we have at least one content type available to show the page
                has_some_content = (not need_learning and content_session.learning_generated) or (not need_quiz and content_session.has_quiz_for_difficulty(content_session.difficulty_level))
                
                if not has_some_content:
                    # No content exists - generate immediately for this specific session
                    logging.info(f"Session {session_id} has no content, generating immediately")
                    
                    try:
                        if need_quiz:
                            quiz_gen = get_quiz_generator()
                            questions = quiz_gen.generate_enhanced_direct(selected_session.youtube_url, selected_session.difficulty_level)
                            if questions:
                                import json
                                selected_session.questions_json = json.dumps(questions)
                                
                                # CRITICAL: Also store to file for when database is unavailable
                                store_content_to_file(session_id, 'quiz_questions', questions)
                                
                                db.session.commit()
                                logging.info(f"Generated {len(questions)} quiz questions for session {session_id}")
                                need_quiz = False
                                has_some_content = True
                                
                        if need_learning and not has_some_content:
                            learning_gen = get_learning_generator()
                            learning_data = learning_gen.generate_learning_content(selected_session.youtube_url)
                            if learning_data:
                                selected_session.set_learning_content(learning_data)
                                if hasattr(selected_session, 'learning_generated'):
                                    selected_session.learning_generated = True
                                db.session.commit()
                                logging.info(f"Generated learning content for session {session_id}")
                                has_some_content = True
                                
                    except Exception as e:
                        logging.error(f"Failed to generate content for session {session_id}: {str(e)}")
                        flash('Unable to generate content for this video. Please try again.', 'error')
                        return redirect(url_for('index'))

                if has_some_content:
                    # Show page with available content, generate missing content in background if needed
                    logging.info(f"Showing page for session {session_id} with content")
                    
                    # Start background generation for missing content only
                    def background_generation(url_param, title_param, difficulty_param):
                        try:
                            # Try to get session from database first, fallback to temp session if database unavailable
                            bg_session = None
                            try:
                                bg_session = ContentSession.query.get(session_id)
                                if not bg_session:
                                    # Try QuizSession as fallback
                                    from models import QuizSession
                                    bg_quiz_session = QuizSession.query.get(session_id)
                                    if bg_quiz_session:
                                        logging.info(f"Background: Using QuizSession {session_id} for generation")
                                        bg_session = bg_quiz_session
                            except Exception as e:
                                logging.warning(f"Background: Database unavailable, using file-based session: {e}")
                            
                            # If no database session, create a temporary session using URL parameters
                            if not bg_session:
                                youtube_url = url_param or getattr(selected_session, 'youtube_url', '')
                                video_title = title_param or getattr(selected_session, 'video_title', 'Unknown')
                                difficulty_level = difficulty_param or getattr(selected_session, 'difficulty_level', 'Medium')
                                
                                class BackgroundTempSession:
                                    def __init__(self):
                                        self.id = session_id
                                        self.youtube_url = youtube_url
                                        self.video_title = video_title
                                        self.difficulty_level = difficulty_level
                                        self.learning_generated = False
                                        self.quiz_generated = False
                                    
                                    def set_learning_content(self, content):
                                        store_content_to_file(self.id, 'learning_content', content)
                                        self.learning_generated = True
                                    
                                    def set_questions_for_difficulty(self, questions, difficulty):
                                        store_content_to_file(self.id, 'quiz_questions', questions)
                                        self.quiz_generated = True
                                
                                bg_session = BackgroundTempSession()
                                logging.info(f"Background: Created temp session for {youtube_url}")
                                
                            if need_learning:
                                # Mark as generating
                                setattr(bg_session, '_learning_generating', True)
                                learning_gen = get_learning_generator()
                                learning_data = learning_gen.generate_learning_content(bg_session.youtube_url)
                                if learning_data:
                                    bg_session.set_learning_content(learning_data)
                                    bg_session.learning_generated = True
                                    # Try to save to database if available
                                    try:
                                        if hasattr(bg_session, 'id') and hasattr(db.session, 'refresh'):
                                            db.session.refresh(bg_session)
                                            db.session.commit()
                                    except Exception as e:
                                        logging.warning(f"Background: Database save failed, content stored to file: {e}")
                                    logging.info(f"Background: Learning content generated and saved for session {session_id}")
                                else:
                                    logging.error(f"Background: Failed to generate learning content for session {session_id}")
                                setattr(bg_session, '_learning_generating', False)
                            
                            if need_quiz:
                                # Mark as generating  
                                setattr(bg_session, '_quiz_generating', True)
                                quiz_gen = get_quiz_generator()
                                questions = quiz_gen.generate_enhanced_direct(bg_session.youtube_url, bg_session.difficulty_level)
                                if questions:
                                    logging.info(f"Background: Generated {len(questions)} questions, saving to session {session_id}")
                                    # Save questions using our storage method
                                    bg_session.set_questions_for_difficulty(questions, bg_session.difficulty_level)
                                    logging.info(f"Background: Generated {len(questions)} questions, saved for session {session_id}")
                                    
                                    # Try to save to database if available
                                    try:
                                        if hasattr(bg_session, 'questions_json'):
                                            import json
                                            questions_json = json.dumps(questions)
                                            bg_session.questions_json = questions_json
                                            db.session.merge(bg_session)
                                            db.session.commit()
                                            logging.info(f"Background: VERIFIED - Quiz questions saved to database for session {session_id}")
                                    except Exception as e:
                                        logging.warning(f"Background: Database save failed, questions stored to file: {e}")
                                    
                                else:
                                    logging.error(f"Background: Failed to generate quiz questions for session {session_id}")
                                setattr(bg_session, '_quiz_generating', False)
                        except Exception as e:
                            logging.error(f"Background generation error: {str(e)}")
                            import traceback
                            logging.error(f"Background generation traceback: {traceback.format_exc()}")
                            # Reset generating flags on error (attempt to get fresh session)
                            try:
                                error_session = ContentSession.query.get(session_id)
                                if not error_session:
                                    from models import QuizSession
                                    error_session = QuizSession.query.get(session_id)
                                if error_session:
                                    setattr(error_session, '_learning_generating', False)
                                    setattr(error_session, '_quiz_generating', False)
                            except:
                                pass
                    
                    # Start background thread without blocking page load with app context
                    import threading
                    
                    # Capture URL parameters in current request context
                    current_url = request.args.get('url') or getattr(content_session, 'youtube_url', '')
                    current_title = request.args.get('title', 'Unknown') or getattr(content_session, 'video_title', 'Unknown')
                    current_difficulty = request.args.get('difficulty', 'Medium') or getattr(content_session, 'difficulty_level', 'Medium')
                    
                    def background_with_context():
                        with app.app_context():
                            background_generation(current_url, current_title, current_difficulty)
                    
                    background_thread = threading.Thread(target=background_with_context)
                    background_thread.daemon = True
                    background_thread.start()
                    
                else:
                    # Generate at least one content type before showing page
                    logging.info(f"No content available, generating at least one type before showing page")
                    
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
                    
                    # Try to generate at least one content type
                    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as executor:
                        future_learning = executor.submit(generate_learning) if need_learning else None
                        future_quiz = executor.submit(generate_quiz) if need_quiz else None
                        
                        # Wait for the first one to complete (with shorter timeout to avoid killing)
                        completed_futures = []
                        if future_learning:
                            completed_futures.append(future_learning)
                        if future_quiz:
                            completed_futures.append(future_quiz)
                        
                        # Use as_completed to get results as they finish
                        for future in concurrent.futures.as_completed(completed_futures, timeout=45):
                            try:
                                result = future.result()
                                if future == future_learning and result:
                                    content_session.set_learning_content(result)
                                    content_session.learning_generated = True
                                    logging.info(f"Learning content generated and saved for session {session_id}")
                                elif future == future_quiz and result:
                                    content_session.set_questions(result, content_session.difficulty_level)
                                    logging.info(f"Quiz questions generated and saved for session {session_id}")
                                
                                # Commit and break after first successful generation
                                db.session.commit()
                                
                                # Start background generation for remaining content
                                def finish_remaining():
                                    try:
                                        # Get fresh session object in this thread
                                        bg_session = ContentSession.query.get(session_id)
                                        if not bg_session:
                                            logging.error(f"Background finish: Session {session_id} not found")
                                            return
                                            
                                        for remaining_future in completed_futures:
                                            if remaining_future != future and not remaining_future.done():
                                                try:
                                                    remaining_result = remaining_future.result(timeout=30)
                                                    if remaining_future == future_learning and remaining_result:
                                                        bg_session.set_learning_content(remaining_result)
                                                        bg_session.learning_generated = True
                                                        db.session.commit()
                                                        logging.info(f"Background: Learning content completed for session {session_id}")
                                                    elif remaining_future == future_quiz and remaining_result:
                                                        bg_session.set_questions(remaining_result, bg_session.difficulty_level)
                                                        db.session.commit()
                                                        logging.info(f"Background: Quiz questions completed for session {session_id}")
                                                except Exception as e:
                                                    logging.error(f"Background completion error: {str(e)}")
                                    except Exception as e:
                                        logging.error(f"Background finish error: {str(e)}")
                                
                                # Start background thread for remaining work with app context
                                import threading
                                def finish_with_context():
                                    with app.app_context():
                                        finish_remaining()
                                
                                background_thread = threading.Thread(target=finish_with_context)
                                background_thread.daemon = True
                                background_thread.start()
                                break
                                
                            except Exception as e:
                                logging.error(f"Error in generation: {str(e)}")
                                continue
            
            # Check if we have cached questions first, then generate if needed
            questions = content_session.get_questions(content_session.difficulty_level)
            
            # Also try to load directly from file storage for TempSession
            if not questions and hasattr(content_session, 'id'):
                questions = load_content_from_file(content_session.id, 'quiz_questions')
                if questions:
                    logging.info(f"Loaded {len(questions)} questions from file storage for session {session_id}")
            
            # Wait a moment for background generation and try again
            if not questions:
                import time
                time.sleep(0.5)  # Brief wait for background thread
                questions = load_content_from_file(session_id, 'quiz_questions')
                if questions:
                    logging.info(f"Loaded {len(questions)} questions after brief wait for session {session_id}")
            
            if not questions:
                # Skip AI generation to prevent memory crashes, use existing cached if available from other difficulties
                logging.info(f"No questions for {content_session.difficulty_level}, checking other cached difficulties")
                
                # Try to get questions from any cached difficulty as fallback
                cache = content_session.get_quiz_cache()
                if cache:
                    # Use questions from first available difficulty
                    for diff, cached_questions in cache.items():
                        if cached_questions:
                            questions = cached_questions
                            logging.info(f"Using {len(questions)} questions from {diff} difficulty as fallback")
                            break
                
                if not questions:
                    questions = []
                    logging.warning(f"No questions available for session {session_id}")
            else:
                logging.info(f"Using cached {len(questions)} questions for {content_session.difficulty_level}")
            
            learning_content = content_session.get_learning_content()
            
            # Also try to load learning content directly from file storage  
            if not learning_content and hasattr(content_session, 'id'):
                learning_content = load_content_from_file(content_session.id, 'learning_content')
                if learning_content:
                    logging.info(f"Loaded learning content from file storage for session {session_id}")
            
            # Process learning content for proper markdown rendering
            if learning_content and learning_content.get('content'):
                from markdown_processor import process_markdown_content
                learning_content['content'] = process_markdown_content(learning_content['content'])
            
        else:
            # Fallback to old QuizSession for existing quizzes
            quiz_session = QuizSession.query.get_or_404(session_id)
            questions = quiz_session.get_questions()
            
            # QuizSession is now central - generate learning content if needed
            if not quiz_session.learning_generated:
                logging.info(f"QuizSession {session_id} central system - generating learning content for: {quiz_session.youtube_url}")
                learning_gen = get_learning_generator()
                learning_data = learning_gen.generate_learning_content(quiz_session.youtube_url)
                
                if learning_data:
                    # Process the markdown content for proper display
                    from markdown_processor import process_markdown_content
                    if 'content' in learning_data:
                        learning_data['content'] = process_markdown_content(learning_data['content'])
                        logging.info(f"Learning content structure: {list(learning_data.keys())}")
                        logging.info(f"Content length: {len(learning_data['content']) if learning_data['content'] else 0}")
                    
                    # Store directly in QuizSession (central system)
                    quiz_session.set_learning_content(learning_data)
                    db.session.commit()
                    logging.info(f"Learning content stored in central QuizSession {session_id}")
            
            # Get learning content from central QuizSession
            learning_content = quiz_session.get_learning_content()
            logging.info(f"Using QuizSession {session_id} as central source for both quiz and learning")
        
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
        
        # Final debug check before rendering
        logging.info(f"RENDER DEBUG: Passing {len(questions) if questions else 0} questions to template")
        if questions:
            logging.info(f"RENDER DEBUG: First question preview: {questions[0].get('question', 'No question field')[:50]}...")
            logging.info(f"RENDER DEBUG: Questions type: {type(questions)}")
            logging.info(f"RENDER DEBUG: First question full: {questions[0]}")
        else:
            logging.error(f"RENDER DEBUG: Questions is empty or None!")
        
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
    session = QuizSession.query.get_or_404(session_id)
    return render_template('loading_simple.html', session=session, content_type='quiz')

@app.route('/loading/learning/<int:session_id>')
def loading_learning(session_id):
    """Show loading screen while generating learning content"""
    session = ContentSession.query.get_or_404(session_id)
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

@app.route('/check-status/learning/<int:session_id>')
def check_learning_status(session_id):
    """Check if learning generation is complete, generate if needed"""
    try:
        content_session = None
        
        # Try to get session from database first
        try:
            content_session = ContentSession.query.get(session_id)
        except Exception as e:
            logging.warning(f"Database unavailable for learning status check: {e}")
        
        # If no database session, check if we have file-based content
        if not content_session:
            # Check if we have stored content for this session
            learning_content = load_content_from_file(session_id, 'learning_content')
            if learning_content:
                # Create a temp session to return content
                class StatusTempSession:
                    def __init__(self):
                        self.id = session_id
                        self.learning_generated = True
                        
                content_session = StatusTempSession()
            else:
                # Get URL from request parameters or return error
                youtube_url = request.args.get('url')
                if not youtube_url:
                    return jsonify({'complete': False, 'error': True, 'message': 'No session or URL available'})
                
                # Create temp session for content generation
                class StatusTempSession:
                    def __init__(self):
                        self.id = session_id
                        self.youtube_url = youtube_url
                        self.learning_generated = False
                        
                    def set_learning_content(self, content):
                        store_content_to_file(self.id, 'learning_content', content)
                        self.learning_generated = True
                        
                content_session = StatusTempSession()
        
        if content_session.learning_generated:
            return jsonify({
                'complete': True,
                'generating': False,
                'redirect_url': url_for('quiz', session_id=session_id) + '?mode=learn'
            })
        else:
            # Check if currently generating
            is_generating = hasattr(content_session, '_learning_generating') and getattr(content_session, '_learning_generating', False)
            
            if is_generating:
                return jsonify({
                    'complete': False,
                    'generating': True,
                    'message': 'Learning content is being generated'
                })
            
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
                    
                    # Try to commit to database if available
                    try:
                        if hasattr(content_session, '__table__'):  # Check if it's a database model
                            db.session.commit()
                    except Exception as e:
                        logging.warning(f"Database commit failed, content stored to file: {e}")
                    
                    return jsonify({
                        'complete': True,
                        'redirect_url': url_for('quiz', session_id=session_id) + '?mode=learn'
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
    """Process YouTube URL using central QuizSession system"""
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
        
        # Create central QuizSession with unique ID that drives both quiz and learning
        quiz_session = QuizSession()
        quiz_session.id = get_next_unified_session_id()
        quiz_session.youtube_url = youtube_url
        quiz_session.video_title = video_info.get('title', 'Unknown')
        quiz_session.processing_mode = 'enhanced_direct'
        quiz_session.difficulty_level = difficulty_level
        quiz_session.learning_generated = False
        db.session.add(quiz_session)
        db.session.commit()
        
        # Redirect to unified quiz interface with learning mode
        return redirect(url_for('quiz', session_id=quiz_session.id) + '?mode=learn')
        
    except Exception as e:
        logging.error(f"Error in generate_learning: {str(e)}")
        flash('An error occurred while generating learning content', 'error')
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
        
        # Check if currently generating
        is_generating = False
        if content_session and hasattr(content_session, '_quiz_generating'):
            is_generating = getattr(content_session, '_quiz_generating', False)
        
        return jsonify({
            'available': has_cache,
            'generating': is_generating,
            'difficulty': difficulty,
            'session_id': session_id
        })
    except Exception as e:
        logging.error(f"Error checking quiz cache status: {str(e)}")
        return jsonify({'error': 'Failed to check cache status', 'has_cache': False}), 500

@app.route('/api/generate/<int:session_id>/<difficulty>', methods=['POST'])
@app.route('/api/generate-quiz/<int:session_id>/<difficulty>', methods=['POST'])
def api_generate_quiz(session_id, difficulty):
    """Generate fresh quiz questions for specified difficulty via AJAX"""
    try:
        # Check both ContentSession and QuizSession for compatibility
        content_session = ContentSession.query.get(session_id)
        
        if content_session:
            # Check if questions already exist for this difficulty
            if content_session.has_quiz_for_difficulty(difficulty.lower()):
                content_session.difficulty_level = difficulty.lower()
                db.session.commit()
                return jsonify({'success': True, 'message': 'Quiz already available'})
            
            # Generate questions only if they don't exist
            try:
                # Check demo video cache first
                from demo_video_cache import DemoVideoCache
                demo_cache = DemoVideoCache()
                
                if demo_cache.is_demo_video(content_session.youtube_url):
                    cached_quiz = demo_cache.get_cached_quiz(difficulty.lower())
                    if cached_quiz:
                        logging.info(f"DEMO CACHE HIT: Using cached {difficulty} quiz ({len(cached_quiz)} questions)")
                        content_session.set_questions(cached_quiz, difficulty.lower())
                        content_session.difficulty_level = difficulty.lower()
                        db.session.commit()
                        return jsonify({'success': True, 'message': 'Quiz loaded instantly from cache'})
                
                logging.info(f"Generating quiz for session {session_id}, difficulty: {difficulty}")
                quiz_gen = get_quiz_generator()
                questions = quiz_gen.generate_enhanced_direct(content_session.youtube_url, difficulty.lower())
                
                if questions:
                    content_session.set_questions(questions, difficulty.lower())
                    content_session.difficulty_level = difficulty.lower()
                    
                    # Also store to file as backup when database is unavailable
                    store_content_to_file(session_id, 'quiz_questions', questions)
                    
                    try:
                        db.session.commit()
                    except Exception as e:
                        logging.warning(f"Database commit failed, using file storage: {e}")
                    
                    # Cache quiz if this is the demo video
                    if demo_cache.is_demo_video(content_session.youtube_url):
                        demo_cache.cache_quiz(difficulty.lower(), questions)
                        logging.info(f"DEMO VIDEO: Cached {difficulty} quiz for future use")
                    
                    return jsonify({'success': True, 'message': 'Quiz generated successfully'})
                else:
                    logging.warning(f"Quiz generation returned empty result for difficulty {difficulty}")
                    return jsonify({
                        'error': 'Quiz generation temporarily unavailable',
                        'retry': True,
                        'message': 'Our AI service is currently busy. Please try again in a moment.'
                    }), 503
            except Exception as e:
                error_type = type(e).__name__
                logging.error(f"Error generating quiz ({error_type}): {str(e)}")
                
                # Provide different error messages based on error type
                if 'timeout' in str(e).lower() or 'deadline' in str(e).lower():
                    error_msg = 'Request timed out. Please try again.'
                elif 'quota' in str(e).lower() or 'rate' in str(e).lower():
                    error_msg = 'AI service is busy. Please wait a moment and try again.'
                elif 'memory' in str(e).lower() or 'resource' in str(e).lower():
                    error_msg = 'Server is processing other requests. Please try again shortly.'
                else:
                    error_msg = 'Quiz generation temporarily unavailable. Please try again.'
                
                return jsonify({
                    'error': error_msg,
                    'retry': True,
                    'error_type': error_type
                }), 503
        else:
            # Handle legacy QuizSession
            quiz_session = QuizSession.query.get(session_id)
            if not quiz_session:
                return jsonify({'error': 'Session not found'}), 404
            
            # Generate fresh quiz for legacy sessions
            logging.info(f"Generating fresh quiz for legacy session {session_id}, difficulty: {difficulty}")
            quiz_gen = get_quiz_generator()
            questions = quiz_gen.generate_enhanced_direct(quiz_session.youtube_url, difficulty.lower())
            
            if questions:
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
    """Get fresh quiz questions for specified difficulty via AJAX"""
    try:
        # Check both ContentSession and QuizSession for compatibility
        content_session = ContentSession.query.get(session_id)
        
        if content_session:
            # Use cached questions if available, otherwise return empty
            questions = content_session.get_questions(difficulty.lower())
            
            if not questions:
                logging.info(f"No cached questions found for session {session_id}, difficulty: {difficulty}")
                questions = []
                
            return jsonify({
                'questions': questions,
                'difficulty': difficulty.lower(),
                'session_id': session_id
            })
        else:
            # Handle legacy QuizSession with fresh generation
            quiz_session = QuizSession.query.get(session_id)
            if not quiz_session:
                return jsonify({'error': 'Session not found'}), 404
            
            logging.info(f"Generating fresh quiz content for legacy session {session_id}, difficulty: {difficulty}")
            quiz_gen = get_quiz_generator()
            questions = quiz_gen.generate_enhanced_direct(quiz_session.youtube_url, difficulty.lower())
            
            if not questions:
                questions = []
                logging.warning(f"Failed to generate questions for legacy session {session_id}")
                
            return jsonify({
                'questions': questions,
                'difficulty': difficulty.lower(),
                'session_id': session_id
            })
            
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

@app.route('/proxy-debug')
def proxy_debug():
    """Debug endpoint to check proxy configuration in production"""
    import os
    from youtube_processor import YouTubeProcessor
    
    # Get environment info
    deployment_env = os.environ.get('REPLIT_DEPLOYMENT')
    proxy_username = os.environ.get('WEBSHARE_PROXY_USERNAME')
    proxy_password = os.environ.get('WEBSHARE_PROXY_PASSWORD')
    
    # Get all Replit environment variables
    all_env_vars = dict(os.environ)
    replit_vars = {k: v for k, v in all_env_vars.items() if 'REPLIT' in k.upper()}
    
    # Test proxy initialization
    processor = YouTubeProcessor()
    
    # Test transcript fetch with detailed error capture
    test_url = "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
    transcript_result = None
    error_details = None
    
    try:
        transcript_result = processor.get_transcript(test_url)
    except Exception as e:
        error_details = {
            'error_type': type(e).__name__,
            'error_message': str(e),
            'error_repr': repr(e)
        }
    
    # Test direct proxy credentials format using p.webshare.io
    proxy_test_info = None
    if proxy_username and proxy_password:
        try:
            proxy_url = f"http://{proxy_username}:{proxy_password}@p.webshare.io:80"
            proxy_dict = {'http': proxy_url, 'https': proxy_url}
            proxy_test_info = {
                'proxy_creation_success': True,
                'proxy_endpoint': 'p.webshare.io:80',
                'proxy_url_format': f"http://{proxy_username}:***@p.webshare.io:80"
            }
        except Exception as proxy_error:
            proxy_test_info = {
                'proxy_creation_success': False,
                'proxy_error': str(proxy_error)
            }
    
    debug_info = {
        'environment': {
            'REPLIT_DEPLOYMENT': deployment_env,
            'PROXY_USERNAME': proxy_username,
            'PROXY_PASSWORD': '***set***' if proxy_password else 'NOT_SET',
            'username_full': proxy_username,
            'password_first_3_chars': proxy_password[:3] + '***' if proxy_password else 'NOT_SET',
            'password_length': len(proxy_password) if proxy_password else 0,
            'replit_vars': list(replit_vars.keys())
        },
        'proxy_config': {
            'proxy_initialized': bool(processor.proxy_config),
            'proxy_config_type': str(type(processor.proxy_config)) if processor.proxy_config else None,
            'proxy_test': proxy_test_info
        },
        'transcript_test': {
            'test_url': test_url,
            'transcript_success': bool(transcript_result),
            'transcript_length': len(transcript_result) if transcript_result else 0,
            'error_details': error_details
        }
    }
    
    return f"<pre>{str(debug_info)}</pre>"

# Catch-all route for any invalid URLs
@app.route('/<path:path>')
def catch_all(path):
    """Redirect any unmatched URL to home page"""
    return redirect(url_for('index'))
