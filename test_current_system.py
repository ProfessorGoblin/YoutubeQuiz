#!/usr/bin/env python3
"""
Test the current working system without proxy
"""
from youtube_processor import YouTubeProcessor

def test_current_functionality():
    """Test current working transcript functionality"""
    
    print("=== Testing Current System (No Proxy) ===")
    
    processor = YouTubeProcessor()
    
    # Test video that worked in logs
    test_url = "https://www.youtube.com/watch?v=LP5OCa20Zpg"
    
    print(f"Testing with: {test_url}")
    print(f"Proxy enabled: {bool(processor.proxy_config)}")
    
    # Test transcript fetching
    transcript = processor.get_transcript(test_url)
    
    if transcript:
        print(f"✅ SUCCESS: Transcript length: {len(transcript)} characters")
        print(f"First 200 chars: {transcript[:200]}...")
        return True
    else:
        print("❌ FAILED: No transcript returned")
        return False

if __name__ == "__main__":
    success = test_current_functionality()
    exit(0 if success else 1)