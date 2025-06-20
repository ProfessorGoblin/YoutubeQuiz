"""
Demo video caching system
Caches transcript and quiz data specifically for the demo video LP5OCa20Zpg
"""
import os
import json
import logging
from typing import Optional, Dict, List

class DemoVideoCache:
    def __init__(self):
        """Initialize demo video cache"""
        self.demo_video_id = "LP5OCa20Zpg"
        self.demo_video_url = "https://www.youtube.com/watch?v=LP5OCa20Zpg"
        self.cache_dir = "demo_cache"
        
        # Create cache directory if it doesn't exist
        if not os.path.exists(self.cache_dir):
            os.makedirs(self.cache_dir)
            
        logging.info("DemoVideoCache initialized for video LP5OCa20Zpg")
    
    def is_demo_video(self, youtube_url: str) -> bool:
        """Check if the given URL is the demo video"""
        return self.demo_video_id in youtube_url
    
    def get_cached_transcript(self) -> Optional[str]:
        """Get cached transcript for demo video"""
        cache_file = os.path.join(self.cache_dir, "transcript.txt")
        
        try:
            if os.path.exists(cache_file):
                with open(cache_file, 'r', encoding='utf-8') as f:
                    transcript = f.read()
                logging.info(f"DEMO CACHE: Loaded cached transcript ({len(transcript)} chars)")
                return transcript
            else:
                logging.info("DEMO CACHE: No cached transcript found")
                return None
        except Exception as e:
            logging.error(f"DEMO CACHE: Error loading transcript - {e}")
            return None
    
    def cache_transcript(self, transcript: str) -> bool:
        """Cache transcript for demo video"""
        cache_file = os.path.join(self.cache_dir, "transcript.txt")
        
        try:
            with open(cache_file, 'w', encoding='utf-8') as f:
                f.write(transcript)
            logging.info(f"DEMO CACHE: Cached transcript ({len(transcript)} chars)")
            return True
        except Exception as e:
            logging.error(f"DEMO CACHE: Error caching transcript - {e}")
            return False
    
    def get_cached_quiz(self, difficulty: str) -> Optional[List[Dict]]:
        """Get cached quiz for demo video"""
        cache_file = os.path.join(self.cache_dir, f"quiz_{difficulty.lower()}.json")
        
        try:
            if os.path.exists(cache_file):
                with open(cache_file, 'r', encoding='utf-8') as f:
                    quiz_data = json.load(f)
                logging.info(f"DEMO CACHE: Loaded cached {difficulty} quiz ({len(quiz_data)} questions)")
                return quiz_data
            else:
                logging.info(f"DEMO CACHE: No cached {difficulty} quiz found")
                return None
        except Exception as e:
            logging.error(f"DEMO CACHE: Error loading {difficulty} quiz - {e}")
            return None
    
    def cache_quiz(self, difficulty: str, quiz_data: List[Dict]) -> bool:
        """Cache quiz for demo video"""
        cache_file = os.path.join(self.cache_dir, f"quiz_{difficulty.lower()}.json")
        
        try:
            with open(cache_file, 'w', encoding='utf-8') as f:
                json.dump(quiz_data, f, indent=2, ensure_ascii=False)
            logging.info(f"DEMO CACHE: Cached {difficulty} quiz ({len(quiz_data)} questions)")
            return True
        except Exception as e:
            logging.error(f"DEMO CACHE: Error caching {difficulty} quiz - {e}")
            return False
    
    def get_cached_learning_content(self) -> Optional[Dict]:
        """Get cached learning content for demo video"""
        cache_file = os.path.join(self.cache_dir, "learning_content.json")
        
        try:
            if os.path.exists(cache_file):
                with open(cache_file, 'r', encoding='utf-8') as f:
                    learning_data = json.load(f)
                logging.info("DEMO CACHE: Loaded cached learning content")
                return learning_data
            else:
                logging.info("DEMO CACHE: No cached learning content found")
                return None
        except Exception as e:
            logging.error(f"DEMO CACHE: Error loading learning content - {e}")
            return None
    
    def cache_learning_content(self, learning_data: Dict) -> bool:
        """Cache learning content for demo video"""
        cache_file = os.path.join(self.cache_dir, "learning_content.json")
        
        try:
            with open(cache_file, 'w', encoding='utf-8') as f:
                json.dump(learning_data, f, indent=2, ensure_ascii=False)
            logging.info("DEMO CACHE: Cached learning content")
            return True
        except Exception as e:
            logging.error(f"DEMO CACHE: Error caching learning content - {e}")
            return False
    
    def clear_cache(self) -> bool:
        """Clear all cached data for demo video"""
        try:
            cache_files = [
                "transcript.txt",
                "quiz_easy.json",
                "quiz_medium.json", 
                "quiz_hard.json",
                "quiz_advanced.json",
                "learning_content.json"
            ]
            
            cleared_count = 0
            for cache_file in cache_files:
                file_path = os.path.join(self.cache_dir, cache_file)
                if os.path.exists(file_path):
                    os.remove(file_path)
                    cleared_count += 1
            
            logging.info(f"DEMO CACHE: Cleared {cleared_count} cache files")
            return True
        except Exception as e:
            logging.error(f"DEMO CACHE: Error clearing cache - {e}")
            return False
    
    def get_cache_status(self) -> Dict:
        """Get cache status for demo video"""
        cache_files = {
            "transcript": "transcript.txt",
            "quiz_easy": "quiz_easy.json",
            "quiz_medium": "quiz_medium.json",
            "quiz_hard": "quiz_hard.json", 
            "quiz_advanced": "quiz_advanced.json",
            "learning_content": "learning_content.json"
        }
        
        status = {}
        for cache_type, filename in cache_files.items():
            file_path = os.path.join(self.cache_dir, filename)
            status[cache_type] = {
                "cached": os.path.exists(file_path),
                "size": os.path.getsize(file_path) if os.path.exists(file_path) else 0
            }
        
        return status