#!/usr/bin/env python3
"""
Test RapidAPI transcript fetching
"""
from rapidapi_transcript import RapidAPITranscript

def test_rapidapi():
    """Test RapidAPI transcript functionality"""
    
    print("=== Testing RapidAPI Transcript ===")
    
    fetcher = RapidAPITranscript()
    
    # Test with the video that was working before
    test_url = "https://www.youtube.com/watch?v=ZacjOVVgoLY"
    
    print(f"Testing RapidAPI with: {test_url}")
    
    transcript = fetcher.get_transcript(test_url)
    
    if transcript:
        print(f"✅ SUCCESS: RapidAPI transcript length: {len(transcript)} characters")
        print(f"First 200 chars: {transcript[:200]}...")
        return True
    else:
        print("❌ FAILED: RapidAPI returned no transcript")
        return False

if __name__ == "__main__":
    success = test_rapidapi()
    exit(0 if success else 1)