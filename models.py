from app import db
from datetime import datetime
import json
from sqlalchemy import text

# Unified session counter to ensure all sessions use same ID sequence
class SessionCounter(db.Model):
    __tablename__ = 'session_counter'
    id = db.Column(db.Integer, primary_key=True)
    last_id = db.Column(db.Integer, default=0, nullable=False)
    
    @classmethod
    def get_next_id(cls):
        """Atomically get the next session ID across all session types"""
        try:
            # Use database-level atomic increment
            counter = cls.query.first()
            if not counter:
                # Create initial counter
                counter = cls(last_id=0)
                db.session.add(counter)
                db.session.commit()
            
            # Atomic increment
            db.session.execute(text("UPDATE session_counter SET last_id = last_id + 1"))
            db.session.commit()
            
            # Get the new value
            counter = cls.query.first()
            return counter.last_id if counter else 1
        except Exception as e:
            db.session.rollback()
            # Fallback to timestamp if counter fails
            import time
            return int(time.time() * 1000)

class ContentSession(db.Model):
    """Unified session model that stores both quiz and learning content"""
    id = db.Column(db.Integer, primary_key=True)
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
    youtube_url = db.Column(db.String(500), nullable=False)
    video_title = db.Column(db.String(200))
    processing_mode = db.Column(db.String(50), nullable=False)
    difficulty_level = db.Column(db.String(20), nullable=False)
    questions_json = db.Column(db.Text)
    
    # Learning content support - making QuizSession central
    learning_content_json = db.Column(db.Text)
    learning_generated = db.Column(db.Boolean, default=False)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def get_questions(self, difficulty=None):
        """Parse questions from JSON - difficulty parameter for compatibility"""
        if self.questions_json:
            return json.loads(self.questions_json)
        return []
    
    def set_questions(self, questions, difficulty=None):
        """Store questions as JSON - difficulty parameter for compatibility"""
        self.questions_json = json.dumps(questions)
    
    def get_learning_content(self):
        """Parse learning content from JSON"""
        if self.learning_content_json:
            try:
                return json.loads(self.learning_content_json)
            except json.JSONDecodeError:
                return {}
        return {}
    
    def set_learning_content(self, content):
        """Store learning content as JSON"""
        self.learning_content_json = json.dumps(content)
        self.learning_generated = True
    
    def has_quiz_for_difficulty(self, difficulty):
        """Check if quiz exists for specific difficulty - simplified for QuizSession"""
        return bool(self.questions_json)
    
    def get_quiz_cache(self):
        """Get quiz cache - simplified for QuizSession"""
        if self.questions_json:
            return {self.difficulty_level.lower(): json.loads(self.questions_json)}
        return {}
    
    def set_questions_for_difficulty(self, questions, difficulty):
        """Store questions for specific difficulty - QuizSession stores one difficulty at a time"""
        if difficulty.lower() == self.difficulty_level.lower():
            self.set_questions(questions)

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
