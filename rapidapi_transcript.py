"""
RapidAPI YouTube Transcript fetcher
Alternative method for getting YouTube transcripts using RapidAPI service
"""
import http.client
import json
import logging
import re
from typing import Optional, Dict
from urllib.parse import urlparse, parse_qs

class RapidAPITranscript:
    def __init__(self):
        """Initialize RapidAPI transcript fetcher"""
        self.api_key = "084a334348mshce153b9ed112782p1f3525jsn2753e0f5a8fe"
        self.host = "youtube-transcript3.p.rapidapi.com"
        
        logging.info("RapidAPITranscript initialized")
    
    def get_transcript(self, youtube_url: str) -> Optional[str]:
        """
        Get transcript from YouTube video using RapidAPI service
        """
        try:
            # Extract video ID from URL
            video_id = self._extract_video_id(youtube_url)
            if not video_id:
                logging.error(f"RAPIDAPI: Could not extract video ID from {youtube_url}")
                return None
            
            logging.info(f"RAPIDAPI: Fetching transcript for video ID {video_id}")
            
            # Setup connection and headers with timeout (allow up to 90 seconds for legitimate processing)
            conn = http.client.HTTPSConnection(self.host, timeout=90)
            headers = {
                'x-rapidapi-key': self.api_key,
                'x-rapidapi-host': self.host
            }
            
            # Make request
            endpoint = f"/api/transcript?videoId={video_id}"
            conn.request("GET", endpoint, headers=headers)
            
            # Get response
            res = conn.getresponse()
            data = res.read()
            
            if res.status == 200:
                response_text = data.decode("utf-8")
                logging.info(f"RAPIDAPI: Got response, length: {len(response_text)}")
                
                # Parse the response
                transcript = self._parse_transcript_response(response_text)
                
                if transcript:
                    logging.info(f"RAPIDAPI SUCCESS: Parsed transcript with {len(transcript)} characters")
                    return transcript
                else:
                    logging.error("RAPIDAPI: Failed to parse transcript from response")
                    return None
            else:
                logging.error(f"RAPIDAPI ERROR: HTTP {res.status} - {data.decode('utf-8')}")
                return None
                
        except (OSError, TimeoutError, ConnectionError) as e:
            logging.error(f"RAPIDAPI TIMEOUT/CONNECTION ERROR: {type(e).__name__}: {str(e)}")
            return None
        except Exception as e:
            logging.error(f"RAPIDAPI EXCEPTION: {type(e).__name__}: {str(e)}")
            return None
        finally:
            try:
                conn.close()
            except:
                pass
    
    def _extract_video_id(self, youtube_url: str) -> Optional[str]:
        """Extract video ID from various YouTube URL formats"""
        try:
            # Parse the URL
            parsed_url = urlparse(youtube_url)
            
            if parsed_url.hostname in ['youtu.be']:
                # Handle youtu.be/VIDEO_ID format
                return parsed_url.path[1:]
            elif parsed_url.hostname in ['www.youtube.com', 'youtube.com']:
                if parsed_url.path == '/watch':
                    # Handle youtube.com/watch?v=VIDEO_ID format
                    query_params = parse_qs(parsed_url.query)
                    return query_params.get('v', [None])[0]
                elif parsed_url.path.startswith('/embed/'):
                    # Handle youtube.com/embed/VIDEO_ID format
                    return parsed_url.path.split('/embed/')[1]
                elif parsed_url.path.startswith('/v/'):
                    # Handle youtube.com/v/VIDEO_ID format
                    return parsed_url.path.split('/v/')[1]
            
            # Fallback: try to extract 11-character video ID using regex
            video_id_match = re.search(r'([a-zA-Z0-9_-]{11})', youtube_url)
            if video_id_match:
                return video_id_match.group(1)
            
            return None
            
        except Exception as e:
            logging.error(f"VIDEO ID EXTRACTION ERROR: {str(e)}")
            return None
    
    def _parse_transcript_response(self, response_text: str) -> Optional[str]:
        """Parse transcript from RapidAPI response"""
        try:
            # Try to parse as JSON first
            response_data = json.loads(response_text)
            
            # Check different possible response formats
            if isinstance(response_data, dict):
                # Look for transcript data in various keys
                transcript_keys = ['transcript', 'data', 'text', 'content', 'subtitles']
                
                for key in transcript_keys:
                    if key in response_data:
                        transcript_data = response_data[key]
                        
                        if isinstance(transcript_data, list):
                            # Handle array of transcript entries
                            transcript_parts = []
                            for entry in transcript_data:
                                if isinstance(entry, dict):
                                    # Look for text content in entry
                                    text_content = entry.get('text', entry.get('content', entry.get('transcript', '')))
                                    if text_content:
                                        transcript_parts.append(str(text_content).strip())
                                elif isinstance(entry, str):
                                    transcript_parts.append(entry.strip())
                            
                            if transcript_parts:
                                return ' '.join(transcript_parts)
                        
                        elif isinstance(transcript_data, str):
                            # Handle direct string transcript
                            return transcript_data.strip()
                
                # If no specific key found, try to extract any text content
                if 'success' in response_data and response_data.get('success'):
                    # Look for any text-like content
                    for value in response_data.values():
                        if isinstance(value, str) and len(value) > 100:
                            return value.strip()
            
            elif isinstance(response_data, list):
                # Handle direct array response
                transcript_parts = []
                for entry in response_data:
                    if isinstance(entry, dict):
                        text_content = entry.get('text', entry.get('content', ''))
                        if text_content:
                            transcript_parts.append(str(text_content).strip())
                    elif isinstance(entry, str):
                        transcript_parts.append(entry.strip())
                
                if transcript_parts:
                    return ' '.join(transcript_parts)
            
            # If JSON parsing worked but no transcript found
            logging.warning(f"RAPIDAPI: JSON parsed but no transcript found. Keys: {list(response_data.keys()) if isinstance(response_data, dict) else 'not dict'}")
            return None
            
        except json.JSONDecodeError:
            # If not JSON, treat as plain text
            if len(response_text.strip()) > 50:
                logging.info("RAPIDAPI: Treating response as plain text transcript")
                return response_text.strip()
            else:
                logging.error(f"RAPIDAPI: Response too short to be transcript: {response_text[:100]}")
                return None
        
        except Exception as e:
            logging.error(f"RAPIDAPI PARSE ERROR: {type(e).__name__}: {str(e)}")
            return None