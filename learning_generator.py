import os
import requests
import logging
from typing import Dict, Optional, List
from youtube_processor import YouTubeProcessor


class LearningGenerator:

    def __init__(self):
        """Initialize LearningGenerator with Perplexity API"""
        self.api_key = os.environ.get("PERPLEXITY_API_KEY")
        if not self.api_key:
            raise ValueError(
                "PERPLEXITY_API_KEY environment variable is required")

        self.base_url = "https://api.perplexity.ai/chat/completions"
        self.youtube_processor = YouTubeProcessor()

    def generate_learning_content(self, youtube_url: str) -> Optional[Dict]:
        """Generate comprehensive learning content from YouTube video"""
        try:
            # Get video info and transcript
            video_info = self.youtube_processor.get_video_info(youtube_url)
            transcript = self.youtube_processor.get_transcript(youtube_url)

            if not video_info:
                logging.error("Could not extract video information")
                return None

            if not transcript:
                logging.error("Could not extract transcript")
                return None

            # Generate learning content using Perplexity
            learning_data = self._generate_with_perplexity(
                transcript, video_info)

            if learning_data:
                # Add video info and transcript metadata
                learning_data['video_info'] = video_info
                learning_data['transcript_length'] = len(transcript)
                learning_data['token_count'] = len(transcript.split())

            return learning_data

        except Exception as e:
            logging.error(f"Error in generate_learning_content: {str(e)}")
            return None

    def _generate_with_perplexity(self, transcript: str,
                                  video_info: Dict) -> Optional[Dict]:
        """Generate learning content using Perplexity API"""
        try:
            # Prepare prompt for comprehensive learning content
            prompt = f"""
You are an expert educator designing a learner-friendly module from the YouTube transcript below.  
Use **Merrill's First Principles of Instruction** for better strucuring and proven cognitive-science techniques (retrieval, elaboration, spaced reflection) to maximise clarity, engagement, and retention when structuring content.

TRANSCRIPT (trimmed for token limit):
{transcript[:30000]}

Generate structured, user-facing learning content with *all* of the following sections, in order:
---

📌 QUICK SUMMARY

Provide a concise 2–3 sentence overview clearly addressing these questions with title and content in response - What is this video primarily about?, Why should learners care about it?


🎯 LEARNING OBJECTIVES

List 3–5 actionable objectives in the learner’s voice, starting with strong verbs (e.g., understand, apply, analyze, create, evaluate):
 Example: 
Objective 1: Brief explanatory sentence.

Objective 2: Brief explanatory sentence.

Objective 3: Brief explanatory sentence.

📘 DETAILED LEARNING CONTENT

Generate comprehensive, structured content that thoroughly covers the video material and enriches it with practical context and examples. Use the following guidelines:

Core Concepts: Clearly identify and briefly explain each key idea or principle covered in the video.

How It Works: Break down any processes, mechanisms, or frameworks described.

Practical Examples: Provide real-world scenarios or use cases that demonstrate the concepts in action.

💡 KEY INSIGHTS

Highlight 3–6 standout insights that are particularly practical, surprising, or essential for understanding. Format each insight concisely:

Insight Title: One crisp, memorable sentence explanation.

🔗 FURTHER LEARNING

Suggest 3–5 credible, relevant to the video content only. Avoid generic content like Merills principles or generic things in AI. Keep the content relevant to the video. Share latest updated resources to deepen understanding. Format each resource clearly:

Title: One-line descriptor

URL: Provide direct link

Why it matters: Concise rationale (max 15 words)


"""

            headers = {
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json"
            }

            data = {
                "model":
                "llama-3.1-sonar-small-128k-online",
                "messages": [{
                    "role":
                    "system",
                    "content":
                    "You are an expert educational content creator. Create structured, comprehensive learning materials that enhance understanding and provide valuable educational context."
                }, {
                    "role": "user",
                    "content": prompt
                }],
                "max_tokens":
                1500,
                "temperature":
                0.3,
                "top_p":
                0.9,
                "stream":
                False,
                "return_related_questions":
                True,
                "search_recency_filter":
                "month"
            }

            logging.info(
                "Calling Perplexity API for learning content generation")
            response = requests.post(self.base_url,
                                     headers=headers,
                                     json=data,
                                     timeout=30)
            response.raise_for_status()

            result = response.json()
            content = result['choices'][0]['message']['content']

            # Log content generation success without exposing data
            logging.info("Successfully received content from Perplexity API")

            # Parse the structured content
            learning_data = self._parse_learning_content(content)

            # Add related questions if available
            if 'related_questions' in result:
                learning_data['related_questions'] = result.get(
                    'related_questions', [])

            # Add citations if available
            if 'citations' in result:
                learning_data['citations'] = result.get('citations', [])

            logging.info(
                "Successfully generated learning content with Perplexity")
            return learning_data

        except requests.exceptions.RequestException as e:
            logging.error("Perplexity API request failed")
            return None
        except Exception as e:
            logging.error("Error generating learning content")
            return None

    def _parse_learning_content(self, content: str) -> Dict:
        """Parse the structured learning content from Perplexity response"""
        try:
            # Debug raw content before cleaning
            print(f"DEBUG: Raw content preview: {repr(content[:500])}")
            
            # Clean the content to remove unwanted numbering artifacts
            cleaned_content = self._clean_content_numbering(content)
            
            # Debug cleaned content
            print(f"DEBUG: Cleaned content preview: {repr(cleaned_content[:500])}")

            # Return structured data with content properly formatted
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

            # Debug the final structure
            print(
                f"DEBUG: Final learning_data structure: {list(learning_data.keys())}"
            )
            print(
                f"DEBUG: Content length: {len(learning_data.get('content', ''))}"
            )
            print(
                f"DEBUG: Content preview: {repr(learning_data.get('content', '')[:200])}"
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

        # Remove "Title:" and "Content:" prefixes from bullet points - handle exact format from Perplexity
        # Match **Title: text** and extract just the text part
        content = re.sub(r'•\s*\*\*Title:\s*([^*]+?)\*\*', r'• \1', content)
        # Match **Content:** and remove it entirely  
        content = re.sub(r'•\s*\*\*Content:\*\*\s*', '• ', content)
        # Fallback patterns for non-bold versions
        content = re.sub(r'•\s*Title:\s*([^\n]+)', r'• \1', content)
        content = re.sub(r'•\s*Content:\s*', '• ', content)
        
        # Fix learning objectives formatting - remove bold from entire objective text, keep only label bold
        content = re.sub(r'•\s*\*\*Objective\s+(\d+):\s*(.*?)\*\*', r'• **Objective \1:** \2', content)
        
        # Handle objectives that might span multiple lines
        content = re.sub(r'•\s*\*\*Objective\s+(\d+):\*\*\s*(.*?)(?=\n•|\n\n|\Z)', r'• **Objective \1:** \2', content, flags=re.DOTALL)
        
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
