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
            Based on this video transcript, create a comprehensive learning module with the following structure:
            
            VIDEO CONTENT:
            {transcript[:6000]}
            
            Please provide:
            
            1. EXECUTIVE SUMMARY (2-3 sentences): Key takeaways from the video
            
            2. MAIN CONCEPTS (3-5 key concepts): 
               - Each concept should have a title and 2-3 sentence explanation
               - Focus on the most important ideas covered
            
            3. KEY INSIGHTS (3-4 insights):
               - Actionable insights or important points to remember
               - Include practical applications when relevant
            
            4. LEARNING OBJECTIVES (3-4 objectives):
               - What learners should be able to do after studying this content
               - Use action verbs like "understand", "identify", "apply", "analyze"
            
            5. ADDITIONAL RESOURCES (3-5 resources):
               - Relevant articles, papers, or websites for deeper learning
               - Include brief descriptions of why each resource is valuable
               - Provide actual URLs when possible
            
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
                'summary': '',
                'main_concepts': [],
                'key_insights': [],
                'learning_objectives': [],
                'additional_resources': []
            }
            
            # Split content into sections
            sections = content.split('\n\n')
            current_section = None
            
            for section in sections:
                section = section.strip()
                if not section:
                    continue
                
                # Identify section headers
                if 'EXECUTIVE SUMMARY' in section.upper() or 'SUMMARY' in section.upper():
                    current_section = 'summary'
                    # Extract summary text after the header
                    lines = section.split('\n')
                    summary_text = '\n'.join(lines[1:]).strip() if len(lines) > 1 else section
                    learning_data['summary'] = summary_text
                    
                elif 'MAIN CONCEPTS' in section.upper() or 'KEY CONCEPTS' in section.upper():
                    current_section = 'concepts'
                    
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