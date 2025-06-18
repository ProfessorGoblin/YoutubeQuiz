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
            # Initialize structure
            learning_data = {
                'executive_summary': '',
                'main_concepts': [],
                'key_insights': [],
                'learning_objectives': [],
                'additional_resources': []
            }
            
            # Clean content and split into sections
            content = content.replace('**', '').replace('*', '')
            sections = content.split('\n\n')
            
            for section in sections:
                section = section.strip()
                if not section:
                    continue
                
                # Identify section headers and process content
                if any(header in section.upper() for header in ['EXECUTIVE SUMMARY', 'SUMMARY']):
                    # Extract summary text after the header
                    lines = section.split('\n')
                    summary_text = '\n'.join(lines[1:]).strip() if len(lines) > 1 else section
                    learning_data['executive_summary'] = summary_text
                    
                elif any(header in section.upper() for header in ['MAIN CONCEPTS', 'KEY CONCEPTS']):
                    # Extract concept items
                    concept_items = []
                    lines = section.split('\n')[1:]  # Skip header
                    for line in lines:
                        if line.strip().startswith(('-', '•', '*')):
                            item_text = line.strip()[1:].strip()
                            if ':' in item_text:
                                title, desc = item_text.split(':', 1)
                                concept_items.append({'title': title.strip(), 'description': desc.strip()})
                            else:
                                concept_items.append({'title': item_text, 'description': ''})
                    learning_data['main_concepts'] = concept_items
                    
                elif any(header in section.upper() for header in ['KEY INSIGHTS', 'INSIGHTS']):
                    # Extract insight items
                    insight_items = []
                    lines = section.split('\n')[1:]  # Skip header
                    for line in lines:
                        if line.strip().startswith(('-', '•', '*')):
                            insight_items.append(line.strip()[1:].strip())
                        elif line.strip():
                            insight_items.append(line.strip())
                    learning_data['key_insights'] = insight_items
                    
                elif any(header in section.upper() for header in ['LEARNING OBJECTIVES', 'OBJECTIVES']):
                    # Extract objective items
                    objective_items = []
                    lines = section.split('\n')[1:]  # Skip header
                    for line in lines:
                        if line.strip().startswith(('-', '•', '*')):
                            objective_items.append(line.strip()[1:].strip())
                        elif line.strip():
                            objective_items.append(line.strip())
                    learning_data['learning_objectives'] = objective_items
                    
                elif any(header in section.upper() for header in ['ADDITIONAL RESOURCES', 'RESOURCES']):
                    # Extract resource items
                    resource_items = []
                    lines = section.split('\n')[1:]  # Skip header
                    for line in lines:
                        if line.strip().startswith(('-', '•', '*')):
                            item_text = line.strip()[1:].strip()
                            # Try to extract URL if present
                            if 'http' in item_text:
                                parts = item_text.split('http')
                                title = parts[0].strip().rstrip('-:')
                                url = 'http' + parts[1].split()[0]
                                desc = item_text.replace(title, '').replace(url, '').strip().strip('-:')
                                resource_items.append({'title': title, 'url': url, 'description': desc})
                            else:
                                resource_items.append({'title': item_text, 'url': '', 'description': ''})
                    learning_data['additional_resources'] = resource_items
            
            return learning_data
            
        except Exception as e:
            logging.error(f"Error parsing learning content: {str(e)}")
            # Return fallback structure with raw content
            return {
                'executive_summary': content[:500] + '...' if len(content) > 500 else content,
                'main_concepts': [],
                'key_insights': [],
                'learning_objectives': [],
                'additional_resources': []
            }