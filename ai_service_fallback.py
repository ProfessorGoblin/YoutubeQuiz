"""
Fallback AI service that provides error handling when Google Generative AI is unavailable
"""
import logging
import requests
import os
from typing import Optional, Dict, List

class AIServiceFallback:
    """Fallback AI service for when Google Generative AI is unavailable"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        
    def generate_quiz_questions(self, content: str, difficulty: str) -> Optional[List[Dict]]:
        """Generate quiz questions using fallback method"""
        self.logger.error("AI service unavailable - quiz generation disabled")
        return None
        
    def generate_learning_content(self, content: str) -> Optional[Dict]:
        """Generate learning content using fallback method"""
        self.logger.error("AI service unavailable - learning content generation disabled")
        return None
        
    def test_connection(self) -> bool:
        """Test if AI service is available"""
        return False