"""
Google Gemini direct video analysis processor
Alternative method for processing YouTube videos when transcript API fails
"""
import os
import logging
from typing import Optional, Dict
import google.generativeai as genai
from google.generativeai.types import HarmCategory, HarmBlockThreshold

class GeminiDirectProcessor:
    def __init__(self):
        """Initialize Gemini direct processor"""
        self.api_key = os.environ.get('GEMINI_API_KEY')
        if not self.api_key:
            raise ValueError("GEMINI_API_KEY environment variable not set")
        
        # Configure Gemini
        genai.configure(api_key=self.api_key)
        
        # Initialize model
        self.model = genai.GenerativeModel('gemini-2.0-flash-exp')
        
        # Safety settings
        self.safety_settings = {
            HarmCategory.HARM_CATEGORY_HATE_SPEECH: HarmBlockThreshold.BLOCK_NONE,
            HarmCategory.HARM_CATEGORY_HARASSMENT: HarmBlockThreshold.BLOCK_NONE,
            HarmCategory.HARM_CATEGORY_SEXUALLY_EXPLICIT: HarmBlockThreshold.BLOCK_NONE,
            HarmCategory.HARM_CATEGORY_DANGEROUS_CONTENT: HarmBlockThreshold.BLOCK_NONE,
        }
        
        logging.info("GeminiDirectProcessor initialized successfully")
    
    def get_video_transcript(self, youtube_url: str) -> Optional[str]:
        """
        Get transcript content directly from YouTube video using Gemini video analysis
        """
        try:
            logging.info(f"GEMINI DIRECT: Analyzing video {youtube_url}")
            
            prompt = """
            Please transcribe the spoken content of this YouTube video accurately.
            Extract all the spoken words, dialogue, and narration.
            Present the content as a continuous transcript without timestamps.
            Focus on the educational or informational content being presented.
            """
            
            # Generate content using Gemini's video analysis
            response = self.model.generate_content(
                [prompt, youtube_url],
                safety_settings=self.safety_settings
            )
            
            if response and response.text:
                transcript = response.text.strip()
                logging.info(f"GEMINI DIRECT SUCCESS: Generated {len(transcript)} character transcript")
                return transcript
            else:
                logging.error("GEMINI DIRECT: Empty response from video analysis")
                return None
                
        except Exception as e:
            logging.error(f"GEMINI DIRECT FAILED: {type(e).__name__}: {str(e)}")
            return None
    
    def get_video_content_summary(self, youtube_url: str) -> Optional[Dict]:
        """
        Get comprehensive content analysis from YouTube video
        """
        try:
            logging.info(f"GEMINI CONTENT ANALYSIS: Analyzing video {youtube_url}")
            
            prompt = """
            Please analyze this YouTube video and provide:
            1. A detailed transcript of all spoken content
            2. Key topics and concepts covered
            3. Main learning objectives
            4. Important facts and information presented
            5. Any educational content that would be suitable for quiz questions
            
            Format the response as a comprehensive analysis that captures all the educational value.
            """
            
            response = self.model.generate_content(
                [prompt, youtube_url],
                safety_settings=self.safety_settings
            )
            
            if response and response.text:
                content = response.text.strip()
                
                # Parse into structured format
                analysis = {
                    'full_content': content,
                    'transcript': self._extract_transcript_section(content),
                    'key_topics': self._extract_topics_section(content),
                    'learning_objectives': self._extract_objectives_section(content),
                    'educational_content': content
                }
                
                logging.info(f"GEMINI CONTENT SUCCESS: Generated comprehensive analysis")
                return analysis
            else:
                logging.error("GEMINI CONTENT: Empty response from video analysis")
                return None
                
        except Exception as e:
            logging.error(f"GEMINI CONTENT FAILED: {type(e).__name__}: {str(e)}")
            return None
    
    def _extract_transcript_section(self, content: str) -> str:
        """Extract transcript portion from content analysis"""
        # Look for transcript-like content
        lines = content.split('\n')
        transcript_lines = []
        
        for line in lines:
            # Skip headers and formatting
            if line.strip() and not line.startswith('#') and not line.startswith('**'):
                transcript_lines.append(line.strip())
        
        return ' '.join(transcript_lines)
    
    def _extract_topics_section(self, content: str) -> str:
        """Extract key topics from content analysis"""
        # Look for topics section
        if 'key topics' in content.lower() or 'topics' in content.lower():
            lines = content.split('\n')
            topics = []
            in_topics = False
            
            for line in lines:
                if 'topic' in line.lower():
                    in_topics = True
                    continue
                if in_topics and line.strip():
                    if line.startswith('1.') or line.startswith('2.') or line.startswith('-'):
                        topics.append(line.strip())
                    elif not line.startswith(' '):
                        break
            
            return '\n'.join(topics) if topics else "Topics extracted from video content"
        
        return "Key educational topics from video"
    
    def _extract_objectives_section(self, content: str) -> str:
        """Extract learning objectives from content analysis"""
        # Look for objectives section
        if 'objective' in content.lower() or 'learning' in content.lower():
            lines = content.split('\n')
            objectives = []
            in_objectives = False
            
            for line in lines:
                if 'objective' in line.lower() or 'learning' in line.lower():
                    in_objectives = True
                    continue
                if in_objectives and line.strip():
                    if line.startswith('1.') or line.startswith('2.') or line.startswith('-'):
                        objectives.append(line.strip())
                    elif not line.startswith(' '):
                        break
            
            return '\n'.join(objectives) if objectives else "Learning objectives from video"
        
        return "Educational objectives from video content"