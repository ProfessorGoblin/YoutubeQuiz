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
            raise ValueError("PERPLEXITY_API_KEY environment variable is required")
        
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
            learning_data = self._generate_with_perplexity(transcript, video_info)
            
            if learning_data:
                # Add video info and transcript metadata
                learning_data['video_info'] = video_info
                learning_data['transcript_length'] = len(transcript)
                learning_data['token_count'] = len(transcript.split())
                
            return learning_data
            
        except Exception as e:
            logging.error(f"Error in generate_learning_content: {str(e)}")
            return None
    
    def _generate_with_perplexity(self, transcript: str, video_info: Dict) -> Optional[Dict]:
        """Generate learning content using Perplexity API"""
        try:
            # Prepare prompt for comprehensive learning content
            prompt = f"""
You are an expert educator designing a learner-friendly module from the YouTube transcript below.  
Apply **Merrill's First Principles of Instruction** and proven cognitive-science techniques (retrieval, elaboration, spaced reflection) to maximise clarity, engagement, and retention.

TRANSCRIPT (trimmed for token limit):
{transcript[:6000]}

Generate structured, user-facing learning content with *all* of the following sections, in order:

---

## 📘 Learning Content  
_Comprehensive study material generated from the video_

---

### 🎯 LEARNING OBJECTIVES  
List **3–5 specific outcomes** in the learner's voice, starting with strong verbs (understand, apply, analyse, create, evaluate).  
Example format:  
- **Apply** the RICE framework to prioritise product features.

---

### 📌 QUICK SUMMARY  
Write a **2–3 sentence snapshot** that answers "What's this video about and why should I care?".

---

### 📚 CORE CONCEPTS  
Present **every important concept** needed to faithfully cover the video. For each concept:  
1. **Title** (bold)  
2. **2–3 sentence explanation**  
3. *Optional but encouraged*: **Example / Analogy** in italics to anchor understanding.

---

### 💡 KEY INSIGHTS  
Surface **3–6 "aha!" takeaways**—practical, memorable, or counter-intuitive points.  
Bulleted list; keep each to one crisp sentence.

---

### 🧠 CHECK YOUR UNDERSTANDING  
Provide **3–5 short reflection questions** that require the learner to recall or apply the concepts (no answers).  
Aim for a mix of *factual*, *conceptual*, and *application* prompts.  
Example: "Why is data quality more critical for foundation models than for small task-specific models?"

---

### 🛠️ APPLY & REFLECT  
Suggest **2 micro-tasks** the learner can do in <15 min to apply a concept to their own work or life.  
Example formats:  
- "Try…", "Audit…", "Explain this idea to a peer…".  
Finish with a one-line reflection prompt ("What surprised you most?").

---

### 🔗 FURTHER LEARNING  
Recommend **3–5 credible resources**. For each:  
- **Title / one-line descriptor**  
- **URL**  
- **Why it matters** (≤ 15 words)

---

#### Formatting Rules  
- Use clean **Markdown** (### headers, **bold**, bullets).  
- Keep tone warm, concise, jargon-free (explain terms if you must use them).  
- Never output raw code artefacts or object references (e.g., `<str object at…>`).  
- Ensure line breaks between bullets for readability on mobile.

"""
            
            headers = {
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json"
            }
            
            data = {
                "model": "llama-3.1-sonar-small-128k-online",
                "messages": [
                    {
                        "role": "system",
                        "content": "You are an expert educational content creator. Create structured, comprehensive learning materials that enhance understanding and provide valuable educational context."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                "max_tokens": 1500,
                "temperature": 0.3,
                "top_p": 0.9,
                "stream": False,
                "return_related_questions": True,
                "search_recency_filter": "month"
            }
            
            logging.info("Calling Perplexity API for learning content generation")
            response = requests.post(self.base_url, headers=headers, json=data, timeout=30)
            response.raise_for_status()
            
            result = response.json()
            content = result['choices'][0]['message']['content']
            
            # Debug raw content
            print(f"DEBUG: Raw Perplexity content (first 500 chars):\n{repr(content[:500])}")
            
            # Parse the structured content
            learning_data = self._parse_learning_content(content)
            
            # Add related questions if available
            if 'related_questions' in result:
                learning_data['related_questions'] = result.get('related_questions', [])
            
            # Add citations if available
            if 'citations' in result:
                learning_data['citations'] = result.get('citations', [])
            
            logging.info("Successfully generated learning content with Perplexity")
            return learning_data
            
        except requests.exceptions.RequestException as e:
            logging.error(f"Perplexity API request failed: {str(e)}")
            return None
        except Exception as e:
            logging.error(f"Error in Perplexity content generation: {str(e)}")
            return None
    
    def _parse_learning_content(self, content: str) -> Dict:
        """Parse the structured learning content from Perplexity response"""
        try:
            # Clean the content to remove unwanted numbering artifacts
            cleaned_content = self._clean_content_numbering(content)
            
            # Return structured data with content properly formatted
            learning_data = {
                'content': cleaned_content,  # Main content for template display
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
            print(f"DEBUG: Final learning_data structure: {list(learning_data.keys())}")
            print(f"DEBUG: Content length: {len(learning_data.get('content', ''))}")
            print(f"DEBUG: Content preview: {repr(learning_data.get('content', '')[:200])}")
            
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
        """Remove unwanted line numbering artifacts from content"""
        import re
        
        # Split content into lines for processing
        lines = content.split('\n')
        cleaned_lines = []
        
        for line in lines:
            # Skip lines that are just standalone numbers
            if re.match(r'^\s*\d+\s*$', line):
                continue
                
            # Remove number prefixes that appear to be artifacts (not proper list items)
            # Look for patterns like "14. Some text" where numbers are > 10 (likely artifacts)
            if re.match(r'^\s*\d+\.\s+', line):
                match = re.match(r'^\s*(\d+)\.\s+(.*)', line)
                if match:
                    number = int(match.group(1))
                    text = match.group(2)
                    
                    # If it's a high number (>10) or seems like a continuation artifact
                    if number > 10:
                        # Remove the numbering and keep just the text
                        cleaned_lines.append(text)
                    else:
                        # Keep proper numbered lists (1-10)
                        cleaned_lines.append(line)
                else:
                    cleaned_lines.append(line)
            else:
                cleaned_lines.append(line)
        
        return '\n'.join(cleaned_lines)