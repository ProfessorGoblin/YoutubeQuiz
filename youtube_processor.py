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
        """Extract transcript from YouTube video using RapidAPI with demo video caching"""
        try:
            # Check if this is the demo video and use cache if available
            from demo_video_cache import DemoVideoCache
            demo_cache = DemoVideoCache()
            
            if demo_cache.is_demo_video(youtube_url):
                logging.info("DEMO VIDEO: Checking cache for demo video")
                cached_transcript = demo_cache.get_cached_transcript()
                if cached_transcript:
                    logging.info(f"DEMO CACHE HIT: Using cached transcript ({len(cached_transcript)} chars)")
                    self.last_transcript_chars = len(cached_transcript)
                    self.last_transcript_duration = None
                    self.last_video_duration = None
                    return cached_transcript
                else:
                    logging.info("DEMO CACHE MISS: Fetching transcript for demo video")
            
            # Use RapidAPI transcript method
            from rapidapi_transcript import RapidAPITranscript
            
            logging.info(f"RAPIDAPI: Starting transcript fetch for {youtube_url}")
            rapidapi_fetcher = RapidAPITranscript()
            transcript = rapidapi_fetcher.get_transcript(youtube_url)
            
            if transcript:
                logging.info(f"RAPIDAPI SUCCESS: Got transcript with {len(transcript)} characters")
                
                # Cache transcript if this is the demo video
                if demo_cache.is_demo_video(youtube_url):
                    demo_cache.cache_transcript(transcript)
                    logging.info("DEMO VIDEO: Transcript cached for future use")
                
                # Store coverage info for compatibility
                self.last_transcript_chars = len(transcript)
                self.last_transcript_duration = None  # RapidAPI doesn't provide duration
                self.last_video_duration = None
                
                return transcript
            else:
                logging.error("RAPIDAPI FAILED: No transcript returned")
                return None
                
        except Exception as rapidapi_error:
            logging.error(f"RAPIDAPI ERROR: {type(rapidapi_error).__name__}: {str(rapidapi_error)}")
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
