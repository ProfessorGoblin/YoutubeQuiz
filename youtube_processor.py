import re
import logging
from typing import Optional, Dict
from urllib.parse import urlparse, parse_qs
import requests
from youtube_transcript_api import YouTubeTranscriptApi

class YouTubeProcessor:
    def __init__(self):
        """Initialize YouTube processor"""
        pass
    
    def get_video_info(self, youtube_url: str) -> Optional[Dict]:
        """Extract basic video information from YouTube URL"""
        try:
            video_id = self._extract_video_id(youtube_url)
            if not video_id:
                return None
            
            # For basic implementation, return video ID and constructed title
            # In production, you might want to use YouTube Data API for more details
            return {
                'video_id': video_id,
                'title': f'YouTube Video {video_id}',
                'url': youtube_url
            }
            
        except Exception as e:
            logging.error(f"Error getting video info: {str(e)}")
            return None
    
    def get_transcript(self, youtube_url: str) -> Optional[str]:
        """Extract transcript from YouTube video"""
        try:
            video_id = self._extract_video_id(youtube_url)
            if not video_id:
                logging.error("Could not extract video ID from URL")
                return None
            
            # Try to get transcript using youtube-transcript-api
            try:
                transcript_list = YouTubeTranscriptApi.get_transcript(video_id)
                
                # Combine all transcript entries into a single text
                transcript_text = " ".join([entry['text'] for entry in transcript_list])
                
                # Clean up the transcript
                transcript_text = transcript_text.replace('\n', ' ').strip()
                
                logging.info(f"Successfully extracted transcript for video {video_id}")
                return transcript_text
                
            except Exception as transcript_error:
                logging.warning(f"Could not get transcript for video {video_id}: {str(transcript_error)}")
                
                # Try to get auto-generated captions in different languages
                try:
                    transcript_list = YouTubeTranscriptApi.list_transcripts(video_id)
                    
                    # Try to find English transcript first
                    for transcript in transcript_list:
                        if transcript.language_code.startswith('en'):
                            transcript_data = transcript.fetch()
                            transcript_text = " ".join([entry['text'] for entry in transcript_data])
                            transcript_text = transcript_text.replace('\n', ' ').strip()
                            logging.info(f"Successfully extracted auto-generated English transcript for video {video_id}")
                            return transcript_text
                    
                    # If no English, try the first available transcript
                    for transcript in transcript_list:
                        transcript_data = transcript.fetch()
                        transcript_text = " ".join([entry['text'] for entry in transcript_data])
                        transcript_text = transcript_text.replace('\n', ' ').strip()
                        logging.info(f"Successfully extracted transcript in {transcript.language} for video {video_id}")
                        return transcript_text
                        
                except Exception as list_error:
                    logging.error(f"Could not list transcripts for video {video_id}: {str(list_error)}")
                    return None
            
        except Exception as e:
            logging.error(f"Error getting transcript: {str(e)}")
            return None
    
    def _extract_video_id(self, youtube_url: str) -> Optional[str]:
        """Extract video ID from various YouTube URL formats"""
        try:
            # Handle different YouTube URL formats
            patterns = [
                r'(?:youtube\.com\/watch\?v=|youtu\.be\/|youtube\.com\/embed\/)([^&\n?#]+)',
                r'youtube\.com\/watch\?.*v=([^&\n?#]+)'
            ]
            
            for pattern in patterns:
                match = re.search(pattern, youtube_url)
                if match:
                    return match.group(1)
            
            return None
            
        except Exception as e:
            logging.error(f"Error extracting video ID: {str(e)}")
            return None
    
    def validate_youtube_url(self, url: str) -> bool:
        """Validate if the URL is a valid YouTube URL"""
        try:
            youtube_patterns = [
                r'(https?://)?(www\.)?(youtube\.com|youtu\.be)',
                r'youtube\.com\/watch\?.*v=',
                r'youtu\.be\/'
            ]
            
            return any(re.search(pattern, url) for pattern in youtube_patterns)
            
        except Exception as e:
            logging.error(f"Error validating URL: {str(e)}")
            return False
