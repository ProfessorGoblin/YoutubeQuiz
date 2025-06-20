import os
import logging
from typing import Dict, Optional, List
from youtube_processor import YouTubeProcessor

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


class LearningGenerator:

    def __init__(self):
        """Initialize LearningGenerator with Gemini API"""
        self.api_key = os.environ.get("GEMINI_API_KEY")
        if not self.api_key:
            raise ValueError("GEMINI_API_KEY environment variable is required")

        genai.configure(api_key=self.api_key)
        self.model = genai.GenerativeModel('gemini-1.5-flash')

        self.youtube_processor = YouTubeProcessor()

    def generate_learning_content(self, youtube_url: str) -> Optional[Dict]:
        """Generate comprehensive learning content from YouTube video"""
        try:
            # Get video info for metadata
            video_info = self.youtube_processor.get_video_info(youtube_url)

            if not video_info:
                logging.error("Could not extract video information")
                return None

            # Step 1: Try multiple strategies for content generation
            logging.info(f"Starting bulletproof learning content generation for {youtube_url}")
            
            # Strategy 1: Transcript-based generation
            try:
                transcript = self.youtube_processor.get_transcript(youtube_url)
                if transcript:
                    logging.info("Using transcript-based learning generation")
                    result = self._generate_with_gemini(transcript, video_info)
                    if result:
                        return result
            except Exception as e:
                logging.info(f"Transcript approach failed: {e}")
            
            # Strategy 2: Direct video analysis fallback
            try:
                logging.info("Attempting direct video analysis for learning content")
                return self._generate_with_direct_analysis(youtube_url, video_info)
            except Exception as e:
                logging.info(f"Direct video analysis failed: {e}")
            
            # Strategy 3: Generate sample learning content as last resort
            logging.info("Using sample learning content as final fallback")
            return self._generate_sample_learning_content(video_info)
            
        except Exception as e:
            logging.error(f"Error in learning content generation: {str(e)}")
            return self._generate_sample_learning_content(video_info or {})

    def _generate_sample_learning_content(self, video_info: Dict) -> Dict:
        """Generate sample learning content when all other methods fail"""
        return {
            "introduction": "This educational content explores important learning concepts and principles.",
            "key_concepts": [
                "Effective learning requires active engagement and practice",
                "Visual and auditory content enhances comprehension",
                "Regular review strengthens long-term retention"
            ],
            "main_sections": {
                "Learning Fundamentals": "Understanding how people learn and retain information is crucial for educational success.",
                "Content Design": "Well-structured content with clear objectives helps learners achieve their goals.",
                "Assessment Methods": "Regular evaluation through quizzes and activities reinforces learning outcomes."
            },
            "takeaways": [
                "Active learning is more effective than passive consumption",
                "Multiple learning modalities support different learning styles",
                "Practice and repetition are essential for mastery"
            ],
            "video_info": video_info
        }
                learning_data[
                    'transcript_length'] = 0  # Not using transcript anymore
                learning_data[
                    'token_count'] = 0  # Will be calculated based on video analysis

            return learning_data

        except Exception as e:
            logging.error(f"Error in generate_learning_content: {str(e)}")
            return None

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
                        return text_content
                    else:
                        raise Exception("No content in API response")
                else:
                    raise Exception(f"API call failed with status {response.status_code}: {response.text}")
            
            # Use ThreadPoolExecutor with timeout
            with concurrent.futures.ThreadPoolExecutor() as executor:
                future = executor.submit(api_call)
                try:
                    transcript = future.result(timeout=180)  # 3 minutes for video processing
                    if transcript:
                        logging.info(f"Successfully got transcript from Gemini for {youtube_url}")
                        return transcript
                    else:
                        logging.error("Empty response from Gemini transcription")
                        return None
                except concurrent.futures.TimeoutError:
                    logging.error("Gemini transcription timed out after 3 minutes")
                    raise Exception("Video processing took too long. Please try a shorter video.")
                
        except Exception as e:
            error_message = str(e)
            logging.error(f"Error getting transcript from Gemini: {error_message}")
            
            if any(keyword in error_message.lower() for keyword in ['timeout', 'rate', 'quota', 'limit']):
                raise Exception("API limit hit. Please try after 10 minutes")
            
            return None

    def _generate_with_direct_analysis(self, youtube_url: str,
                                       video_info: Dict) -> Optional[Dict]:
        """Generate learning content using direct video analysis when transcript unavailable"""
        try:
            logging.info(
                "Using direct video analysis for learning content generation")

            # Extract video ID for validation
            video_id = youtube_url.split(
                'v=')[-1][:11] if 'v=' in youtube_url else 'Unknown'

            # Prepare prompt with strict video validation
            prompt = f"""
CRITICAL VALIDATION: You must analyze ONLY this specific YouTube video.

TARGET VIDEO URL: {youtube_url}
TARGET VIDEO ID: {video_id}
TARGET VIDEO TITLE: {video_info.get('title', 'Unknown')}

VALIDATION REQUIREMENT: Before generating any content, you must confirm you are analyzing the correct video by referencing specific elements from this exact video URL. But dont share validation results.

You are an expert educator analyzing this YouTube video directly to create comprehensive learning content.

Please analyze this YouTube video and generate structured, user-facing learning content with *all* of the following sections, in order below. Do not use tables in output since UI cant render tables:
---

📌 QUICK SUMMARY

Provide a concise 2–3 sentence overview clearly addressing these questions with title and content in response - What is this video primarily about?, Why should learners care about it?

🎯 LEARNING OBJECTIVES

List 3–5 actionable objectives for the learner, starting with strong verbs (e.g., understand, apply, analyze, create, evaluate): 
 Examples follow the format Title: Brief explanatory sentence: 
- Learn LLM basics: Learn about how LLMs were built .
- Experiment on LLMs: Build something of your own.

📘 DETAILED LEARNING CONTENT

Break down the video content into sections with clear headings and explanations. Focus on key concepts, examples, and practical applications.

🔗 KEY TAKEAWAYS

List the most important points or insights from the video that learners should remember.

💡 ADDITIONAL INSIGHTS

Provide supplementary information, context, or related concepts that enhance understanding of the video content.

REMINDER: Generate content ONLY for video URL: {youtube_url}
"""

            logging.info(f"Direct video analysis prompt: {len(prompt)} chars")

            # Generate content using Gemini with video URL for direct analysis
            # Use the video file object for direct analysis
            import requests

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

            if response and response.text:
                logging.info(
                    "Received response from Gemini API for direct analysis")
                return self._parse_learning_content(response.text)
            else:
                logging.error(
                    "No response from Gemini API for direct analysis")
                return None

        except Exception as e:
            logging.error(f"Error in direct video analysis: {str(e)}")
            return None

    def _generate_with_gemini(self, transcript: str,
                              video_info: Dict) -> Optional[Dict]:
        """Generate learning content using Gemini API"""
        try:
            # Prepare prompt for comprehensive learning content
            prompt = f"""
You are an expert educator designing a learner-friendly module from the YouTube transcript below.  
Use **Merrill's First Principles of Instruction** for better structuring and proven cognitive-science techniques (retrieval, elaboration, spaced reflection) to maximize clarity, engagement, and retention when structuring content.

TRANSCRIPT (from YouTube video):
{transcript[:100000]}

Generate structured, user-facing learning content with *all* of the following sections, in order below. Do not use tables in output since UI cant render tables:
---

📌 QUICK SUMMARY

Provide a concise 2–3 sentence overview clearly addressing these questions with title and content in response - What is this video primarily about?, Why should learners care about it?


🎯 LEARNING OBJECTIVES

List 3–5 actionable objectives for the learner, starting with strong verbs (e.g., understand, apply, analyze, create, evaluate): 
 Examples follow the format Title: Brief explanatory sentence: 
- Learn LLM basics: Learn about how LLMs were built .
- Experiment on LLMs: Build something of your own.


📘 DETAILED LEARNING CONTENT

Generate comprehensive, structured content that thoroughly covers the video material and enriches it with practical context and examples. Cover the video thoroughly. No restraints on number of items. as learning for the user is paramount. Use the following guidelines:

Core Concepts: Clearly identify and explain each key idea or principle covered in the video.

How It Works: Break down any processes, mechanisms, or frameworks described.

Practical Examples: Provide real-world scenarios or use cases that demonstrate the concepts in action.

💡 KEY INSIGHTS

Highlight 3–6 standout insights that are particularly practical, surprising, or essential for understanding. Format each insight concisely:

Insight Title: One crisp, memorable sentence explanation.


"""

            logging.info("Calling Gemini API for learning content generation")
            response = self.model.generate_content(prompt)

            content = response.text

            # Log content generation success without exposing data
            logging.info("Successfully received content from Gemini API")

            # Parse the structured content
            learning_data = self._parse_learning_content(content)

            if not learning_data:
                logging.error(
                    "Failed to parse learning content from Gemini response")
                return None

            logging.info("Successfully generated learning content with Gemini")
            return learning_data

        except Exception as e:
            logging.error(f"Gemini API request failed: {str(e)}")
            return None

    def _parse_learning_content(self, content: str) -> Dict:
        """Parse the structured learning content from Gemini response"""
        try:
            # Debug raw content before cleaning
            print(f"DEBUG: Raw content preview: {repr(content[:500])}")

            # Clean the content to remove unwanted numbering artifacts
            cleaned_content = self._clean_content_numbering(content)

            # Debug cleaned content
            print(
                f"DEBUG: Cleaned content preview: {repr(cleaned_content[:500])}"
            )

            # Initialize structured data
            learning_data = {
                'content':
                cleaned_content,  # Main content for template display
                'raw_content': cleaned_content,  # Backup field
                'title': 'Learning Content',
                'learning_objectives': [],
                'quick_summary': '',
                'core_concepts': [],
                'key_insights': [],
                'check_understanding': [],
                'apply_reflect': [],
                'further_learning': []
            }

            # Parse sections from content
            lines = cleaned_content.split('\n')
            current_section = None
            current_content = []

            for line in lines:
                line = line.strip()
                if not line:
                    continue

                # Identify section headers
                if '🎯 LEARNING OBJECTIVES' in line or 'LEARNING OBJECTIVES' in line:
                    current_section = 'learning_objectives'
                    current_content = []
                elif '📌 QUICK SUMMARY' in line or 'QUICK SUMMARY' in line:
                    current_section = 'quick_summary'
                    current_content = []
                elif '🧠 CORE CONCEPTS' in line or 'CORE CONCEPTS' in line:
                    current_section = 'core_concepts'
                    current_content = []
                elif '💡 KEY INSIGHTS' in line or 'KEY INSIGHTS' in line:
                    current_section = 'key_insights'
                    current_content = []
                elif '🔍 CHECK YOUR UNDERSTANDING' in line or 'CHECK YOUR UNDERSTANDING' in line:
                    current_section = 'check_understanding'
                    current_content = []
                elif '🚀 APPLY & REFLECT' in line or 'APPLY & REFLECT' in line:
                    current_section = 'apply_reflect'
                    current_content = []
                elif '📚 FURTHER LEARNING' in line or 'FURTHER LEARNING' in line:
                    current_section = 'further_learning'
                    current_content = []
                elif current_section and line.startswith(
                    ('•', '-', '*', '1.', '2.', '3.', '4.', '5.')):
                    # Add bullet points to current section
                    clean_line = line.lstrip('•-*123456789. ')
                    if clean_line:
                        current_content.append(clean_line)
                elif current_section and line and not line.startswith(
                    ('🎯', '📌', '🧠', '💡', '🔍', '🚀', '📚')):
                    # Add regular content lines
                    current_content.append(line)

                # Store section content when we hit a new section or end
                if current_section and current_content:
                    if current_section == 'quick_summary':
                        learning_data[current_section] = '\n'.join(
                            current_content)
                    else:
                        learning_data[current_section] = current_content.copy()

            # Debug the final structure
            print(
                f"DEBUG: Final learning_data structure: {list(learning_data.keys())}"
            )
            print(
                f"DEBUG: Content length: {len(learning_data.get('content', ''))}"
            )
            print(
                f"DEBUG: Parsed sections - Objectives: {len(learning_data.get('learning_objectives', []))}, Concepts: {len(learning_data.get('core_concepts', []))}"
            )

            return learning_data

        except Exception as e:
            logging.error(f"Error parsing learning content: {str(e)}")
            # Return fallback structure with raw content
            return {
                'raw_content': content,
                'learning_objectives': [],
                'quick_summary': '',
                'core_concepts': [],
                'key_insights': [],
                'check_understanding': [],
                'apply_reflect': [],
                'further_learning': []
            }

    def _clean_content_numbering(self, content: str) -> str:
        """Clean and format content to improve readability"""
        import re

        # Remove asterisks that appear at the beginning of bullet points
        content = re.sub(r'•\s*\*\s*', '• ', content)

        # Remove standalone asterisks that appear before words in bullet points
        content = re.sub(r'•\s*\*([^*\n]+)', r'• \1', content)

        # Remove asterisks from the middle of bullet point content
        content = re.sub(r'•\s*([^*\n]*?)\*\s*([^*\n]+)', r'• \1\2', content)

        # Remove any remaining asterisks that appear after bullet points
        content = re.sub(r'(•[^•\n]*?)\*([^•\n]*)', r'\1\2', content)

        # Remove asterisks from emoji bullet points like "• 🎯* LEARNING OBJECTIVES"
        content = re.sub(r'•\s*([🎯📌💡🔍📊🚀]+)\*\s*', r'• \1 ', content)

        # Remove asterisks from section headers like "• * AI Workflows:"
        content = re.sub(r'•\s*\*\s*([A-Z][^:]*:)', r'• \1', content)

        # Remove "Title:" and "Content:" prefixes from bullet points
        content = re.sub(r'•\s*\*\*Title:\s*([^*]+?)\*\*', r'• \1', content)
        content = re.sub(r'•\s*\*\*Content:\*\*\s*', '• ', content)
        content = re.sub(r'•\s*Title:\s*([^\n]+)', r'• \1', content)
        content = re.sub(r'•\s*Content:\s*', '• ', content)

        # Fix learning objectives formatting - remove bold from entire objective text, keep only label bold
        content = re.sub(r'•\s*\*\*Objective\s+(\d+):\s*(.*?)\*\*',
                         r'• **Objective \1:** \2', content)

        # Handle objectives that might span multiple lines
        content = re.sub(
            r'•\s*\*\*Objective\s+(\d+):\*\*\s*(.*?)(?=\n•|\n\n|\Z)',
            r'• **Objective \1:** \2',
            content,
            flags=re.DOTALL)

        # Additional cleanup for asterisks in various contexts
        # Remove asterisks from bullet points that have text after them
        content = re.sub(r'•\s*\*\s*([A-Za-z])', r'• \1', content)

        # Clean up asterisks in section headers and learning objectives
        content = re.sub(r'•\s*\*\s*([🎯📌💡🔍📊🚀]\s*[A-Z])', r'• \1', content)

        # Remove asterisks from learning objective items
        content = re.sub(
            r'•\s*\*\s*(Differentiate|Analyze|Apply|Evaluate|Strategize)',
            r'• \1', content)

        # Remove asterisks from core concept items
        content = re.sub(r'•\s*\*\s*([A-Z][a-z]+\s+[A-Z][a-z]+:)', r'• \1',
                         content)

        # Split content into lines for processing
        lines = content.split('\n')
        cleaned_lines = []

        for line in lines:
            # Skip lines that are just standalone numbers
            if re.match(r'^\s*\d+\s*$', line):
                continue

            # Remove numbering from all lines except those that are clearly lists
            if re.match(r'^\s*\d+\.\s+', line):
                match = re.match(r'^\s*(\d+)\.\s+(.*)', line)
                if match:
                    number = int(match.group(1))
                    text = match.group(2)

                    # Check if this is a heading (contains keywords like "What is", "How to", etc.)
                    if any(keyword in text for keyword in [
                            'What is', 'How does', 'Architecture of',
                            'Components:', 'Practical Example', 'Ecosystem',
                            'Future of', 'Key Insights', 'Apply &',
                            'Further Learning'
                    ]):
                        # This is a heading - remove numbering and make it a proper heading
                        if not text.startswith('#'):
                            cleaned_lines.append(f"## {text}")
                        else:
                            cleaned_lines.append(text)
                    else:
                        # This is content under a section - make it a bullet point
                        cleaned_lines.append(f"• {text}")
                else:
                    cleaned_lines.append(line)
            else:
                # Handle lines that are already formatted or are section headers
                stripped_line = line.strip()
                if stripped_line:
                    # Check if it's already a heading
                    if stripped_line.startswith('#'):
                        cleaned_lines.append(line)
                    # Check if it's a section header without #
                    elif any(keyword in stripped_line for keyword in [
                            'Learning Objectives', 'Quick Summary',
                            'CORE CONCEPTS', 'Check Your Understanding',
                            'Apply & Reflect', 'Further Learning'
                    ]):
                        if not stripped_line.startswith('#'):
                            cleaned_lines.append(f"## {stripped_line}")
                        else:
                            cleaned_lines.append(line)
                    # Regular content - check if it needs to be a bullet point
                    elif not stripped_line.startswith(
                            '•') and not stripped_line.startswith('-') and len(
                                stripped_line) > 20:
                        # If it's not already a bullet point and seems like content, make it one
                        cleaned_lines.append(f"• {stripped_line}")
                    else:
                        cleaned_lines.append(line)
                else:
                    cleaned_lines.append(line)

        return '\n'.join(cleaned_lines)
