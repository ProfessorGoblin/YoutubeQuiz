import os
import google.generativeai as genai
import json
import logging
from typing import List, Dict, Optional

class QuizGenerator:
    def __init__(self):
        """Initialize QuizGenerator with Gemini API"""
        api_key = os.getenv("GEMINI_API_KEY", "your-gemini-api-key")
        genai.configure(api_key=api_key)
        self.model = genai.GenerativeModel('gemini-pro')
    
    def generate_from_video_direct(self, youtube_url: str, difficulty: str) -> Optional[List[Dict]]:
        """Generate quiz directly from video analysis"""
        prompt = f"""
        Analyze the YouTube video at {youtube_url} and create a comprehensive educational quiz.
        
        Difficulty Level: {difficulty}
        
        Instructions:
        1. Watch/analyze the video content thoroughly
        2. Create {self._get_question_count(difficulty)} multiple-choice questions
        3. Each question should have 4 options (A, B, C, D)
        4. Include educational explanations for correct answers
        5. Questions should test understanding, not just memory
        6. Cover key concepts and learning objectives from the video
        
        Return the quiz in this JSON format:
        {{
            "questions": [
                {{
                    "question": "Question text here",
                    "options": {{
                        "A": "Option A text",
                        "B": "Option B text", 
                        "C": "Option C text",
                        "D": "Option D text"
                    }},
                    "correct_answer": "A",
                    "explanation": "Detailed explanation of why this answer is correct and what concept it tests"
                }}
            ]
        }}
        """
        
        return self._generate_quiz(prompt)
    
    def generate_from_transcript(self, transcript: str, difficulty: str) -> Optional[List[Dict]]:
        """Generate quiz from video transcript"""
        prompt = f"""
        Based on the following video transcript, create a comprehensive educational quiz.
        
        Transcript:
        {transcript}
        
        Difficulty Level: {difficulty}
        
        Instructions:
        1. Analyze the transcript content thoroughly
        2. Create {self._get_question_count(difficulty)} multiple-choice questions
        3. Each question should have 4 options (A, B, C, D)
        4. Include educational explanations for correct answers
        5. Questions should test comprehension and application, not just recall
        6. Cover main topics and key learning points from the content
        
        Return the quiz in this JSON format:
        {{
            "questions": [
                {{
                    "question": "Question text here",
                    "options": {{
                        "A": "Option A text",
                        "B": "Option B text", 
                        "C": "Option C text",
                        "D": "Option D text"
                    }},
                    "correct_answer": "A",
                    "explanation": "Detailed explanation of why this answer is correct and what concept it tests"
                }}
            ]
        }}
        """
        
        return self._generate_quiz(prompt)
    
    def generate_enhanced_direct(self, youtube_url: str, difficulty: str) -> Optional[List[Dict]]:
        """Generate enhanced quiz with expert knowledge integration"""
        prompt = f"""
        Analyze the YouTube video at {youtube_url} and create an ENHANCED educational quiz that combines video content with expert knowledge.
        
        Difficulty Level: {difficulty}
        
        ENHANCED PROCESSING INSTRUCTIONS:
        1. First, thoroughly analyze the video content to identify key topics and concepts
        2. Then, supplement the video content with authoritative expert knowledge from relevant fields
        3. Create questions that test both video-specific content AND broader expert knowledge on the topics
        4. Include questions that go beyond what's shown in the video to test deeper understanding
        5. Reference additional expert sources and concepts when providing explanations
        6. Ensure questions test critical thinking and application of knowledge
        
        Create {self._get_question_count(difficulty)} multiple-choice questions that include:
        - Direct video content questions (40%)
        - Enhanced expert knowledge questions (40%) 
        - Critical thinking/application questions (20%)
        
        Each question should have 4 options (A, B, C, D) and detailed explanations.
        
        Return the quiz in this JSON format:
        {{
            "questions": [
                {{
                    "question": "Question text here",
                    "options": {{
                        "A": "Option A text",
                        "B": "Option B text", 
                        "C": "Option C text",
                        "D": "Option D text"
                    }},
                    "correct_answer": "A",
                    "explanation": "Detailed explanation including expert knowledge context and additional learning resources",
                    "question_type": "video_content|expert_knowledge|critical_thinking"
                }}
            ]
        }}
        """
        
        return self._generate_quiz(prompt)
    
    def _generate_quiz(self, prompt: str) -> Optional[List[Dict]]:
        """Generate quiz using Gemini API"""
        try:
            response = self.model.generate_content(prompt)
            
            if not response.text:
                logging.error("Empty response from Gemini API")
                return None
            
            # Parse JSON response
            response_text = response.text.strip()
            
            # Handle potential markdown code blocks
            if response_text.startswith('```json'):
                response_text = response_text[7:-3].strip()
            elif response_text.startswith('```'):
                response_text = response_text[3:-3].strip()
            
            quiz_data = json.loads(response_text)
            questions = quiz_data.get('questions', [])
            
            if not questions:
                logging.error("No questions found in response")
                return None
            
            # Validate question format
            validated_questions = []
            for q in questions:
                if self._validate_question(q):
                    validated_questions.append(q)
                else:
                    logging.warning(f"Invalid question format: {q}")
            
            return validated_questions if validated_questions else None
            
        except json.JSONDecodeError as e:
            logging.error(f"JSON parsing error: {str(e)}")
            return None
        except Exception as e:
            logging.error(f"Error generating quiz: {str(e)}")
            return None
    
    def _validate_question(self, question: Dict) -> bool:
        """Validate question format"""
        required_fields = ['question', 'options', 'correct_answer', 'explanation']
        
        if not all(field in question for field in required_fields):
            return False
        
        options = question.get('options', {})
        if not all(option in options for option in ['A', 'B', 'C', 'D']):
            return False
        
        if question.get('correct_answer') not in ['A', 'B', 'C', 'D']:
            return False
        
        return True
    
    def _get_question_count(self, difficulty: str) -> int:
        """Get number of questions based on difficulty"""
        question_counts = {
            'Easy': 5,
            'Medium': 8,
            'Hard': 10,
            'Advanced': 12
        }
        return question_counts.get(difficulty, 8)
