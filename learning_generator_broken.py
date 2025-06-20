import os
import json
import logging
import requests
from typing import Optional, Dict, List
from youtube_processor import YouTubeProcessor

class LearningGenerator:
    def __init__(self):
        """Initialize LearningGenerator with Perplexity API"""
        self.api_key = os.getenv("PERPLEXITY_API_KEY")
        if not self.api_key:
            raise ValueError("PERPLEXITY_API_KEY environment variable not set.")
        
        self.base_url = "https://api.perplexity.ai/chat/completions"
        self.processor = YouTubeProcessor()
    
    def generate_learning_content(self, youtube_url: str) -> Optional[Dict]:
        """Generate comprehensive learning content from YouTube video"""
        try:
            # Get video transcript with timestamps
            transcript = self.processor.get_transcript(youtube_url)
            video_info = self.processor.get_video_info(youtube_url)
            
            if not transcript or not video_info:
                logging.error("Could not extract video content")
                return None
            
            # Generate learning content using Perplexity
            learning_data = self._generate_with_perplexity(transcript, video_info)
            
            if learning_data:
                learning_data['video_info'] = video_info
                learning_data['youtube_url'] = youtube_url
                
            return learning_data
            
        except Exception as e:
            logging.error(f"Error generating learning content: {str(e)}")
            return None
    
    def _generate_with_perplexity(self, transcript: str, video_info: Dict) -> Optional[Dict]:
        """Generate learning content using Perplexity API"""
        try:
            prompt = f"""
            Based on this video transcript, create a comprehensive learning module with the following structure.  Generate structured, user-facing learning content with *all* of the following sections, in order:

            
            VIDEO CONTENT:
            {transcript[:6000]}
            
           ---

           ### 📌 QUICK SUMMARY  
           Write a **2–3 sentence snapshot** that answers "What's this video about and why should I care?".
           ---


           ### 🎯 LEARNING OBJECTIVES  
           List **3–5 specific outcomes** in the learner's voice, starting with strong verbs (understand, apply, analyse, create, evaluate).  
           Example format for each ouctome:  
           - Heading
           - Explainers

           ---

           ## 📘 Learning Content  
           _Comprehensive study material generated from the video, with proper section wise summary. Cover the video throroughly and complement it with externally available knowledge.
           Example format for each ouctome:  
           - Title
           - Explainers

           ---

           ### 💡 KEY INSIGHTS  
           Surface **3–6 "aha!" takeaways**—practical, memorable, or counter-intuitive points.  
           Bulleted list; keep each to one crisp sentence.
           Example format for each ouctome:  
           - Title
           - Explainers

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

            
            Format the response as clean, structured text that's easy to read and educational.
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
            response = requests.post(self.base_url, headers=headers, json=data, timeout=60)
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
            
            # Clean and split content
            content = content.replace('**', '').replace('*', '')
            lines = content.split('\n')
            current_section = None
            current_content = []
            
            for line in lines:
                line = line.strip()
                if not line:
                    continue
                
                # Process previous section content
                if current_section and current_content:
                    self._add_section_content(learning_data, current_section, current_content)
                    current_content = []
                
                # Identify section headers
                if any(header in line.upper() for header in ['EXECUTIVE SUMMARY', 'SUMMARY']):
                    current_section = 'summary'
                elif any(header in line.upper() for header in ['MAIN CONCEPTS', 'KEY CONCEPTS']):
                    current_section = 'concepts'
                elif any(header in line.upper() for header in ['KEY INSIGHTS', 'INSIGHTS']):
                    current_section = 'insights'
                elif any(header in line.upper() for header in ['LEARNING OBJECTIVES', 'OBJECTIVES']):
                    current_section = 'objectives'
                elif any(header in line.upper() for header in ['ADDITIONAL RESOURCES', 'RESOURCES']):
                    current_section = 'resources'
                else:
                    # Add content to current section
                    if current_section:
                        current_content.append(line)
            
            # Process final section
            if current_section and current_content:
                self._add_section_content(learning_data, current_section, current_content)
            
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
    
    def _add_section_content(self, learning_data: Dict, section: str, content_lines: List[str]):
        """Add parsed content to the appropriate section"""
        content_text = '\n'.join(content_lines).strip()
        
        if section == 'summary':
            learning_data['executive_summary'] = content_text
        elif section == 'concepts':
            # Parse concepts (assuming format: "- Title: Description")
            concepts = []
            for line in content_lines:
                if line.startswith(('-', '•', '*')):
                    line = line[1:].strip()
                    if ':' in line:
                        title, desc = line.split(':', 1)
                        concepts.append({'title': title.strip(), 'description': desc.strip()})
                    else:
                        concepts.append({'title': line.strip(), 'description': ''})
            learning_data['main_concepts'] = concepts
        elif section == 'insights':
            # Parse insights as list items
            insights = []
            for line in content_lines:
                if line.startswith(('-', '•', '*')):
                    insights.append(line[1:].strip())
                elif line.strip():
                    insights.append(line.strip())
            learning_data['key_insights'] = insights
        elif section == 'objectives':
            # Parse objectives as list items
            objectives = []
            for line in content_lines:
                if line.startswith(('-', '•', '*')):
                    objectives.append(line[1:].strip())
                elif line.strip():
                    objectives.append(line.strip())
            learning_data['learning_objectives'] = objectives
        elif section == 'resources':
            # Parse resources with titles and URLs
            resources = []
            for line in content_lines:
                if line.startswith(('-', '•', '*')):
                    line = line[1:].strip()
                    # Try to extract URL if present
                    if 'http' in line:
                        parts = line.split('http')
                        title = parts[0].strip().rstrip('-:')
                        url = 'http' + parts[1].split()[0]
                        desc = line.replace(title, '').replace(url, '').strip().strip('-:')
                        resources.append({'title': title, 'url': url, 'description': desc})
                    else:
                        resources.append({'title': line, 'url': '', 'description': ''})
            learning_data['additional_resources'] = resources
                    
                elif 'KEY INSIGHTS' in section.upper() or 'INSIGHTS' in section.upper():
                    current_section = 'insights'
                    
                elif 'LEARNING OBJECTIVES' in section.upper() or 'OBJECTIVES' in section.upper():
                    current_section = 'objectives'
                    
                elif 'ADDITIONAL RESOURCES' in section.upper() or 'RESOURCES' in section.upper():
                    current_section = 'resources'
                    
                else:
                    # Process content based on current section
                    if current_section == 'concepts':
                        if section.startswith('-') or section.startswith('•') or any(char.isdigit() for char in section[:3]):
                            concept = section.lstrip('-•1234567890. ').strip()
                            if concept:
                                learning_data['main_concepts'].append(concept)
                                
                    elif current_section == 'insights':
                        if section.startswith('-') or section.startswith('•') or any(char.isdigit() for char in section[:3]):
                            insight = section.lstrip('-•1234567890. ').strip()
                            if insight:
                                learning_data['key_insights'].append(insight)
                                
                    elif current_section == 'objectives':
                        if section.startswith('-') or section.startswith('•') or any(char.isdigit() for char in section[:3]):
                            objective = section.lstrip('-•1234567890. ').strip()
                            if objective:
                                learning_data['learning_objectives'].append(objective)
                                
                    elif current_section == 'resources':
                        if section.startswith('-') or section.startswith('•') or any(char.isdigit() for char in section[:3]):
                            resource = section.lstrip('-•1234567890. ').strip()
                            if resource:
                                learning_data['additional_resources'].append(resource)
            
            # Fallback: if sections are empty, try to extract from raw content
            if not learning_data['summary'] and content:
                # Take first paragraph as summary
                paragraphs = [p.strip() for p in content.split('\n\n') if p.strip()]
                if paragraphs:
                    learning_data['summary'] = paragraphs[0]
            
            return learning_data
            
        except Exception as e:
            logging.error(f"Error parsing learning content: {str(e)}")
            # Return minimal structure with raw content
            return {
                'summary': content[:500] + "..." if len(content) > 500 else content,
                'main_concepts': [],
                'key_insights': [],
                'learning_objectives': [],
                'additional_resources': []
            }