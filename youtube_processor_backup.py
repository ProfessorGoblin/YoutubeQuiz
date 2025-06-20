import re
import logging
import os
from typing import Optional, Dict
from urllib.parse import urlparse, parse_qs
import requests
from youtube_transcript_api import YouTubeTranscriptApi
from youtube_transcript_api.proxies import WebshareProxyConfig

class YouTubeProcessor:
    def __init__(self):
        """Initialize YouTube processor with optional proxy configuration"""
        self.proxy_config = None
        
        # Check if running in production environment and proxy credentials are available
        if os.environ.get('REPLIT_DEPLOYMENT') and os.environ.get('WEBSHARE_PROXY_USERNAME'):
            self.proxy_config = WebshareProxyConfig(
                proxy_username=os.environ.get('WEBSHARE_PROXY_USERNAME', 'wqjjlzit'),
                proxy_password=os.environ.get('WEBSHARE_PROXY_PASSWORD', '3181l6mw8z9o')
            )
            logging.info("Initialized YouTube processor with proxy configuration for production")
        else:
            # Use proxy credentials directly for testing if available
            proxy_username = os.environ.get('WEBSHARE_PROXY_USERNAME', 'wqjjlzit')
            proxy_password = os.environ.get('WEBSHARE_PROXY_PASSWORD', '3181l6mw8z9o')
            
            if proxy_username and proxy_password and proxy_username != 'not set':
                self.proxy_config = WebshareProxyConfig(
                    proxy_username=proxy_username,
                    proxy_password=proxy_password
                )
                logging.info("Initialized YouTube processor with proxy configuration for testing")
            else:
                logging.info("Initialized YouTube processor without proxy (development mode)")
    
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
            
            # Get video info to check duration
            video_info = self.get_video_info(youtube_url)
            video_duration = video_info.get('duration', 'Unknown') if video_info else 'Unknown'
            
            # Try to get transcript using youtube-transcript-api with proxy if available
            try:
                if self.proxy_config:
                    # Use proxy configuration for production
                    yt_api = YouTubeTranscriptApi(proxy_config=self.proxy_config)
                    transcript_list = yt_api.get_transcript(video_id)
                    logging.info(f"Using proxy for transcript fetch: {video_id}")
                else:
                    # Direct API call for development
                    transcript_list = YouTubeTranscriptApi.get_transcript(video_id)
                
                # Calculate transcript coverage
                if transcript_list:
                    first_timestamp = transcript_list[0]['start']
                    last_entry = transcript_list[-1]
                    last_timestamp = last_entry['start'] + last_entry.get('duration', 0)
                    transcript_duration = last_timestamp - first_timestamp
                    
                    logging.info(f"Transcript coverage: {transcript_duration:.1f}s, Video duration: {video_duration}")
                    logging.info(f"Transcript entries: {len(transcript_list)}")
                    
                    # Calculate coverage percentage if video duration is available
                    if video_duration != 'Unknown' and isinstance(video_duration, (int, float)):
                        coverage_percent = (transcript_duration / video_duration) * 100
                        logging.info(f"Transcript coverage: {coverage_percent:.1f}% of video duration")
                
                # Combine all transcript entries into a single text
                transcript_text = " ".join([entry['text'] for entry in transcript_list])
                
                # Clean up the transcript
                transcript_text = transcript_text.replace('\n', ' ').strip()
                
                # Count words and estimate tokens
                word_count = len(transcript_text.split())
                estimated_tokens = int(word_count * 1.3)  # Rough estimate: 1 token ≈ 0.75 words
                
                logging.info(f"Successfully extracted transcript for video {video_id}")
                logging.info(f"Transcript stats: {len(transcript_text)} chars, {word_count} words, ~{estimated_tokens} tokens")
                
                # Store coverage info for later use (stored as instance variables)
                self.last_transcript_duration = transcript_duration
                self.last_transcript_chars = len(transcript_text)
                self.last_video_duration = video_duration if isinstance(video_duration, (int, float)) else None
                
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
                            
                            # Calculate coverage for auto-generated transcript
                            if transcript_data:
                                first_timestamp = transcript_data[0]['start']
                                last_entry = transcript_data[-1]
                                last_timestamp = last_entry['start'] + last_entry.get('duration', 0)
                                transcript_duration = last_timestamp - first_timestamp
                                
                                logging.info(f"Auto-generated transcript coverage: {transcript_duration:.1f}s, Entries: {len(transcript_data)}")
                                if video_duration != 'Unknown' and isinstance(video_duration, (int, float)):
                                    coverage_percent = (transcript_duration / video_duration) * 100
                                    logging.info(f"Auto-generated transcript coverage: {coverage_percent:.1f}% of video duration")
                            
                            transcript_text = " ".join([entry['text'] for entry in transcript_data])
                            transcript_text = transcript_text.replace('\n', ' ').strip()
                            
                            # Count words and estimate tokens for auto-generated
                            word_count = len(transcript_text.split())
                            estimated_tokens = int(word_count * 1.3)
                            logging.info(f"Auto-generated transcript stats: {len(transcript_text)} chars, {word_count} words, ~{estimated_tokens} tokens")
                            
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
            logging.error(f"Error getting transcript for {youtube_url}: {str(e)}")
            return None
    
    def _extract_video_id(self, youtube_url: str) -> Optional[str]:
        """Extract video ID from various YouTube URL formats"""
        try:
            # Handle different URL formats
            patterns = [
                r'(?:youtube\.com\/watch\?v=|youtu\.be\/|youtube\.com\/embed\/)([^&\n?#]+)',
                r'youtube\.com\/v\/([^&\n?#]+)',
            ]
            
            for pattern in patterns:
                match = re.search(pattern, youtube_url)
                if match:
                    return match.group(1)
            
            # Try parsing as URL
            parsed_url = urlparse(youtube_url)
            if 'youtube.com' in parsed_url.netloc:
                query_params = parse_qs(parsed_url.query)
                if 'v' in query_params:
                    return query_params['v'][0]
            elif 'youtu.be' in parsed_url.netloc:
                return parsed_url.path[1:]  # Remove the leading '/'
            
            return None
            
        except Exception as e:
            logging.error(f"Error extracting video ID from {youtube_url}: {str(e)}")
            return None
    
    def validate_youtube_url(self, url: str) -> bool:
        """Validate if the URL is a valid YouTube URL"""
        try:
            video_id = self._extract_video_id(url)
            return video_id is not None
        except:
            return False