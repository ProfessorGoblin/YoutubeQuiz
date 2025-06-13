import re
import logging
from typing import Optional, Dict
from urllib.parse import urlparse, parse_qs
import requests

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
            # This is a simplified implementation
            # In production, you might want to use youtube-transcript-api
            # or similar libraries to extract actual transcripts
            
            video_id = self._extract_video_id(youtube_url)
            if not video_id:
                return None
            
            # For now, return a placeholder that indicates transcript processing
            # In a real implementation, this would fetch the actual transcript
            return f"Transcript processing for video {video_id} - this would contain the actual video transcript in production"
            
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
