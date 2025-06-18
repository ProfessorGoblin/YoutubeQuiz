from app import db
from datetime import datetime
import json
from sqlalchemy import text

class IdReservation(db.Model):
    """Table to reserve and track the next available ID across all session types"""
    __tablename__ = 'id_reservation'
    id = db.Column(db.Integer, primary_key=True)
    next_available_id = db.Column(db.Integer, nullable=False, default=1)
    last_updated = db.Column(db.DateTime, default=datetime.utcnow)

def get_next_synchronized_id():
    """Reserve and return the next available ID that's guaranteed to be synchronized across all session types"""
    try:
        # Use atomic transaction with immediate locking to prevent any race conditions
        with db.session.begin():
            # Initialize reservation table if it doesn't exist or is empty
            reservation = IdReservation.query.first()
            if not reservation:
                # Get the absolute maximum ID from all session tables
                content_max = db.session.execute(text("SELECT COALESCE(MAX(id), 0) FROM content_session")).scalar() or 0
                quiz_max = db.session.execute(text("SELECT COALESCE(MAX(id), 0) FROM quiz_session")).scalar() or 0
                learning_max = db.session.execute(text("SELECT COALESCE(MAX(id), 0) FROM learning_session")).scalar() or 0
                
                max_existing_id = max(int(content_max), int(quiz_max), int(learning_max))
                
                # Create reservation starting from next available ID
                reservation = IdReservation()
                reservation.next_available_id = max_existing_id + 1
                db.session.add(reservation)
                db.session.flush()
            
            # Reserve the next ID atomically
            reserved_id = reservation.next_available_id
            reservation.next_available_id += 1
            reservation.last_updated = datetime.utcnow()
            
            # Force all SQLite sequences to be synchronized
            try:
                seq_exists = db.session.execute(text("SELECT name FROM sqlite_master WHERE type='table' AND name='sqlite_sequence'")).scalar()
                if seq_exists:
                    tables_to_sync = ['content_session', 'quiz_session', 'learning_session']
                    for table_name in tables_to_sync:
                        db.session.execute(text(f"INSERT OR REPLACE INTO sqlite_sequence (name, seq) VALUES ('{table_name}', {reserved_id})"))
            except Exception as seq_error:
                print(f"Sequence sync warning: {seq_error}")
            
            return reserved_id
            
    except Exception as e:
        db.session.rollback()
        print(f"Error reserving synchronized ID: {e}")
        return None

def sync_session_ids():
    """Legacy function - use get_next_synchronized_id() instead"""
    return get_next_synchronized_id()

class ContentSession(db.Model):
    """Unified session model that stores both quiz and learning content"""
    id = db.Column(db.Integer, primary_key=True)
    
    def __init__(self, **kwargs):
        # If ID not provided, get synchronized ID
        if 'id' not in kwargs:
            kwargs['id'] = get_next_synchronized_id()
        super().__init__(**kwargs)
    youtube_url = db.Column(db.String(500), nullable=False)
    video_title = db.Column(db.String(200))
    processing_mode = db.Column(db.String(50), nullable=False)
    difficulty_level = db.Column(db.String(20), nullable=False)
    
    # Quiz content - store all difficulty levels
    quiz_cache_json = db.Column(db.Text)  # Store all difficulty levels as JSON
    quiz_generated = db.Column(db.Boolean, default=False)
    
    # Learning content  
    learning_content_json = db.Column(db.Text)
    learning_generated = db.Column(db.Boolean, default=False)
    
    # Coverage tracking
    transcript_duration = db.Column(db.Float)  # Actual transcript duration in seconds
    video_duration = db.Column(db.Float)  # Full video duration in seconds
    transcript_chars = db.Column(db.Integer)  # Total transcript characters
    quiz_chars_used = db.Column(db.Integer, default=100000)  # Characters used for quiz (100000 limit)
    learning_chars_used = db.Column(db.Integer, default=100000)  # Characters used for learning (100000 limit)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def get_quiz_cache(self):
        """Get all cached quizzes for different difficulty levels"""
        if self.quiz_cache_json:
            return json.loads(self.quiz_cache_json)
        return {}
    
    def get_questions(self, difficulty=None):
        """Parse questions from cache for specific difficulty"""
        if difficulty is None:
            difficulty = self.difficulty_level
            
        # Normalize difficulty to lowercase for consistent caching
        difficulty = difficulty.lower()
        
        cache = self.get_quiz_cache()
        return cache.get(difficulty, [])
    
    def set_questions(self, questions, difficulty=None):
        """Store questions in cache for specific difficulty"""
        if difficulty is None:
            difficulty = self.difficulty_level
            
        # Normalize difficulty to lowercase for consistent caching
        difficulty = difficulty.lower()
            
        cache = self.get_quiz_cache()
        cache[difficulty] = questions
        self.quiz_cache_json = json.dumps(cache)
        self.quiz_generated = True
    
    def has_quiz_for_difficulty(self, difficulty):
        """Check if quiz exists for specific difficulty"""
        # Normalize difficulty to lowercase for consistent caching
        difficulty = difficulty.lower()
        
        cache = self.get_quiz_cache()
        has_cache = difficulty in cache and len(cache[difficulty]) > 0
        print(f"DEBUG: Checking cache for difficulty '{difficulty}': cache keys={list(cache.keys())}, has_cache={has_cache}")
        return has_cache
    
    def get_learning_content(self):
        """Parse learning content from JSON"""
        if self.learning_content_json:
            return json.loads(self.learning_content_json)
        return {}
    
    def set_learning_content(self, content):
        """Store learning content as JSON"""
        self.learning_content_json = json.dumps(content)
    
    def get_coverage_info(self):
        """Get coverage information for display"""
        if not self.transcript_chars:
            return {"status": "No coverage data available"}
        
        # Calculate coverage percentages
        quiz_coverage_percent = min(100, (self.quiz_chars_used / self.transcript_chars) * 100) if self.transcript_chars > 0 else 0
        learning_coverage_percent = min(100, (self.learning_chars_used / self.transcript_chars) * 100) if self.transcript_chars > 0 else 0
        
        # Calculate time coverage if duration is available
        time_coverage = {}
        if self.transcript_duration and self.video_duration:
            video_coverage_percent = min(100, (self.transcript_duration / self.video_duration) * 100)
            time_coverage = {
                "transcript_duration": self.transcript_duration,
                "video_duration": self.video_duration,
                "video_coverage_percent": video_coverage_percent
            }
        
        # Determine coverage status
        def get_coverage_status(chars_used, total_chars):
            if chars_used >= total_chars:
                return "Covers whole video"
            else:
                # Estimate time coverage based on character usage
                coverage_ratio = chars_used / total_chars
                estimated_minutes = int((coverage_ratio * self.transcript_duration / 60)) if self.transcript_duration else None
                if estimated_minutes:
                    return f"Covers partial video up to ~{estimated_minutes} minutes"
                else:
                    return f"Covers {coverage_ratio:.0%} of available transcript"
        
        return {
            "quiz_status": get_coverage_status(self.quiz_chars_used, self.transcript_chars),
            "learning_status": get_coverage_status(self.learning_chars_used, self.transcript_chars),
            "quiz_coverage_percent": quiz_coverage_percent,
            "learning_coverage_percent": learning_coverage_percent,
            "transcript_chars": self.transcript_chars,
            "time_coverage": time_coverage
        }

class QuizSession(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    
    def __init__(self, **kwargs):
        # If ID not provided, get synchronized ID
        if 'id' not in kwargs:
            kwargs['id'] = get_next_synchronized_id()
        super().__init__(**kwargs)
    youtube_url = db.Column(db.String(500), nullable=False)
    video_title = db.Column(db.String(200))
    processing_mode = db.Column(db.String(50), nullable=False)
    difficulty_level = db.Column(db.String(20), nullable=False)
    questions_json = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def get_questions(self):
        """Parse questions from JSON"""
        if self.questions_json:
            return json.loads(self.questions_json)
        return []
    
    def set_questions(self, questions):
        """Store questions as JSON"""
        self.questions_json = json.dumps(questions)

class QuizResult(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    session_id = db.Column(db.Integer, db.ForeignKey('quiz_session.id'), nullable=False)
    user_answers = db.Column(db.Text)  # JSON array of user answers
    score = db.Column(db.Integer, nullable=False)
    total_questions = db.Column(db.Integer, nullable=False)
    completed_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    session = db.relationship('QuizSession', backref=db.backref('results', lazy=True))
    
    def get_user_answers(self):
        """Parse user answers from JSON"""
        if self.user_answers:
            return json.loads(self.user_answers)
        return []
    
    def set_user_answers(self, answers):
        """Store user answers as JSON"""
        self.user_answers = json.dumps(answers)


class LearningSession(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    
    def __init__(self, **kwargs):
        # If ID not provided, get synchronized ID
        if 'id' not in kwargs:
            kwargs['id'] = get_next_synchronized_id()
        super().__init__(**kwargs)
    youtube_url = db.Column(db.String(500), nullable=False)
    video_title = db.Column(db.String(200))
    content_json = db.Column(db.Text)  # JSON storage for learning content
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def get_content(self):
        """Parse learning content from JSON"""
        if self.content_json:
            try:
                return json.loads(self.content_json)
            except json.JSONDecodeError:
                return {}
        return {}
    
    def set_content(self, content):
        """Store learning content as JSON"""
        self.content_json = json.dumps(content)
