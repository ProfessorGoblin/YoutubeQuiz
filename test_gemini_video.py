#!/usr/bin/env python3
"""
Quick test of Gemini's video analysis capability with YouTube URLs
"""
import os
import requests
import json

def test_gemini_video_analysis():
    """Test if Gemini can analyze YouTube videos directly"""
    try:
        # Get API key
        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key:
            print("ERROR: GEMINI_API_KEY not found")
            return False
        
        # Test YouTube URL
        youtube_url = "https://www.youtube.com/watch?v=LP5OCa20Zpg"
        
        print(f"Testing Gemini video analysis with: {youtube_url}")
        
        # Method 1: Try direct REST API call with file_data
        print("\n=== Method 1: REST API with file_data ===")
        try:
            request_body = {
                "contents": [{
                    "parts": [
                        {
                            "file_data": {
                                "file_uri": youtube_url
                            }
                        },
                        {
                            "text": "Transcribe the first 2 minutes of this video, giving timestamps for salient events."
                        }
                    ]
                }]
            }
            
            response = requests.post(
                f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash-exp:generateContent?key={api_key}",
                json=request_body,
                headers={"Content-Type": "application/json"},
                timeout=30
            )
            
            print(f"Status Code: {response.status_code}")
            
            if response.status_code == 200:
                result = response.json()
                if 'candidates' in result and result['candidates']:
                    text_content = result['candidates'][0]['content']['parts'][0]['text']
                    print("SUCCESS: Gemini responded to file_data REST API")
                    print(f"Response length: {len(text_content)} characters")
                    print(f"Response preview: {text_content[:200]}...")
                else:
                    print("FAILED: No candidates in response")
                    print(f"Response: {result}")
            else:
                print(f"FAILED: HTTP {response.status_code}")
                print(f"Error: {response.text}")
                
        except Exception as e:
            print(f"FAILED: Error with REST API: {e}")
        
        # Method 2: Try direct URL in text prompt
        print("\n=== Method 2: URL in text prompt ===")
        try:
            request_body = {
                "contents": [{
                    "parts": [{
                        "text": f"Analyze this YouTube video: {youtube_url}\n\nProvide a brief transcript of the first 2 minutes."
                    }]
                }]
            }
            
            response = requests.post(
                f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash-exp:generateContent?key={api_key}",
                json=request_body,
                headers={"Content-Type": "application/json"},
                timeout=30
            )
            
            print(f"Status Code: {response.status_code}")
            
            if response.status_code == 200:
                result = response.json()
                if 'candidates' in result and result['candidates']:
                    text_content = result['candidates'][0]['content']['parts'][0]['text']
                    print("SUCCESS: Gemini responded to URL in text")
                    print(f"Response length: {len(text_content)} characters")
                    print(f"Response preview: {text_content[:200]}...")
                else:
                    print("FAILED: No candidates in response")
                    print(f"Response: {result}")
            else:
                print(f"FAILED: HTTP {response.status_code}")
                print(f"Error: {response.text}")
                
        except Exception as e:
            print(f"FAILED: Error with text prompt: {e}")
            
        return True
        
    except Exception as e:
        print(f"CRITICAL ERROR: {e}")
        return False

if __name__ == "__main__":
    print("Testing Gemini Video Analysis Capabilities")
    print("=" * 50)
    test_gemini_video_analysis()