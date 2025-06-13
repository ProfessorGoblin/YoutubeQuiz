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
        
        # Define difficulty-specific requirements
        difficulty_specs = {
            'Easy': {
                'cognitive_level': 'Remember and Understand',
                'question_types': 'Basic comprehension, vocabulary, simple concepts',
                'time_range': 'Cover entire video timeline with focus on main points',
                'complexity': 'Straightforward questions about directly stated information'
            },
            'Medium': {
                'cognitive_level': 'Apply and Analyze', 
                'question_types': 'Connections between concepts, cause-effect relationships, comparisons',
                'time_range': 'Detailed coverage including examples and supporting details',
                'complexity': 'Questions requiring inference and understanding of relationships'
            },
            'Hard': {
                'cognitive_level': 'Evaluate and Create',
                'question_types': 'Critical analysis, problem-solving, real-world applications',
                'time_range': 'Comprehensive coverage including nuanced details and implications',
                'complexity': 'Multi-step reasoning, evaluation of evidence, synthesis of ideas'
            },
            'Advanced': {
                'cognitive_level': 'Expert-level Analysis and Synthesis',
                'question_types': 'Professional scenarios, research applications, theoretical frameworks',
                'time_range': 'Complete video analysis including subtleties and expert insights',
                'complexity': 'Graduate-level thinking, interdisciplinary connections, innovation'
            }
        }
        
        current_spec = difficulty_specs.get(difficulty, difficulty_specs['Medium'])
        
        prompt = f"""
        You are an expert educational content creator. Analyze this entire YouTube video comprehensively and create {self._get_question_count(difficulty)} authentic, high-quality quiz questions.

        DIFFICULTY: {difficulty} Level
        - Cognitive Level: {current_spec['cognitive_level']}
        - Question Types: {current_spec['question_types']}
        - Coverage: {current_spec['time_range']}
        - Complexity: {current_spec['complexity']}

        COMPREHENSIVE VIDEO ANALYSIS REQUIREMENTS:
        1. Watch the ENTIRE video from beginning to end
        2. Extract content from ALL major segments and time periods
        3. Identify every key concept, example, demonstration, and detail mentioned
        4. Note specific facts, figures, names, processes, and terminology used
        5. Capture the speaker's main arguments, evidence, and conclusions
        6. Record any visual elements, diagrams, or demonstrations shown

        AUTHENTIC QUESTION CREATION:
        - Base questions on ACTUAL content from the video (not generic concepts)
        - Reference specific examples, quotes, or demonstrations from the video
        - Use exact terminology and vocabulary from the video
        - Include questions about visual elements shown in the video
        - Cover content from beginning, middle, and end of the video
        - Test understanding of the speaker's specific points and arguments

        EXPERT KNOWLEDGE INTEGRATION (40% of questions):
        - Connect video content to established academic theories and frameworks
        - Reference current research and best practices in the field
        - Include industry standards and professional applications
        - Add historical context and evolution of concepts
        - Provide interdisciplinary connections where relevant

        QUESTION DISTRIBUTION:
        - Video-specific content (actual content from this video): 35%
        - Expert knowledge integration: 40%
        - Critical thinking and application: 25%

        QUALITY STANDARDS:
        - Each question must be answerable ONLY by someone who watched this specific video
        - Avoid generic questions that could apply to any video on the topic
        - Include specific details, examples, or quotes from the video
        - Ensure distractors are plausible but clearly incorrect
        - Write comprehensive explanations that teach beyond the correct answer

        Return ONLY valid JSON in this exact format:
        {{
            "questions": [
                {{
                    "question": "Specific question based on actual video content with exact details",
                    "options": {{
                        "A": "Option A text",
                        "B": "Option B text",
                        "C": "Option C text", 
                        "D": "Option D text"
                    }},
                    "correct_answer": "A",
                    "explanation": "Detailed explanation connecting video content to broader knowledge and real-world applications",
                    "question_type": "video_content|expert_knowledge|critical_thinking",
                    "expert_context": "Academic domain or framework referenced"
                }}
            ]
        }}
        """
        
        return self._generate_quiz_with_video(prompt, youtube_url)
    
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
