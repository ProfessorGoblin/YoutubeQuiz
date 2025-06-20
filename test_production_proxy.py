#!/usr/bin/env python3
"""
Test the actual production proxy configuration used by YouTubeProcessor
"""
import os
from youtube_processor import YouTubeProcessor

def test_production_proxy():
    """Test the actual proxy configuration used in production"""
    
    print("=== Testing Production Proxy Configuration ===")
    
    # Initialize the processor (this will set up proxy config)
    processor = YouTubeProcessor()
    
    print(f"Proxy config initialized: {bool(processor.proxy_config)}")
    print(f"Proxy config type: {type(processor.proxy_config)}")
    
    if processor.proxy_config:
        print("Testing transcript fetch with production proxy...")
        try:
            # Test with a known working video
            transcript = processor.get_transcript("https://www.youtube.com/watch?v=dQw4w9WgXcQ")
            if transcript:
                print(f"✅ SUCCESS: Transcript fetched successfully")
                print(f"Transcript length: {len(transcript)} characters")
                print(f"First 100 chars: {transcript[:100]}...")
                return True
            else:
                print("❌ FAILED: Transcript returned None")
                return False
        except Exception as e:
            print(f"❌ FAILED: {type(e).__name__}: {str(e)}")
            return False
    else:
        print("❌ No proxy configuration available")
        return False

if __name__ == "__main__":
    success = test_production_proxy()
    exit(0 if success else 1)