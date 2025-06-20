#!/usr/bin/env python3
"""
Test script to verify demo video caching functionality
"""

import sys
import os
sys.path.append('.')

from demo_video_cache import DemoVideoCache

def test_demo_cache():
    """Test the demo video caching system"""
    print("Testing Demo Video Cache System")
    print("=" * 50)
    
    cache = DemoVideoCache()
    demo_url = "https://www.youtube.com/watch?v=LP5OCa20Zpg"
    
    # Test if demo video is recognized
    print(f"Demo video URL: {demo_url}")
    print(f"Is demo video: {cache.is_demo_video(demo_url)}")
    print()
    
    # Check cache status
    status = cache.get_cache_status()
    print("Cache Status:")
    for content_type, exists in status.items():
        print(f"  {content_type}: {'✓ Cached' if exists else '✗ Missing'}")
    print()
    
    # Test transcript cache
    transcript = cache.get_cached_transcript()
    if transcript:
        print(f"Transcript: {len(transcript)} characters cached")
        print(f"First 100 chars: {transcript[:100]}...")
    else:
        print("Transcript: Not cached")
    print()
    
    # Test learning content cache
    learning = cache.get_cached_learning_content()
    if learning:
        print(f"Learning content: Cached with {len(learning)} sections")
        if isinstance(learning, dict):
            for key in learning.keys():
                print(f"  - {key}")
    else:
        print("Learning content: Not cached")
    print()
    
    # Test quiz cache for all difficulties
    difficulties = ['easy', 'medium', 'hard', 'advanced']
    print("Quiz Cache Status:")
    for difficulty in difficulties:
        quiz = cache.get_cached_quiz(difficulty)
        if quiz:
            print(f"  {difficulty.capitalize()}: ✓ {len(quiz)} questions cached")
        else:
            print(f"  {difficulty.capitalize()}: ✗ Not cached")
    print()
    
    print("Cache Test Complete!")

if __name__ == "__main__":
    test_demo_cache()