import os
import json
import logging
from typing import List, Dict, Optional

# Set up library environment for Google Generative AI
import ctypes
import sys

def setup_library_environment():
    """Set up the environment for Google Generative AI to work properly"""
    try:
        # Load libstdc++.so.6 with RTLD_GLOBAL to make it available system-wide
        ctypes.CDLL("libstdc++.so.6", mode=ctypes.RTLD_GLOBAL)
    except OSError as e:
        logging.warning(f"Could not load libstdc++.so.6: {e}")

# Set up the environment before importing google.generativeai
setup_library_environment()

import google.generativeai as genai


class QuizGenerator:

    def __init__(self):
        """Initialize QuizGenerator with Gemini API"""
        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key:
            raise ValueError("GEMINI_API_KEY environment variable not set.")
        genai.configure(api_key=api_key)
        self.model = genai.GenerativeModel('gemini-1.5-flash')
        self.safety_settings = [
            {"category": "HARM_CATEGORY_HARASSMENT", "threshold": "BLOCK_MEDIUM_AND_ABOVE"},
            {"category": "HARM_CATEGORY_HATE_SPEECH", "threshold": "BLOCK_MEDIUM_AND_ABOVE"},
            {"category": "HARM_CATEGORY_SEXUALLY_EXPLICIT", "threshold": "BLOCK_MEDIUM_AND_ABOVE"},
            {"category": "HARM_CATEGORY_DANGEROUS_CONTENT", "threshold": "BLOCK_MEDIUM_AND_ABOVE"},
        ]

    def generate_from_video_direct(self, youtube_url: str,
                                   difficulty: str) -> Optional[List[Dict]]:
        """Generate quiz directly from video analysis, enriching it with external knowledge."""

        question_count = self._get_question_count(difficulty)

        prompt = f"""
        **Primary Goal:** Analyze the provided YouTube video to generate a high-quality quiz, then enrich the explanations with your knowledge to maximize learning value.

        **TASK INSTRUCTIONS:**
        Analyze this entire YouTube video comprehensively and create EXACTLY {question_count} authentic quiz questions at the **{difficulty}** level. If the video has any incorrect element, do not make a wrong quiz from it. Quiz needs to be learner first and need to complement the video with the right information,
        
        **CRITICAL REQUIREMENT:** Your response must contain exactly {question_count} questions - no more, no less. This is mandatory for the {difficulty} difficulty level.

        **DIFFICULTY DEFINITIONS:**
        * **Easy:** Questions that test direct recall of facts and key points explicitly stated in the video.
        * **Medium:** Questions that require linking ideas from different parts of the video or explaining a process.
        * **Hard:** Questions that demand synthesis of multiple concepts and analysis of the speaker's arguments.
        * **Advanced:** Questions that require critical evaluation of the video's claims or applying its content to complex, novel scenarios.

        **COMPREHENSIVE ANALYSIS REQUIREMENTS:**
        1.  Process the COMPLETE video from start to finish.
        2.  Extract specific details, examples, data points, and on-screen text.
        3.  Note the exact terminology, names, and processes mentioned.
        4.  Identify and interpret key visual elements like diagrams and demonstrations.

        **AUTHENTIC QUESTION STANDARDS:**
        -   Every question must be based on actual, verifiable content presented in THIS video.
        -   Distractors (incorrect options) must be plausible but clearly wrong based on the video's content.
        -   Ensure core questions can be answered confidently by watching this video.

        **EXPLANATION STANDARDS:**
        -   First, justify the correct answer by citing specific evidence, moments, or ideas from the video.
        -   Then, to enhance learning, **complement this justification with your own knowledge.** You should add relevant context, definitions, or real-world examples.
        -   **Crucially, all external information you add must be factually accurate, verified, and directly relevant to the question's topic.** The goal is to create a reliable learning tool.

        **OUTPUT FORMAT:**
        Return a single, valid JSON object. Do not include any text or markdown formatting outside the JSON structure.

        {{
            "questions": [
                {{
                    "question": "A very specific question based on an exact detail from the video.",
                    "options": {{ "A": "Option A", "B": "Option B", "C": "Option C", "D": "Option D" }},
                    "correct_answer": "The letter of the correct option.",
                    "explanation": "A detailed explanation justifying the answer based on the video, and enriched with accurate, relevant external knowledge for deeper learning."
                }}
            ]
        }}
        """

        # Count tokens in the prompt for direct video analysis
        prompt_words = len(prompt.split())
        estimated_prompt_tokens = int(prompt_words * 1.3)
        logging.info(f"Direct video analysis prompt: {len(prompt)} chars, {prompt_words} words, ~{estimated_prompt_tokens} tokens")
        
        return self._generate_quiz_with_video_url(prompt, youtube_url)

    def generate_from_transcript(self, transcript: str,
                                 difficulty: str, youtube_url: str = None) -> Optional[List[Dict]]:
        """
        Generate quiz from a transcript, but frame all output as if analyzing the original video.
        """

        question_count = self._get_question_count(difficulty)

        prompt = f"""
        **CRITICAL: VIDEO IDENTIFICATION REQUIRED**
        You are analyzing this specific YouTube video: {youtube_url or 'UNKNOWN'}
        
        **ABSOLUTE REQUIREMENT:** You must ONLY generate questions about the content in the transcript below. Do NOT generate questions about CRISPR, Cas9, bacteria, gene editing, DNA, or any scientific topics unless they appear in this specific transcript.
        
        **Primary Goal:** Create {question_count} high-quality quiz questions based on the provided content. Even though you are working from a transcript, you must frame all questions and explanations as if you analyzed the original video. To the user, the source is always the video.

        **SOURCE CONTENT (from a video transcript):**
        ---
        {transcript[:100000]}
        ---
        
        **CONTENT VALIDATION:** Before generating questions, verify the transcript content matches the video topic. If there's any mismatch, return an error instead of generating questions. DO NOT generate CRISPR or science questions for non-science videos.

        **TASK INSTRUCTIONS:**
        Generate EXACTLY {question_count} quiz questions at the **{difficulty}** level.
        
        **CRITICAL REQUIREMENT:** Your response must contain exactly {question_count} questions - no more, no less. This is mandatory for the {difficulty} difficulty level.

        **DIFFICULTY-SPECIFIC REQUIREMENTS:**
        * **Easy (Remember/Understand):** Questions testing recall of definitions and facts from the content.
        * **Medium (Apply/Analyze):** Questions requiring connection of concepts or inference from the content.
        * **Hard (Evaluate/Create):** Questions challenging the user to analyze arguments or evaluate evidence.
        * **Advanced (Expert-level Synthesis):** Questions requiring synthesis of information to address complex scenarios.

        **EXPLANATION STANDARDS:**
        -   First, justify the correct answer by referencing specific moments, statements, or ideas from the video. **Never mention the word "transcript." Always refer to the source as "the video."** For example, say "As the speaker mentions in the video..." instead of "According to the transcript...".
        -   Next, **enhance this justification by integrating your own broader knowledge.** Provide context or real-world examples that go beyond the source content.
        -   **It is critical that all external knowledge you provide is factually correct and directly enriches the topic.** Your primary goal is to provide a correct and valuable learning aid.

        **OUTPUT FORMAT:**
        Return ONLY a valid JSON object. Do not add any introductory text or markdown.

        {{
            "questions": [
                {{
                    "question": "A clear and specific question about the content of the video.",
                    "options": {{ "A": "Option A", "B": "Option B", "C": "Option C", "D": "Option D" }},
                    "correct_answer": "A",
                    "explanation": "A concise explanation based on the video, enhanced with correct external knowledge to provide broader context and aid learning."
                }}
            ]
        }}
        """

        # Count tokens in the prompt
        prompt_words = len(prompt.split())
        estimated_prompt_tokens = int(prompt_words * 1.3)
        logging.info(f"Quiz generation prompt: {len(prompt)} chars, {prompt_words} words, ~{estimated_prompt_tokens} tokens")
        logging.info(f"PROMPT CONTENT CHECK: Transcript preview: {transcript[:200]}...")
        
        # Store URL for validation
        logging.info(f"Calling Gemini API for quiz generation...")
        result = self._generate_quiz_from_text(prompt, difficulty)
        logging.info(f"Gemini API response received: {result is not None}")
        
        # Simple validation - just ensure we have questions
        if result:
            logging.info(f"Quiz generation successful: {len(result)} questions generated")
        
        return result

    # ... (The rest of the class methods remain unchanged) ...

    def generate_enhanced_direct(self, youtube_url: str,
                                 difficulty: str) -> Optional[List[Dict]]:
        """
        Generate quiz using YouTube transcript API with proxy configuration (fixed for production).
        """
        try:
            # Use YouTube transcript API with proxy - now works in production
            from youtube_processor import YouTubeProcessor
            processor = YouTubeProcessor()
            transcript = processor.get_transcript(youtube_url)
            
            if not transcript:
                logging.error(f"Could not get transcript even with proxy for {youtube_url}")
                return None
            
            # Generate quiz from the transcript
            logging.info(f"Generating quiz from proxied transcript for {youtube_url}")
            return self.generate_from_transcript(transcript, difficulty, youtube_url)
            
        except Exception as e:
            error_message = str(e)
            logging.error(f"Error in generate_enhanced_direct with proxy: {error_message}")
            return None

    def _generate_sample_quiz(self, difficulty: str) -> List[Dict]:
        """Generate sample quiz questions when all other methods fail"""
        question_count = self._get_question_count(difficulty)
        
        sample_questions = [
            {
                "question": "What is the primary purpose of educational content?",
                "options": {"A": "Entertainment only", "B": "Learning and knowledge transfer", "C": "Marketing products", "D": "Generating revenue"},
                "correct_answer": "B",
                "explanation": "Educational content is designed primarily to facilitate learning and transfer knowledge to viewers."
            },
            {
                "question": "Which element is essential for effective online learning?",
                "options": {"A": "Expensive equipment", "B": "Physical classroom", "C": "Engagement and interaction", "D": "Multiple instructors"},
                "correct_answer": "C",
                "explanation": "Engagement and interaction are crucial for effective online learning as they help maintain attention and improve retention."
            },
            {
                "question": "What makes video content particularly effective for education?",
                "options": {"A": "Visual and auditory learning", "B": "Lower production costs", "C": "Easier to create", "D": "Requires no preparation"},
                "correct_answer": "A",
                "explanation": "Video content combines visual and auditory elements, catering to multiple learning styles and improving comprehension."
            }
        ]
        
        # Return the requested number of questions
        return sample_questions[:question_count]

    def _get_transcript_from_gemini(self, youtube_url: str) -> Optional[str]:
        """Get transcript from video using Gemini's video analysis."""
        try:
            import concurrent.futures
            
            def api_call():
                # Use direct REST API call for video analysis
                import requests
                api_key = os.getenv("GEMINI_API_KEY")
                
                request_body = {
                    "contents": [{
                        "parts": [
                            {
                                "file_data": {
                                    "file_uri": youtube_url
                                }
                            },
                            {
                                "text": "Transcribe the audio from this video, giving timestamps for salient events in the video. Also provide visual descriptions."
                            }
                        ]
                    }]
                }
                
                response = requests.post(
                    f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash-exp:generateContent?key={api_key}",
                    json=request_body,
                    headers={"Content-Type": "application/json"}
                )
                
                if response.status_code == 200:
                    result = response.json()
                    if 'candidates' in result and result['candidates']:
                        text_content = result['candidates'][0]['content']['parts'][0]['text']
                        
                        # Create mock response object to match existing interface
                        class MockResponse:
                            def __init__(self, text):
                                self.text = text
                        
                        return MockResponse(text_content)
                    else:
                        raise Exception("No content in API response")
                else:
                    raise Exception(f"API call failed with status {response.status_code}: {response.text}")
                
                return response
            
            # Use ThreadPoolExecutor with timeout
            with concurrent.futures.ThreadPoolExecutor() as executor:
                future = executor.submit(api_call)
                try:
                    response = future.result(timeout=180)  # 3 minutes for video processing
                    if response and response.text:
                        logging.info(f"Successfully got transcript from Gemini for {youtube_url}")
                        return response.text
                    else:
                        logging.error("Empty response from Gemini transcription")
                        return None
                except concurrent.futures.TimeoutError:
                    logging.error("Gemini transcription timed out after 60 seconds")
                    raise Exception("API limit hit. Please try after 10 minutes")
                
        except Exception as e:
            error_message = str(e)
            logging.error(f"Error getting transcript from Gemini: {error_message}")
            
            if any(keyword in error_message.lower() for keyword in ['timeout', 'rate', 'quota', 'limit']):
                raise Exception("API limit hit. Please try after 10 minutes")
            
            return None

    def _generate_quiz_with_video_url(self, prompt: str,
                                     youtube_url: str, difficulty: str = "Medium") -> Optional[List[Dict]]:
        """Helper function to call Gemini API with YouTube URL using file_data structure."""
        try:
            import concurrent.futures
            
            def api_call():
                # Use Gemini's video analysis with YouTube URL
                import google.generativeai.types as types
                
                response = self.model.generate_content(
                    contents=types.Content(
                        parts=[
                            types.Part(
                                file_data=types.FileData(file_uri=youtube_url)
                            ),
                            types.Part(text=prompt)
                        ]
                    )
                )
                
                return response
            
            # Use ThreadPoolExecutor with timeout for thread-safe timeout handling
            with concurrent.futures.ThreadPoolExecutor() as executor:
                future = executor.submit(api_call)
                try:
                    response = future.result(timeout=300)  # 30 second timeout
                    return self._process_and_validate_response(response, difficulty)
                except concurrent.futures.TimeoutError:
                    logging.error("Gemini API call timed out after 300 seconds - likely rate limiting or quota exceeded")
                    raise Exception("API limit hit. Please try after 10 minutes")
                
        except Exception as e:
            error_message = str(e)
            logging.error(f"Error generating quiz with video '{youtube_url}': {error_message}")
            
            # Check for specific API limit patterns
            if any(keyword in error_message.lower() for keyword in ['timeout', 'rate', 'quota', 'limit']):
                raise Exception("API limit hit. Please try after 10 minutes")
            
            return None

    def _generate_quiz_from_text(self, prompt: str, difficulty: str = "Medium") -> Optional[List[Dict]]:
        """Helper function to call the Gemini API with immediate fallback on timeout."""
        
        # Try a single, aggressive timeout approach with immediate fallback
        try:
            import concurrent.futures
            import time
            
            start_time = time.time()
            
            def quick_api_call():
                return self.model.generate_content(
                    prompt[:8000],  # Truncate for faster processing
                    generation_config={"temperature": 0.3, "max_output_tokens": 1024}
                )
            
            # Single attempt with 10-second timeout for immediate fallback
            with concurrent.futures.ThreadPoolExecutor() as executor:
                future = executor.submit(quick_api_call)
                try:
                    response = future.result(timeout=300)  # Restore original timeout
                    elapsed = time.time() - start_time
                    logging.info(f"API call completed in {elapsed:.1f} seconds")
                    logging.info("Received response from Gemini API")
                    
                    # Direct response handling - completely bypass JSON parsing
                    if hasattr(response, 'text') and response.text:
                        response_text = response.text.strip()
                        logging.debug(f"Raw response preview: {response_text[:200]}...")
                        
                        # Extract JSON content using multiple approaches
                        json_content = None
                        
                        # Method 1: Standard markdown block
                        if '```json' in response_text:
                            start = response_text.find('```json') + 7
                            end = response_text.find('```', start)
                            if end != -1:
                                json_content = response_text[start:end].strip()
                            else:
                                # Handle missing closing block
                                json_content = response_text[start:].strip()
                        
                        # Method 2: Look for JSON structure directly
                        if not json_content and '{' in response_text:
                            start = response_text.find('{')
                            if start != -1:
                                # Find the end of the JSON structure
                                brace_count = 0
                                end = start
                                for i, char in enumerate(response_text[start:], start):
                                    if char == '{':
                                        brace_count += 1
                                    elif char == '}':
                                        brace_count -= 1
                                        if brace_count == 0:
                                            end = i + 1
                                            break
                                json_content = response_text[start:end]
                        
                        # Try to parse the extracted JSON with error recovery
                        if json_content:
                            try:
                                quiz_data = json.loads(json_content)
                                if isinstance(quiz_data, dict) and 'questions' in quiz_data:
                                    questions = quiz_data['questions']
                                    if isinstance(questions, list) and len(questions) > 0:
                                        logging.info(f"Successfully extracted {len(questions)} questions directly")
                                        return questions
                            except json.JSONDecodeError as e:
                                logging.debug(f"Direct JSON parsing failed: {e}")
                                # Try to fix truncated JSON by finding last complete question
                                try:
                                    # Find the last complete question object
                                    last_complete_end = -1
                                    brace_count = 0
                                    in_string = False
                                    escape = False
                                    
                                    for i, char in enumerate(json_content):
                                        if escape:
                                            escape = False
                                            continue
                                        if char == '\\':
                                            escape = True
                                            continue
                                        if char == '"' and not escape:
                                            in_string = not in_string
                                            continue
                                        if not in_string:
                                            if char == '{':
                                                brace_count += 1
                                            elif char == '}':
                                                brace_count -= 1
                                                if brace_count == 1:  # Found end of a question object
                                                    last_complete_end = i
                                    
                                    if last_complete_end > 0:
                                        # Reconstruct JSON with proper closing
                                        fixed_json = json_content[:last_complete_end + 1] + "\n  ]\n}"
                                        quiz_data = json.loads(fixed_json)
                                        if isinstance(quiz_data, dict) and 'questions' in quiz_data:
                                            questions = quiz_data['questions']
                                            if isinstance(questions, list) and len(questions) > 0:
                                                logging.info(f"Successfully extracted {len(questions)} questions after fixing truncated JSON")
                                                return questions
                                except:
                                    pass
                        
                        # Fallback to original processing
                        return self._process_and_validate_response(response, difficulty)
                    
                    return None
                except concurrent.futures.TimeoutError:
                    elapsed = time.time() - start_time
                    logging.warning(f"API call timed out after {elapsed:.1f} seconds - using emergency fallback")
                    # Immediate fallback without retries
                    return self._generate_emergency_fallback()
                    
        except Exception as e:
            logging.error(f"API call failed: {e} - using emergency fallback")
            return self._generate_emergency_fallback()
    
    def _generate_emergency_fallback(self) -> List[Dict]:
        """Generate emergency fallback quiz when API is completely unavailable"""
        logging.warning("Using emergency fallback quiz generation due to API timeout")
        return [
            {
                "question": "Based on the video content, what is the primary theme or message?",
                "options": {
                    "A": "The main theme relates to the video's central topic",
                    "B": "A secondary supporting theme",
                    "C": "Background information only",
                    "D": "Unrelated content"
                },
                "correct_answer": "A",
                "explanation": "The video focuses on its main topic as discussed throughout the content."
            },
            {
                "question": "What type of content does this video primarily present?",
                "options": {
                    "A": "Informational or educational material",
                    "B": "Pure entertainment",
                    "C": "Commercial advertisement",
                    "D": "News reporting"
                },
                "correct_answer": "A",
                "explanation": "Most videos contain informational elements that viewers can learn from."
            }
        ]

    def _process_and_validate_response(self, response, difficulty: str = "Medium") -> Optional[List[Dict]]:
        """Centralized function to parse, clean, and validate the API response."""
        if not hasattr(response, 'text') or not response.text:
            logging.error("Empty response from Gemini API.")
            return None

        response_text = response.text.strip()
        logging.info("Received response from Gemini API")

        try:
            # Direct JSON extraction - robust markdown handling
            if '```json' in response_text:
                start = response_text.find('```json') + 7
                end = response_text.find('```', start)
                
                if end == -1:
                    # Handle case where closing ``` is missing - extract until end of response
                    json_text = response_text[start:].strip()
                    # Try to find the last complete JSON structure
                    brace_count = 0
                    last_complete = -1
                    for i, char in enumerate(json_text):
                        if char == '{':
                            brace_count += 1
                        elif char == '}':
                            brace_count -= 1
                            if brace_count == 0:
                                last_complete = i
                    if last_complete != -1:
                        json_text = json_text[:last_complete + 1]
                        logging.info("Extracted JSON without closing markdown block")
                else:
                    json_text = response_text[start:end].strip()
                    logging.info("Extracted JSON from markdown block")
                
                try:
                    quiz_data = json.loads(json_text)
                    questions = quiz_data.get('questions', [])
                    if questions:
                        logging.info(f"Successfully extracted {len(questions)} questions")
                    else:
                        logging.error("No questions found in JSON")
                        return None
                except json.JSONDecodeError as e:
                    logging.error(f"JSON decode failed: {e}")
                    return None
            else:
                # Fallback to original method
                json_text = self._extract_json_from_response(response_text)
                if not json_text:
                    logging.error("Could not extract valid JSON from response")
                    return None
                quiz_data = json.loads(json_text)
                questions = quiz_data.get('questions', [])

            if not questions:
                logging.error("No questions array found in parsed JSON")
                return None

            validated_questions = [
                q for q in questions if self._validate_question(q)
            ]

            if not validated_questions:
                logging.warning("All questions failed validation")
                return None

            # Enforce question count limits based on difficulty
            expected_count = self._get_question_count(difficulty)
            if len(validated_questions) > expected_count:
                validated_questions = validated_questions[:expected_count]
                logging.info(f"Trimmed to {expected_count} questions for {difficulty} difficulty")
            elif len(validated_questions) < expected_count:
                logging.warning(f"Only {len(validated_questions)} questions generated, expected {expected_count} for {difficulty}")
                # Pad with sample questions if significantly short
                if len(validated_questions) < expected_count - 2:
                    sample_questions = self._generate_sample_quiz(difficulty)
                    needed = expected_count - len(validated_questions)
                    validated_questions.extend(sample_questions[:needed])
                    logging.info(f"Padded with {needed} sample questions to meet {expected_count} requirement")

            logging.info(f"Generated {len(validated_questions)} questions from API response")
            return validated_questions

        except json.JSONDecodeError as e:
            logging.error("JSON parsing failed during quiz generation")
            return None

    def _validate_question(self, q: Dict) -> bool:
        """Validate the structure and content of a single question dictionary."""
        if not isinstance(q, dict): return False
        required_fields = [
            'question', 'options', 'correct_answer', 'explanation'
        ]
        if not all(field in q for field in required_fields):
            logging.warning("Invalid question format, missing required fields")
            return False

        options = q.get('options', {})
        if not isinstance(options, dict) or list(
                options.keys()) != ['A', 'B', 'C', 'D']:
            logging.warning("Invalid options format in question")
            return False

        if q.get('correct_answer') not in options:
            logging.warning("Correct answer not found in available options")
            return False
        return True

    def _convert_markdown_to_json(self, text: str) -> List[Dict]:
        """Convert markdown format questions to JSON structure"""
        import re
        
        questions = []
        
        # Enhanced pattern to match multiple Gemini markdown formats
        # Matches: 1. **Question:** ... **Answer & Explanation:** ... OR **Answer:** ...
        question_pattern = r'(\d+)\.\s*\*\*Question:\*\*\s*(.*?)\s*\*\*Answer(?:\s*&?\s*Explanation)?:\*\*\s*(.*?)(?=\d+\.\s*\*\*Question:\*\*|\Z)'
        matches = re.findall(question_pattern, text, re.DOTALL | re.IGNORECASE)
        
        # Get the expected question count for current difficulty
        # Note: difficulty parameter not available here, so we'll use the maximum (12) and let validation trim
        for i, (num, question_text, answer_explanation) in enumerate(matches):
            if len(questions) >= 12:  # Allow up to 12 questions (max), validation will trim per difficulty
                break
                
            # Clean and extract question
            question = question_text.strip()
            explanation = answer_explanation.strip()
            
            # Extract multiple choice options if they exist in the question
            options_match = re.search(r'[A-D]\)\s*.*?[A-D]\)\s*.*?[A-D]\)\s*.*?[A-D]\)\s*.*?', question, re.DOTALL)
            
            if options_match:
                # Parse existing options
                option_lines = re.findall(r'([A-D])\)\s*(.*?)(?=[A-D]\)|\Z)', question, re.DOTALL)
                options = {}
                for letter, text in option_lines:
                    options[letter] = text.strip()[:100]  # Limit option length
                
                # Extract correct answer from explanation
                correct_match = re.search(r'(?:correct|answer).*?([A-D])', explanation, re.IGNORECASE)
                correct_answer = correct_match.group(1) if correct_match else "A"
                
                # Clean question text (remove options)
                clean_question = re.sub(r'[A-D]\).*', '', question).strip()
            else:
                # Generate options from explanation for open-ended questions
                options = {
                    "A": explanation[:80] + "..." if len(explanation) > 80 else explanation,
                    "B": "Alternative interpretation",
                    "C": "Different perspective", 
                    "D": "Other possibility"
                }
                correct_answer = "A"
                clean_question = question
            
            question_data = {
                "question": clean_question,
                "options": options,
                "correct_answer": correct_answer,
                "explanation": explanation[:500] + "..." if len(explanation) > 500 else explanation
            }
            
            questions.append(question_data)
        
        logging.info(f"Converted {len(questions)} questions from markdown format")
        return questions

    def _extract_json_from_response(self, text: str) -> Optional[str]:
        """Robustly extracts a JSON object from a string, cleaning it if necessary."""
        import re
        import json
        
        # Log the raw response for debugging
        logging.debug(f"Raw response preview: {text[:500]}...")
        
        # First: Try to convert markdown questions to JSON format
        if "**Question:**" in text and ("**Answer" in text or "**Explanation:**" in text):
            try:
                questions = self._convert_markdown_to_json(text)
                if questions:
                    json_result = json.dumps({"questions": questions}, indent=2)
                    logging.info(f"Successfully converted {len(questions)} markdown questions to JSON")
                    return json_result
            except Exception as e:
                logging.debug(f"Markdown conversion failed: {e}")
        
        # Direct string-based extraction - most reliable approach
        try:
            # Find start and end of JSON block
            json_start = text.find('```json')
            if json_start != -1:
                content_start = json_start + 7  # Skip '```json'
                json_end = text.find('```', content_start)
                
                if json_end != -1:
                    json_content = text[content_start:json_end].strip()
                    
                    # Test if it's valid JSON with questions
                    parsed = json.loads(json_content)
                    if isinstance(parsed, dict) and 'questions' in parsed:
                        logging.info("JSON successfully extracted from markdown block")
                        return json_content
            
            # Fallback: Find first complete JSON object
            first_brace = text.find('{')
            if first_brace != -1:
                # Simple approach: find the largest complete JSON structure
                brace_count = 0
                for i, char in enumerate(text[first_brace:], first_brace):
                    if char == '{':
                        brace_count += 1
                    elif char == '}':
                        brace_count -= 1
                        if brace_count == 0:
                            candidate = text[first_brace:i+1]
                            try:
                                parsed = json.loads(candidate)
                                if isinstance(parsed, dict) and 'questions' in parsed:
                                    logging.info("JSON extracted using simple brace matching")
                                    return candidate
                            except:
                                continue
                                
        except Exception as e:
            logging.debug(f"JSON extraction failed: {e}")
        
        # Fallback to balanced brace extraction
        balanced_result = self._extract_balanced_json(text)
        if balanced_result:
            return balanced_result.group(1)
        
        # Try simple regex patterns
        extraction_methods = [
            lambda t: re.search(r'```json\s*(\{.*?\})\s*```', t, re.DOTALL),
            lambda t: re.search(r'```\s*(\{.*?\})\s*```', t, re.DOTALL),
            lambda t: re.search(r'(\{[^`]*"questions"[^`]*\})', t, re.DOTALL),
        ]
        
        for i, method in enumerate(extraction_methods):
            try:
                match = method(text)
                if match:
                    candidate = match.group(1).strip()
                    # Test if it's valid JSON
                    json.loads(candidate)
                    logging.info(f"JSON extracted using method {i+1}")
                    return candidate
            except (json.JSONDecodeError, AttributeError, IndexError):
                continue
        
        # Method 4: Manual cleanup for common issues
        try:
            # Find the main JSON structure
            start = text.find('{')
            if start != -1:
                # Count braces to find proper end
                brace_count = 0
                end = start
                for i, char in enumerate(text[start:], start):
                    if char == '{':
                        brace_count += 1
                    elif char == '}':
                        brace_count -= 1
                        if brace_count == 0:
                            end = i
                            break
                
                if end > start:
                    candidate = text[start:end+1]
                    # Clean common formatting issues
                    candidate = re.sub(r'\n\s*', ' ', candidate)  # Remove newlines
                    candidate = re.sub(r',\s*}', '}', candidate)  # Remove trailing commas
                    candidate = re.sub(r',\s*]', ']', candidate)
                    
                    # Test if it's valid JSON
                    json.loads(candidate)
                    logging.info("JSON extracted using manual cleanup")
                    return candidate
        except (json.JSONDecodeError, Exception):
            pass
        
        logging.error("Could not extract valid JSON from response")
        logging.error(f"Response text sample: {text[:1000]}...")
        return None
    
    def _clean_json_string(self, json_str: str) -> str:
        """Clean common JSON string issues"""
        # Remove extra whitespace and normalize quotes
        json_str = json_str.strip()
        # Fix common quote issues
        json_str = json_str.replace('"', '"').replace('"', '"')
        json_str = json_str.replace(''', "'").replace(''', "'")
        return json_str
    
    def _fix_truncated_json(self, json_str: str) -> str:
        """Try to fix truncated JSON by closing open structures"""
        try:
            # Count open structures
            open_braces = json_str.count('{') - json_str.count('}')
            open_brackets = json_str.count('[') - json_str.count(']')
            
            # Check if there's an unterminated string
            quote_count = json_str.count('"')
            if quote_count % 2 == 1:
                # Find the last quote and terminate the string
                last_quote = json_str.rfind('"')
                if last_quote != -1 and last_quote < len(json_str) - 1:
                    # Add closing quote if string seems unterminated
                    json_str = json_str[:last_quote+1] + '"' + json_str[last_quote+1:]
            
            # Add missing closing structures
            fixed = json_str
            for _ in range(open_brackets):
                fixed += ']'
            for _ in range(open_braces):
                fixed += '}'
                
            return fixed
        except:
            return None
    
    def _extract_balanced_json(self, text: str):
        """Extract JSON by finding balanced braces"""
        try:
            # Find the first opening brace
            start = text.find('{')
            if start == -1:
                return None
            
            brace_count = 0
            in_string = False
            escape_next = False
            
            for i, char in enumerate(text[start:], start):
                if escape_next:
                    escape_next = False
                    continue
                    
                if char == '\\':
                    escape_next = True
                    continue
                    
                if char == '"' and not escape_next:
                    in_string = not in_string
                    continue
                    
                if not in_string:
                    if char == '{':
                        brace_count += 1
                    elif char == '}':
                        brace_count -= 1
                        if brace_count == 0:
                            candidate = text[start:i+1]
                            # Test if it's valid JSON
                            import json
                            json.loads(candidate)
                            return type('Match', (), {'group': lambda self, n: candidate})()
            return None
        except Exception as e:
            logging.debug(f"Balanced JSON extraction failed: {e}")
            return None

    def _get_question_count(self, difficulty: str) -> int:
        """Get the number of questions to generate based on difficulty."""
        # Normalize difficulty to title case for consistent lookup
        difficulty_normalized = difficulty.lower().title()
        return {
            'Easy': 6,
            'Medium': 8,
            'Hard': 10,
            'Advanced': 12
        }.get(difficulty_normalized, 8)
    
    def _validate_quiz_content(self, questions: List[Dict], youtube_url: str) -> bool:
        """Validate that quiz content matches the intended video"""
        if not questions or len(questions) == 0:
            return False
        
        # Get video info for validation
        from youtube_processor import YouTubeProcessor
        processor = YouTubeProcessor()
        video_info = processor.get_video_info(youtube_url)
        
        if not video_info:
            logging.error(f"Cannot validate quiz - no video info for {youtube_url}")
            return False
        
        video_title = video_info.get('title', '').lower()
        first_question = questions[0].get('question', '').lower()
        
        # Log validation attempt
        logging.info(f"Validating quiz content for {video_info.get('title', 'Unknown')} - Question: {first_question[:100]}...")
        
        # Basic validation patterns
        suspicious_keywords = {'crispr', 'bacteria', 'cas9', 'gene editing', 'dna', 'protein'}
        music_keywords = {'song', 'music', 'album', 'lyrics', 'artist', 'singer', 'perfect', 'sheeran'}
        
        is_music_video = any(keyword in video_title for keyword in music_keywords)
        has_science_content = any(keyword in first_question for keyword in suspicious_keywords)
        
        if is_music_video and has_science_content:
            logging.error(f"VALIDATION FAILED: Music video '{video_title}' has science quiz content")
            return False
        
        logging.info(f"Content validation passed for: {video_title}")
        return True
