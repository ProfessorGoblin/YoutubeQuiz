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
        self.model = genai.GenerativeModel('gemini-2.0-flash')
        self.client = genai.GenerativeModel('gemini-2.0-flash')
    
    def generate_from_video_direct(self, youtube_url: str, difficulty: str) -> Optional[List[Dict]]:
        """Generate quiz directly from video analysis using Gemini 2.0 with YouTube URL support"""
        
        difficulty_specs = {
            'Easy': 'Basic comprehension and recall of main points',
            'Medium': 'Understanding relationships and applying concepts',
            'Hard': 'Analysis, evaluation, and synthesis of ideas',
            'Advanced': 'Expert-level critical thinking and real-world application'
        }
        
        prompt = f"""
        Analyze this entire YouTube video comprehensively and create {self._get_question_count(difficulty)} authentic quiz questions at {difficulty} level.

        DIFFICULTY: {difficulty} - {difficulty_specs.get(difficulty, 'Moderate comprehension')}

        COMPREHENSIVE ANALYSIS REQUIREMENTS:
        1. Watch the COMPLETE video from start to finish
        2. Extract specific details, examples, and demonstrations shown
        3. Note exact terminology, names, figures, and processes mentioned
        4. Identify visual elements, diagrams, and on-screen content
        5. Capture the speaker's specific arguments and evidence
        6. Cover content from beginning, middle, and end segments

        AUTHENTIC QUESTION STANDARDS:
        - Base every question on ACTUAL content from this specific video
        - Reference exact examples, quotes, or demonstrations shown
        - Use precise terminology and vocabulary from the video
        - Include questions about visual elements and demonstrations
        - Ensure questions can only be answered by watching this video
        - Avoid generic questions that could apply to any similar video

        Return ONLY valid JSON:
        {{
            "questions": [
                {{
                    "question": "Specific question with exact details from the video",
                    "options": {{
                        "A": "Option A text",
                        "B": "Option B text", 
                        "C": "Option C text",
                        "D": "Option D text"
                    }},
                    "correct_answer": "A",
                    "explanation": "Detailed explanation connecting to broader concepts and applications"
                }}
            ]
        }}
        """
        
        return self._generate_quiz_with_video(prompt, youtube_url)
    
    def generate_from_transcript(self, transcript: str, difficulty: str) -> Optional[List[Dict]]:
        """Generate quiz from video transcript with expert knowledge integration"""
        
        # Define difficulty-specific requirements
        difficulty_specs = {
            'Easy': {
                'cognitive_level': 'Remember and Understand',
                'question_types': 'Basic comprehension, vocabulary, simple concepts from transcript',
                'complexity': 'Direct questions about stated information'
            },
            'Medium': {
                'cognitive_level': 'Apply and Analyze', 
                'question_types': 'Connections between concepts, cause-effect relationships',
                'complexity': 'Questions requiring inference and understanding of relationships'
            },
            'Hard': {
                'cognitive_level': 'Evaluate and Create',
                'question_types': 'Critical analysis, problem-solving, real-world applications',
                'complexity': 'Multi-step reasoning, evaluation of evidence'
            },
            'Advanced': {
                'cognitive_level': 'Expert-level Analysis and Synthesis',
                'question_types': 'Professional scenarios, research applications, theoretical frameworks',
                'complexity': 'Graduate-level thinking, interdisciplinary connections'
            }
        }
        
        current_spec = difficulty_specs.get(difficulty, difficulty_specs['Medium'])
        
        prompt = f"""
        Analyze this video transcript and create {self._get_question_count(difficulty)} authentic educational quiz questions.

        TRANSCRIPT CONTENT:
        {transcript}

        DIFFICULTY: {difficulty} Level
        - Cognitive Level: {current_spec['cognitive_level']}
        - Question Types: {current_spec['question_types']}
        - Complexity: {current_spec['complexity']}

        AUTHENTIC CONTENT REQUIREMENTS:
        1. Base ALL questions on ACTUAL content from this specific transcript
        2. Reference exact quotes, terminology, and examples mentioned
        3. Use specific names, figures, processes, and concepts from the transcript
        4. Cover content from different parts of the transcript (beginning, middle, end)
        5. Test understanding of the speaker's specific arguments and evidence

        EXPERT KNOWLEDGE INTEGRATION (40% of questions):
        - Connect transcript content to established academic theories
        - Reference current research and best practices in the field
        - Include industry standards and professional applications
        - Add historical context and evolution of concepts
        - Provide interdisciplinary connections where relevant

        QUESTION DISTRIBUTION:
        - Transcript-specific content: 35%
        - Expert knowledge integration: 40%
        - Critical thinking and application: 25%

        QUALITY STANDARDS:
        - Questions must be answerable only by someone who engaged with this specific content
        - Avoid generic questions that could apply to any similar topic
        - Include specific details and terminology from the transcript
        - Ensure comprehensive explanations that extend learning

        Return ONLY valid JSON:
        {{
            "questions": [
                {{
                    "question": "Specific question based on actual transcript content",
                    "options": {{
                        "A": "Option A text",
                        "B": "Option B text", 
                        "C": "Option C text",
                        "D": "Option D text"
                    }},
                    "correct_answer": "A",
                    "explanation": "Detailed explanation connecting transcript content to broader knowledge",
                    "question_type": "transcript_content|expert_knowledge|critical_thinking",
                    "expert_context": "Academic domain or framework referenced"
                }}
            ]
        }}
        """
        
        return self._generate_quiz(prompt)
    
    def generate_enhanced_direct(self, youtube_url: str, difficulty: str) -> Optional[List[Dict]]:
        """Generate enhanced quiz with expert knowledge integration using transcript analysis"""
        
        # First, try to get the actual transcript for authentic content
        from youtube_processor import YouTubeProcessor
        processor = YouTubeProcessor()
        transcript = processor.get_transcript(youtube_url)
        
        if transcript:
            logging.info("Using transcript-based analysis for authentic content")
            return self.generate_from_transcript(transcript, difficulty)
        else:
            logging.warning("Could not extract transcript, falling back to direct video analysis")
            return self.generate_from_video_direct(youtube_url, difficulty)
    
    def _generate_quiz_with_video(self, prompt: str, youtube_url: str) -> Optional[List[Dict]]:
        """Generate quiz using Gemini API with direct YouTube video support"""
        try:
            # Use Gemini 2.0's native YouTube URL support with simple approach
            response = self.client.generate_content([youtube_url, prompt])
            
            if not response.text:
                logging.error("Empty response from Gemini API")
                return None
            
            # Parse JSON response with robust extraction
            response_text = response.text.strip()
            logging.info(f"Raw API response: {response_text[:200]}...")
            
            # Handle potential markdown code blocks and extract JSON
            if response_text.startswith('```json'):
                response_text = response_text[7:-3].strip()
            elif response_text.startswith('```'):
                # Find the first { and last } to extract JSON
                start_idx = response_text.find('{')
                end_idx = response_text.rfind('}')
                if start_idx != -1 and end_idx != -1:
                    response_text = response_text[start_idx:end_idx+1]
                else:
                    response_text = response_text[3:-3].strip()
            
            # Try to extract JSON if response contains other text
            if not response_text.startswith('{'):
                start_idx = response_text.find('{')
                end_idx = response_text.rfind('}')
                if start_idx != -1 and end_idx != -1:
                    response_text = response_text[start_idx:end_idx+1]
            
            logging.info(f"Cleaned JSON: {response_text[:200]}...")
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
            'Easy': 6,
            'Medium': 10,
            'Hard': 15,
            'Advanced': 20
        }
        return question_counts.get(difficulty, 10)
