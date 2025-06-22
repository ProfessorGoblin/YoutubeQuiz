import os
import google.generativeai as genai
import json
import logging
from typing import List, Dict, Optional


class QuizGenerator:

    def __init__(self):
        """Initialize QuizGenerator with Gemini API"""
        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key:
            raise ValueError("GEMINI_API_KEY environment variable not set.")
        genai.configure(api_key=api_key)
        self.model = genai.GenerativeModel('gemini-1.5-flash')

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
        
        return self._generate_quiz_with_video(prompt, youtube_url)

    def generate_from_transcript(self, transcript: str,
                                 difficulty: str) -> Optional[List[Dict]]:
        """
        Generate quiz from a transcript, but frame all output as if analyzing the original video.
        """

        question_count = self._get_question_count(difficulty)

        prompt = f"""
        **Primary Goal:** Create {question_count} high-quality quiz questions based on the provided content. Even though you are working from a transcript, you must frame all questions and explanations as if you analyzed the original video. To the user, the source is always the video.

        **SOURCE CONTENT (from a video transcript):**
        ---
        {transcript[:100000]}
        ---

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
        
        return self._generate_quiz_from_text(prompt)

    # ... (The rest of the class methods remain unchanged) ...

    def generate_enhanced_direct(self, youtube_url: str,
                                 difficulty: str) -> Optional[List[Dict]]:
        """
        Generate an enhanced quiz. It prioritizes using a transcript for textual accuracy, 
        but falls back to direct video analysis if a transcript is unavailable.
        """
        try:
            from youtube_processor import YouTubeProcessor
            processor = YouTubeProcessor()
            transcript = processor.get_transcript(youtube_url)

            if transcript:
                logging.info(
                    f"Transcript found for {youtube_url}. Generating quiz from text."
                )
                return self.generate_from_transcript(transcript, difficulty)
            else:
                logging.warning(
                    f"No transcript available for {youtube_url}. Falling back to direct video analysis."
                )
                return self.generate_from_video_direct(youtube_url, difficulty)
        except ImportError:
            logging.error(
                "YouTubeProcessor could not be imported. Please ensure youtube_processor.py is available."
            )
            logging.warning("Falling back to direct video analysis.")
            return self.generate_from_video_direct(youtube_url, difficulty)
        except Exception as e:
            logging.error(
                f"An error occurred in generate_enhanced_direct: {e}")
            return None

    def _generate_quiz_with_video(self, prompt: str,
                                  youtube_url: str) -> Optional[List[Dict]]:
        """Helper function to call the Gemini API with a YouTube URL."""
        try:
            response = self.model.generate_content([youtube_url, prompt])
            return self._process_and_validate_response(response)
        except Exception as e:
            logging.error(f"Error generating quiz with video '{youtube_url}': {e}")
            logging.error(f"Exception type: {type(e).__name__}")
            import traceback
            logging.error(f"Traceback: {traceback.format_exc()}")
            return None

    def _generate_quiz_from_text(self, prompt: str) -> Optional[List[Dict]]:
        """Helper function to call the Gemini API with a text prompt."""
        try:
            response = self.model.generate_content(prompt)
            return self._process_and_validate_response(response)
        except Exception as e:
            logging.error(f"Error generating quiz from text: {e}")
            logging.error(f"Exception type: {type(e).__name__}")
            import traceback
            logging.error(f"Traceback: {traceback.format_exc()}")
            return None

    def _process_and_validate_response(self, response) -> Optional[List[Dict]]:
        """Centralized function to parse, clean, and validate the API response."""
        if not hasattr(response, 'text') or not response.text:
            logging.error("Empty response from Gemini API.")
            return None

        response_text = response.text.strip()
        logging.info("Received response from Gemini API")

        try:
            # Log the first 500 characters of response for debugging
            logging.debug(f"Gemini response preview: {response_text[:500]}...")
            
            json_text = self._extract_json_from_response(response_text)
            if not json_text:
                logging.error("Could not extract valid JSON from response")
                logging.debug(f"Full response text: {response_text}")
                return None

            logging.debug(f"Extracted JSON: {json_text[:200]}...")
            quiz_data = json.loads(json_text)
            questions = quiz_data.get('questions', [])

            if not questions:
                logging.error("No questions array found in parsed JSON")
                logging.error(f"JSON structure keys: {list(quiz_data.keys())}")
                logging.error(f"Full JSON data: {quiz_data}")
                return None

            validated_questions = [
                q for q in questions if self._validate_question(q)
            ]

            if not validated_questions:
                logging.error("All questions failed validation - critical error")
                logging.error(f"Original questions count: {len(questions)}")
                logging.error(f"Sample question structure: {questions[0] if questions else 'No questions'}")
                for i, q in enumerate(questions[:2]):  # Log first 2 invalid questions
                    logging.error(f"Invalid question {i+1}: {q}")
                return None

            logging.info(f"Generated {len(validated_questions)} questions from API response")
            return validated_questions

        except json.JSONDecodeError as e:
            logging.error(f"JSON parsing failed during quiz generation: {e}")
            logging.error(f"Raw response preview: {text[:1000] if 'text' in locals() else 'No text available'}")
            logging.error(f"Failed JSON text: {json_text if 'json_text' in locals() else 'Not extracted'}")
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

    def _extract_json_from_response(self, text: str) -> Optional[str]:
        """Robustly extracts a JSON object from a string, cleaning it if necessary."""
        import re
        
        # Strategy 1: Look for JSON code blocks (```json ... ```)
        json_block_match = re.search(r'```json\s*(\{.*?\})\s*```', text, re.DOTALL)
        if json_block_match:
            logging.debug("Found JSON in code block")
            return json_block_match.group(1).strip()
        
        # Strategy 2: Look for any code blocks (``` ... ```)
        code_block_match = re.search(r'```\s*(\{.*?\})\s*```', text, re.DOTALL)
        if code_block_match:
            logging.debug("Found JSON in generic code block")
            return code_block_match.group(1).strip()
        
        # Strategy 3: Find the largest JSON-like structure
        json_matches = re.findall(r'\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}', text, re.DOTALL)
        if json_matches:
            # Return the longest match (most likely to be complete)
            longest_match = max(json_matches, key=len)
            logging.debug("Found JSON using pattern matching")
            return longest_match.strip()
        
        # Strategy 4: Look for simple curly brace boundaries
        start_index = text.find('{')
        end_index = text.rfind('}')
        
        if start_index != -1 and end_index != -1 and end_index > start_index:
            logging.debug("Found JSON using brace boundaries")
            return text[start_index:end_index + 1]
        
        # Strategy 5: Try to extract from common AI response patterns
        patterns = [
            r'(?:Here(?:\'s| is)|Below is|I(?:\'ll| will) provide) .*?(\{.*?\})',
            r'questions?.*?(\{.*?\})',
            r'quiz.*?(\{.*?\})',
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text, re.DOTALL | re.IGNORECASE)
            if match:
                logging.debug(f"Found JSON using pattern: {pattern[:20]}...")
                return match.group(1).strip()
        
        logging.warning("Could not find any JSON object in the response text.")
        logging.debug(f"Response text length: {len(text)} characters")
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
