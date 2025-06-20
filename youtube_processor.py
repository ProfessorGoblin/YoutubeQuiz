import re
import logging
from typing import Optional, Dict
from urllib.parse import urlparse, parse_qs
import requests
from youtube_transcript_api import YouTubeTranscriptApi
from youtube_transcript_api.proxies import WebshareProxyConfig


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

            # Try to extract title from YouTube page
            import requests
            from bs4 import BeautifulSoup

            try:
                headers = {
                    'User-Agent':
                    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
                }
                response = requests.get(youtube_url,
                                        headers=headers,
                                        timeout=10)

                if response.status_code == 200:
                    soup = BeautifulSoup(response.text, 'html.parser')

                    # Try multiple methods to extract title
                    title = None

                    # Method 1: meta property og:title
                    title_meta = soup.find('meta', property='og:title')
                    if title_meta and title_meta.get('content'):
                        title = title_meta['content']

                    # Method 2: title tag
                    if not title:
                        title_tag = soup.find('title')
                        if title_tag:
                            title = title_tag.get_text().replace(
                                ' - YouTube', '')

                    # Method 3: search for title in script tags
                    if not title:
                        for script in soup.find_all('script'):
                            if script.string and '"title":' in script.string:
                                import re
                                match = re.search(r'"title":"([^"]+)"',
                                                  script.string)
                                if match:
                                    title = match.group(1).replace(
                                        '\\u0026', '&')
                                    break

                    if title and self._is_valid_title(title):
                        logging.info(f"Extracted video title: {title}")
                        return {
                            'video_id': video_id,
                            'title': title,
                            'url': youtube_url
                        }

            except Exception as e:
                logging.warning(f"Could not extract video metadata: {str(e)}")

            # Fallback to generic title
            return {
                'video_id': video_id,
                'title': f'YouTube Video {video_id}',
                'url': youtube_url
            }

        except Exception as e:
            logging.error(f"Error getting video info: {str(e)}")
            return None

    def get_transcript(self, youtube_url: str) -> Optional[str]:
        """Extract transcript from YouTube video with production cloud IP detection"""
        try:
            video_id = self._extract_video_id(youtube_url)
            if not video_id:
                logging.error("Could not extract video ID from URL")
                return None

            # Get video info to check duration
            video_info = self.get_video_info(youtube_url)
            video_duration = video_info.get(
                'duration', 'Unknown') if video_info else 'Unknown'

            # Try to get transcript - first without proxy, then with proxy if available
            import os

            # Try without proxy first (works in development)
            try:
                transcript_list = YouTubeTranscriptApi.get_transcript(video_id)

                # Calculate transcript coverage
                if transcript_list:
                    first_timestamp = transcript_list[0]['start']
                    last_entry = transcript_list[-1]
                    last_timestamp = last_entry['start'] + last_entry.get(
                        'duration', 0)
                    transcript_duration = last_timestamp - first_timestamp

                    logging.info(
                        f"Transcript coverage: {transcript_duration:.1f}s, Video duration: {video_duration}"
                    )
                    logging.info(f"Transcript entries: {len(transcript_list)}")

                    # Calculate coverage percentage if video duration is available
                    if video_duration != 'Unknown' and isinstance(
                            video_duration, (int, float)):
                        coverage_percent = (transcript_duration /
                                            video_duration) * 100
                        logging.info(
                            f"Transcript coverage: {coverage_percent:.1f}% of video duration"
                        )

                # Combine all transcript entries into a single text
                transcript_text = " ".join(
                    [entry['text'] for entry in transcript_list])

                # Clean up the transcript
                transcript_text = transcript_text.replace('\n', ' ').strip()

                # Count words and estimate tokens
                word_count = len(transcript_text.split())
                estimated_tokens = int(
                    word_count * 1.3)  # Rough estimate: 1 token ≈ 0.75 words

                logging.info(
                    f"Successfully extracted transcript for video {video_id}")
                logging.info(
                    f"Transcript stats: {len(transcript_text)} chars, {word_count} words, ~{estimated_tokens} tokens"
                )

                # Store coverage info for later use (stored as instance variables)
                self.last_transcript_duration = transcript_duration
                self.last_transcript_chars = len(transcript_text)
                self.last_video_duration = video_duration if isinstance(
                    video_duration, (int, float)) else None

                return transcript_text

            except Exception as transcript_error:
                error_message = str(transcript_error)
                logging.warning(
                    f"Could not get transcript for video {video_id}: {error_message}"
                )

                # Check for API rate limit errors
                if "too many requests" in error_message.lower(
                ) or "rate limit" in error_message.lower(
                ) or "quota" in error_message.lower():
                    raise Exception(
                        "API limit hit. Please try after 10 minutes")

                # Try with proxy if available and direct access failed
                # TODO: Replace these with your actual Webshare proxy credentials
                proxy_username = "wqjjlzit"  # Replace with your username
                proxy_password = "3181l6mw8z9o"  # Replace with your password

                if proxy_username and proxy_password:
                    try:
                        proxy_config = WebshareProxyConfig(
                            proxy_username=proxy_username,
                            proxy_password=proxy_password)
                        logging.info(
                            "Attempting transcript fetch with proxy...")
                        transcript_list = YouTubeTranscriptApi.get_transcript(
                            video_id, proxies=proxy_config)
                        logging.info(
                            "Successfully retrieved transcript using proxy")
                    except Exception as proxy_error:
                        logging.error(f"Proxy attempt failed: {proxy_error}")
                        # Continue to auto-generated captions fallback
                        pass

                # Try to get auto-generated captions in different languages
                try:
                    transcript_list = YouTubeTranscriptApi.list_transcripts(
                        video_id)

                    # Try to find English transcript first
                    for transcript in transcript_list:
                        if transcript.language_code.startswith('en'):
                            transcript_data = transcript.fetch()

                            # Calculate coverage for auto-generated transcript
                            if transcript_data:
                                first_timestamp = transcript_data[0]['start']
                                last_entry = transcript_data[-1]
                                last_timestamp = last_entry[
                                    'start'] + last_entry.get('duration', 0)
                                transcript_duration = last_timestamp - first_timestamp

                                logging.info(
                                    f"Auto-generated transcript coverage: {transcript_duration:.1f}s, Entries: {len(transcript_data)}"
                                )
                                if video_duration != 'Unknown' and isinstance(
                                        video_duration, (int, float)):
                                    coverage_percent = (transcript_duration /
                                                        video_duration) * 100
                                    logging.info(
                                        f"Auto-generated transcript coverage: {coverage_percent:.1f}% of video duration"
                                    )

                            transcript_text = " ".join(
                                [entry['text'] for entry in transcript_data])
                            transcript_text = transcript_text.replace(
                                '\n', ' ').strip()

                            # Count words and estimate tokens for auto-generated
                            word_count = len(transcript_text.split())
                            estimated_tokens = int(word_count * 1.3)
                            logging.info(
                                f"Auto-generated transcript stats: {len(transcript_text)} chars, {word_count} words, ~{estimated_tokens} tokens"
                            )

                            logging.info(
                                f"Successfully extracted auto-generated English transcript for video {video_id}"
                            )
                            return transcript_text

                    # If no English, try the first available transcript
                    for transcript in transcript_list:
                        transcript_data = transcript.fetch()
                        transcript_text = " ".join(
                            [entry['text'] for entry in transcript_data])
                        transcript_text = transcript_text.replace('\n',
                                                                  ' ').strip()
                        logging.info(
                            f"Successfully extracted transcript in {transcript.language} for video {video_id}"
                        )
                        return transcript_text

                except Exception as list_error:
                    error_message = str(list_error)
                    logging.error(
                        f"Could not list transcripts for video {video_id}: {error_message}"
                    )

                    # Check for API rate limit errors in fallback attempt
                    if "too many requests" in error_message.lower(
                    ) or "rate limit" in error_message.lower(
                    ) or "quota" in error_message.lower():
                        raise Exception(
                            "API limit hit. Please try after 10 minutes")

                    return None

        except Exception as e:
            logging.error(f"Error getting transcript: {str(e)}")
            return None

    def _is_valid_title(self, title: str) -> bool:
        """Validate if extracted title is actually a valid video title"""
        if not title or len(title.strip()) < 3:
            return False

        # Filter out common non-title patterns
        invalid_patterns = [
            r'^\d+(\.\d+)?[KMB]?$',  # Numbers like "22", "1.8K", "5M"
            r'^\d+$',  # Pure numbers
            r'^[KMB]\d+$',  # Patterns like "K22", "M5"
            r'^\d+:\d+$',  # Time patterns like "5:30"
            r'^views?$',  # Just "view" or "views"
            r'^like[ds]?$',  # "like", "liked", "likes"
            r'^subscribe[ds]?$',  # Subscribe variations
        ]

        title_clean = title.strip()
        for pattern in invalid_patterns:
            if re.match(pattern, title_clean, re.IGNORECASE):
                return False

        return True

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
                r'youtube\.com\/watch\?.*v=', r'youtu\.be\/'
            ]

            return any(re.search(pattern, url) for pattern in youtube_patterns)

        except Exception as e:
            logging.error(f"Error validating URL: {str(e)}")
            return False
