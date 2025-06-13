import os
import google.generativeai as genai
from google.generativeai import types
import json
import logging
from typing import List, Dict, Optional

class QuizGenerator:
    def __init__(self):
        """Initialize QuizGenerator with Gemini API"""
        api_key = os.getenv("GEMINI_API_KEY", "your-gemini-api-key")
        genai.configure(api_key=api_key)
        self.model = genai.GenerativeModel('gemini-2.0-flash')
        self.client = genai.GenerativeModel('gemini-2.0-flash')
    
    def generate_from_video_direct(self, youtube_url: str, difficulty: str) -> Optional[List[Dict]]:
        """Generate quiz directly from video analysis using Gemini 2.0 with YouTube URL support"""
        prompt = f"""
        Analyze this YouTube video thoroughly and create a comprehensive educational quiz.
        
        Difficulty Level: {difficulty}
        
        Instructions:
        1. Watch and analyze the video content in detail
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
        
        return self._generate_quiz_with_video(prompt, youtube_url)
    
    def generate_from_transcript(self, transcript: str, difficulty: str) -> Optional[List[Dict]]:
        """Generate quiz from video transcript with expert knowledge integration"""
        prompt = f"""
        Based on the following video transcript, create a COMPREHENSIVE EDUCATIONAL ASSESSMENT that combines transcript content with authoritative expert knowledge.
        
        Transcript:
        {transcript}
        
        Difficulty Level: {difficulty}
        
        EXPERT KNOWLEDGE INTEGRATION APPROACH:
        
        STEP 1: Transcript Analysis
        - Extract all key concepts, topics, and subject matter from the transcript
        - Identify the academic/professional domain(s) covered
        - Note specific examples, case studies, or demonstrations mentioned
        
        STEP 2: Expert Knowledge Enhancement
        - Draw upon established academic literature and expert sources in the field
        - Include foundational theories, principles, and frameworks related to the transcript topics
        - Reference current research, best practices, and industry standards
        - Add context from related disciplines and interdisciplinary connections
        - Include historical context and evolution of concepts where relevant
        
        STEP 3: Educational Depth Integration
        - Create questions that require synthesis of transcript content with broader expert knowledge
        - Test understanding of underlying principles beyond what's explicitly mentioned
        - Include real-world applications and professional scenarios
        - Challenge learners to make connections between concepts
        - Assess critical thinking and analytical reasoning
        
        QUESTION DISTRIBUTION for {self._get_question_count(difficulty)} questions:
        - Transcript-specific content: 35%
        - Expert knowledge integration: 40%
        - Critical thinking & application: 25%
        
        ENHANCED EXPLANATION REQUIREMENTS:
        - Connect transcript content to broader theoretical frameworks
        - Reference authoritative sources and expert perspectives
        - Explain the "why" behind concepts, not just the "what"
        - Provide context for real-world application
        - Suggest additional learning resources when relevant
        - Include interdisciplinary connections where applicable
        
        Given the transcript content, generate a comprehensive set of quiz questions that thoroughly test the key concepts, technical details, and understanding of the content.

        Cover all major topics and concepts discussed—not just facts, but also applications, implications, and deeper reasoning.

        Create questions at the specified difficulty level that integrate expert knowledge from the field.

        For each question, provide four answer options (A–D) and indicate the correct answer.

        Questions should test true understanding—require the user to apply, analyze, or synthesize concepts from the transcript combined with expert knowledge where possible. Add relevant technical context and expert insights to increase educational depth.
        
        Return the quiz in this JSON format:
        {{
            "questions": [
                {{
                    "question": "Question text here that integrates transcript content with expert knowledge",
                    "options": {{
                        "A": "Option A text",
                        "B": "Option B text", 
                        "C": "Option C text",
                        "D": "Option D text"
                    }},
                    "correct_answer": "A",
                    "explanation": "Comprehensive explanation that connects transcript content to expert knowledge, theoretical frameworks, real-world applications, and additional learning context",
                    "question_type": "transcript_content|expert_knowledge|critical_thinking",
                    "expert_context": "Brief note on the expert knowledge domain or framework referenced"
                }}
            ]
        }}
        """
        
        return self._generate_quiz(prompt)
    
    def generate_enhanced_direct(self, youtube_url: str, difficulty: str) -> Optional[List[Dict]]:
        """Generate enhanced quiz with expert knowledge integration using direct video analysis"""
        prompt = f"""
        Analyze this YouTube video thoroughly and create a COMPREHENSIVE EDUCATIONAL ASSESSMENT that combines video content with authoritative expert knowledge.
        
        Difficulty Level: {difficulty}
        
        COMPREHENSIVE KNOWLEDGE INTEGRATION APPROACH:
        
        STEP 1: Video Content Analysis
        - Extract all key concepts, topics, and subject matter from the video
        - Identify the academic/professional domain(s) covered
        - Note specific examples, case studies, or demonstrations shown
        
        STEP 2: Expert Knowledge Enhancement
        - Draw upon established academic literature and expert sources in the field
        - Include foundational theories, principles, and frameworks related to the video topics
        - Reference current research, best practices, and industry standards
        - Add context from related disciplines and interdisciplinary connections
        - Include historical context and evolution of concepts where relevant
        
        STEP 3: Educational Depth Integration
        - Create questions that require synthesis of video content with broader expert knowledge
        - Test understanding of underlying principles beyond what's explicitly shown
        - Include real-world applications and professional scenarios
        - Challenge learners to make connections between concepts
        - Assess critical thinking and analytical reasoning
        
        QUESTION DISTRIBUTION for {self._get_question_count(difficulty)} questions:
        - Video-specific content: 30%
        - Expert knowledge integration: 45%
        - Critical thinking & application: 25%
        
        ENHANCED EXPLANATION REQUIREMENTS:
        - Connect video content to broader theoretical frameworks
        - Reference authoritative sources and expert perspectives
        - Explain the "why" behind concepts, not just the "what"
        - Provide context for real-world application
        - Suggest additional learning resources when relevant
        - Include interdisciplinary connections where applicable

        Generate a comprehensive set of quiz questions that thoroughly test the key concepts, technical details, and understanding of the video's content.

        Cover all major topics and concepts discussed in the video—not just facts, but also applications, implications, and deeper reasoning.

        Create questions at the specified difficulty level that integrate expert knowledge from the field.

        For each question, provide four answer options (A–D) and indicate the correct answer.

        Questions should test true understanding—require the user to apply, analyze, or synthesize concepts from the video combined with expert knowledge where possible. Add relevant technical context and expert insights to increase educational depth.

        Return the quiz in this JSON format:
        {{
            "questions": [
                {{
                    "question": "Question text here that integrates video content with expert knowledge",
                    "options": {{
                        "A": "Option A text",
                        "B": "Option B text", 
                        "C": "Option C text",
                        "D": "Option D text"
                    }},
                    "correct_answer": "A",
                    "explanation": "Comprehensive explanation that connects video content to expert knowledge, theoretical frameworks, real-world applications, and additional learning context",
                    "question_type": "video_content|expert_knowledge|critical_thinking",
                    "expert_context": "Brief note on the expert knowledge domain or framework referenced"
                }}
            ]
        }}
        """
        
        return self._generate_quiz_with_video(prompt, youtube_url)
    
    def _generate_quiz_with_video(self, prompt: str, youtube_url: str) -> Optional[List[Dict]]:
        """Generate quiz using Gemini API with direct YouTube video support"""
        try:
            # Use Gemini 2.0's native YouTube URL support
            content = types.Content(
                parts=[
                    types.Part(
                        file_data=types.FileData(file_uri=youtube_url)
                    ),
                    types.Part(text=prompt)
                ]
            )
            
            response = self.client.generate_content(content)
            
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
            logging.error(f"Error generating quiz with video: {str(e)}")
            return None
    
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
        
        # Optional fields - validate if present but don't require them
        if 'question_type' in question:
            valid_types = ['video_content', 'transcript_content', 'expert_knowledge', 'critical_thinking']
            if question.get('question_type') not in valid_types:
                logging.warning(f"Invalid question_type: {question.get('question_type')}")
        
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
