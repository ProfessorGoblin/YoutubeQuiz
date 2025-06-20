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
        
        # Enhanced production diagnostics
        deployment_env = os.environ.get('REPLIT_DEPLOYMENT')
        proxy_username = os.environ.get('WEBSHARE_PROXY_USERNAME')
        proxy_password = os.environ.get('WEBSHARE_PROXY_PASSWORD')
        
        logging.info(f"PROXY DIAGNOSTICS: REPLIT_DEPLOYMENT={deployment_env}, PROXY_USERNAME={proxy_username}, PROXY_PASSWORD={'***set***' if proxy_password else 'NOT_SET'}")
        
        # Additional environment diagnostics for production debugging
        all_env_vars = dict(os.environ)
        replit_vars = {k: v for k, v in all_env_vars.items() if 'REPLIT' in k.upper()}
        logging.info(f"REPLIT ENV VARS: {list(replit_vars.keys())}")
        
        # Check for any deployment-related environment variables
        deployment_indicators = ['DEPLOYMENT', 'PROD', 'PRODUCTION', 'LIVE']
        deployment_vars = {k: v for k, v in all_env_vars.items() if any(indicator in k.upper() for indicator in deployment_indicators)}
        logging.info(f"DEPLOYMENT VARS: {list(deployment_vars.keys())}")
        
        # TEMPORARILY DISABLED: Force proxy usage if credentials are available (production workaround)
        # Since REPLIT_DEPLOYMENT may not be properly set, use credentials presence as indicator
        # if proxy_username and proxy_password and proxy_username != 'not set':
        #     try:
        #         # Use the specified proxy dictionary format
        #         self.proxy_config = {
        #             'http': f'http://{proxy_username}:{proxy_password}@p.webshare.io:80',
        #             'https': f'http://{proxy_username}:{proxy_password}@p.webshare.io:80'
        #         }
        #         logging.info(f"PROXY SUCCESS: Dictionary proxy configured with username={proxy_username}")
        #         logging.info("PROXY CONFIG: Using p.webshare.io:80 endpoint")
        #     except Exception as proxy_init_error:
        #         logging.error(f"PROXY INIT FAILED: {str(proxy_init_error)}")
        #         logging.error(f"PROXY INIT ERROR TYPE: {type(proxy_init_error).__name__}")
        #         self.proxy_config = None
        # else:
        #     logging.info(f"NO PROXY: Missing credentials - username={proxy_username}, password={'***set***' if proxy_password else 'NOT_SET'}")
        #     self.proxy_config = None
        
        # TESTING: Temporarily disable proxy to test production without it
        logging.info("PROXY DISABLED: Testing production without proxy configuration")
        self.proxy_config = None
            
        # Log final proxy state
        logging.info(f"PROXY FINAL STATE: {bool(self.proxy_config)}")
    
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
                logging.info(f"TRANSCRIPT FETCH START: video_id={video_id}, has_proxy={bool(self.proxy_config)}")
                
                if self.proxy_config:
                    # Use proxy configuration for production
                    logging.info(f"PROXY ATTEMPT: Using proxy for transcript fetch: {video_id}")
                    try:
                        yt_api = YouTubeTranscriptApi(proxy_config=self.proxy_config)
                        transcript_list = yt_api.get_transcript(video_id)
                        logging.info(f"PROXY SUCCESS: Got transcript with {len(transcript_list)} entries")
                    except Exception as proxy_error:
                        logging.error(f"PROXY FAILED: {str(proxy_error)}")
                        logging.info("FALLBACK: Attempting direct API call without proxy")
                        transcript_list = YouTubeTranscriptApi.get_transcript(video_id)
                        logging.info(f"FALLBACK SUCCESS: Got transcript with {len(transcript_list)} entries")
                else:
                    # Direct API call for development
                    logging.info(f"DIRECT FETCH: No proxy configured, using direct API call")
                    transcript_list = YouTubeTranscriptApi.get_transcript(video_id)
                    logging.info(f"DIRECT SUCCESS: Got transcript with {len(transcript_list)} entries")
                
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
                logging.error(f"TRANSCRIPT ERROR: Could not get transcript for video {video_id}: {str(transcript_error)}")
                logging.error(f"ERROR TYPE: {type(transcript_error).__name__}")
                logging.error(f"ERROR DETAILS: {repr(transcript_error)}")
                
                # Try to get auto-generated captions in different languages
                try:
                    logging.info(f"FALLBACK: Attempting to list available transcripts for {video_id}")
                    if self.proxy_config:
                        logging.info("FALLBACK WITH PROXY: Using proxy for transcript listing")
                        transcript_list = YouTubeTranscriptApi.list_transcripts(video_id, proxies=self.proxy_config)
                    else:
                        logging.info("FALLBACK WITHOUT PROXY: Direct transcript listing")
                        transcript_list = YouTubeTranscriptApi.list_transcripts(video_id)
                    logging.info(f"FALLBACK SUCCESS: Found {len(list(transcript_list))} available transcripts")
                    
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
                    logging.error(f"TRANSCRIPT LIST ERROR: Could not list transcripts for video {video_id}: {str(list_error)}")
                    logging.error(f"LIST ERROR TYPE: {type(list_error).__name__}")
                    logging.error(f"LIST ERROR DETAILS: {repr(list_error)}")
                    return None
            
        except Exception as e:
            logging.error(f"FATAL TRANSCRIPT ERROR: {str(e)}")
            logging.error(f"FATAL ERROR TYPE: {type(e).__name__}")
            logging.error(f"FATAL ERROR DETAILS: {repr(e)}")
            logging.error(f"VIDEO_ID: {video_id}, PROXY_CONFIG: {bool(self.proxy_config)}")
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
