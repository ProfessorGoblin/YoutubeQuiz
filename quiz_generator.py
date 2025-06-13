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
        Create {self._get_question_count(difficulty)} educational quiz questions based on this video content.

        VIDEO TRANSCRIPT:
        {transcript[:4000]}

        DIFFICULTY: {difficulty} Level

        REQUIREMENTS:
        1. Write natural questions without "According to the video" phrases
        2. Use specific names, concepts, and terminology from the transcript
        3. Test understanding of key points and explanations
        4. Create 4 realistic answer options with one clearly correct answer

        OUTPUT FORMAT:
        Return ONLY a valid JSON object with this exact structure:

        {{
            "questions": [
                {{
                    "question": "Clear question about the content",
                    "options": {{
                        "A": "First option",
                        "B": "Second option",
                        "C": "Third option",
                        "D": "Fourth option"
                    }},
                    "correct_answer": "A",
                    "explanation": "Brief explanation of why this answer is correct"
                }}
            ]
        }}

        Important: Return only valid JSON. No additional text before or after.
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
            
            # Parse JSON response with improved extraction
            response_text = response.text.strip()
            
            # Log raw response for debugging
            logging.info(f"Raw API response: {response_text[:500]}...")
            
            # Try multiple approaches to extract valid JSON
            quiz_data = None
            
            # Method 1: Direct JSON parsing
            try:
                quiz_data = json.loads(response_text)
            except json.JSONDecodeError:
                pass
            
            # Method 2: Extract from markdown code blocks
            if not quiz_data:
                json_text = self._extract_json_from_response(response_text)
                if json_text:
                    try:
                        quiz_data = json.loads(json_text)
                    except json.JSONDecodeError:
                        pass
            
            # Method 3: Clean and fix common JSON issues
            if not quiz_data:
                cleaned_text = self._clean_json_response(response_text)
                if cleaned_text:
                    try:
                        quiz_data = json.loads(cleaned_text)
                    except json.JSONDecodeError:
                        pass
            
            # Method 4: Fallback - create questions from structured text
            if not quiz_data:
                logging.warning("JSON parsing failed, attempting text extraction")
                questions = self._extract_questions_from_text(response_text)
                if questions:
                    return questions
                else:
                    logging.error("Failed to extract questions from response")
                    return None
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
    
    def _extract_json_from_response(self, response_text: str) -> Optional[str]:
        """Extract JSON from API response, handling various formats"""
        import re
        
        # Remove markdown code blocks
        if '```json' in response_text:
            match = re.search(r'```json\s*(.*?)\s*```', response_text, re.DOTALL)
            if match:
                return match.group(1).strip()
        elif '```' in response_text:
            match = re.search(r'```\s*(.*?)\s*```', response_text, re.DOTALL)
            if match:
                return match.group(1).strip()
        
        # Look for JSON object starting with {
        start_idx = response_text.find('{')
        if start_idx == -1:
            return None
            
        # Find the matching closing brace
        brace_count = 0
        for i, char in enumerate(response_text[start_idx:], start_idx):
            if char == '{':
                brace_count += 1
            elif char == '}':
                brace_count -= 1
                if brace_count == 0:
                    return response_text[start_idx:i+1]
        
        return None
    
    def _clean_json_response(self, response_text: str) -> Optional[str]:
        """Clean and fix common JSON formatting issues"""
        import re
        
        # Extract JSON from markdown if present
        if '```json' in response_text:
            match = re.search(r'```json\s*(.*?)\s*```', response_text, re.DOTALL)
            if match:
                response_text = match.group(1).strip()
        elif '```' in response_text:
            match = re.search(r'```\s*(.*?)\s*```', response_text, re.DOTALL)
            if match:
                response_text = match.group(1).strip()
        
        # Find JSON object boundaries
        start_idx = response_text.find('{')
        if start_idx == -1:
            return None
        
        # Find the last closing brace
        end_idx = response_text.rfind('}')
        if end_idx == -1 or end_idx <= start_idx:
            return None
            
        json_text = response_text[start_idx:end_idx+1]
        
        # Fix common JSON issues
        # Remove trailing commas before closing braces/brackets
        json_text = re.sub(r',(\s*[}\]])', r'\1', json_text)
        
        # Fix unescaped quotes in strings
        json_text = re.sub(r'(?<!\\)"(?=\w)', r'\\"', json_text)
        
        # Remove any text after the final closing brace
        brace_count = 0
        final_pos = len(json_text)
        for i, char in enumerate(json_text):
            if char == '{':
                brace_count += 1
            elif char == '}':
                brace_count -= 1
                if brace_count == 0:
                    final_pos = i + 1
                    break
        
        return json_text[:final_pos] if final_pos < len(json_text) else json_text
    
    def _extract_questions_from_text(self, response_text: str) -> Optional[List[Dict]]:
        """Extract questions from malformed response text as fallback"""
        import re
        
        # This is a fallback method - we'll try to parse question-like patterns
        # Look for question patterns in the text
        question_pattern = r'"question":\s*"([^"]+)"'
        option_a_pattern = r'"A":\s*"([^"]+)"'
        option_b_pattern = r'"B":\s*"([^"]+)"'
        option_c_pattern = r'"C":\s*"([^"]+)"'
        option_d_pattern = r'"D":\s*"([^"]+)"'
        answer_pattern = r'"correct_answer":\s*"([^"]+)"'
        explanation_pattern = r'"explanation":\s*"([^"]+)"'
        
        questions = re.findall(question_pattern, response_text)
        options_a = re.findall(option_a_pattern, response_text)
        options_b = re.findall(option_b_pattern, response_text)
        options_c = re.findall(option_c_pattern, response_text)
        options_d = re.findall(option_d_pattern, response_text)
        answers = re.findall(answer_pattern, response_text)
        explanations = re.findall(explanation_pattern, response_text)
        
        # Ensure we have matching counts
        min_count = min(len(questions), len(options_a), len(options_b), 
                       len(options_c), len(options_d), len(answers), len(explanations))
        
        if min_count == 0:
            return None
            
        extracted_questions = []
        for i in range(min_count):
            extracted_questions.append({
                "question": questions[i],
                "options": {
                    "A": options_a[i],
                    "B": options_b[i],
                    "C": options_c[i],
                    "D": options_d[i]
                },
                "correct_answer": answers[i],
                "explanation": explanations[i]
            })
        
        return extracted_questions if extracted_questions else None
    
    def _get_question_count(self, difficulty: str) -> int:
        """Get number of questions based on difficulty"""
        question_counts = {
            'Easy': 6,
            'Medium': 10,
            'Hard': 15,
            'Advanced': 20
        }
        return question_counts.get(difficulty, 10)
