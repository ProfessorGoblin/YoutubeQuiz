from app import db
from datetime import datetime
import json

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
