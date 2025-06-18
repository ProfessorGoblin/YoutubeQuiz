from app import db
from datetime import datetime
import json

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
        self.learning_generated = True

class QuizSession(db.Model):
    id = db.Column(db.Integer, primary_key=True)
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
