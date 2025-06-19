#!/usr/bin/env python3
import os
import requests
import time

def test_additional_models():
    """Test gemini-2.0-flash-preview-image-generation and gemini-2.0-flash"""
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        print("ERROR: GEMINI_API_KEY not found")
        return
    
    youtube_url = "https://www.youtube.com/watch?v=x-8pBqWiTzk"
    
    # Test the additional models
    models = [
        "gemini-2.0-flash-preview-image-generation",
        "gemini-2.0-flash"
    ]
    
    request_body = {
        "contents": [{
            "parts": [
                {
                    "file_data": {
                        "file_uri": youtube_url
                    }
                },
                {
                    "text": "What is the main topic of this video? Answer in 1-2 sentences."
                }
            ]
        }]
    }
    
    results = {}
    
    for model in models:
        print(f"\n{'='*60}")
        print(f"Testing: {model}")
        print(f"Start time: {time.strftime('%H:%M:%S')}")
        print(f"{'='*60}")
        
        # First try basic text to see if model exists
        basic_test = {
            "contents": [{
                "parts": [{
                    "text": "Hello, can you respond?"
                }]
            }]
        }
        
        try:
            print("Testing basic functionality...")
            response = requests.post(
                f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}",
                json=basic_test,
                headers={"Content-Type": "application/json"},
                timeout=10
            )
            
            if response.status_code == 200:
                print(f"✅ {model} exists and works for text")
            else:
                error_info = response.json() if response.text else {}
                error_msg = error_info.get('error', {}).get('message', 'Unknown error')
                print(f"❌ {model} basic test failed: {error_msg}")
                results[model] = f"Model not available: {error_msg}"
                continue
                
        except Exception as e:
            print(f"❌ {model} basic test error: {e}")
            results[model] = f"Basic test failed: {e}"
            continue
        
        # Now try video analysis
        print("Testing video analysis...")
        start_time = time.time()
        
        try:
            response = requests.post(
                f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}",
                json=request_body,
                headers={"Content-Type": "application/json"},
                timeout=120  # 2 minute timeout
            )
            
            elapsed = time.time() - start_time
            print(f"Response after {elapsed:.1f}s: Status {response.status_code}")
            
            if response.status_code == 200:
                result = response.json()
                if 'candidates' in result and result['candidates']:
                    text = result['candidates'][0]['content']['parts'][0]['text']
                    print(f"✅ SUCCESS with {model}!")
                    print(f"Response: {text[:200]}...")
                    print(f"Processing time: {elapsed:.1f}s ({elapsed/60:.1f}m)")
                    results[model] = f"SUCCESS - {elapsed:.1f}s"
                else:
                    print(f"❌ No candidates: {result}")
                    results[model] = "No candidates in response"
            else:
                try:
                    error_info = response.json()
                    error_msg = error_info.get('error', {}).get('message', 'Unknown error')
                    print(f"❌ ERROR {response.status_code}: {error_msg}")
                    results[model] = f"Error {response.status_code}: {error_msg}"
                except:
                    print(f"❌ ERROR {response.status_code}: {response.text}")
                    results[model] = f"Error {response.status_code}"
                    
        except requests.Timeout:
            elapsed = time.time() - start_time
            print(f"⏰ Timeout after {elapsed:.1f}s")
            results[model] = f"Timeout after {elapsed:.1f}s"
            
        except Exception as e:
            elapsed = time.time() - start_time
            print(f"❌ Error after {elapsed:.1f}s: {e}")
            results[model] = f"Error: {e}"
        
        print(f"Finished {model} at: {time.strftime('%H:%M:%S')}")
    
    return results

if __name__ == "__main__":
    print("Testing additional Gemini models for video analysis")
    print("Models to test:")
    print("- gemini-2.0-flash-preview-image-generation")
    print("- gemini-2.0-flash")
    
    results = test_additional_models()
    
    print(f"\n{'='*60}")
    print("FINAL RESULTS:")
    print(f"{'='*60}")
    
    for model, result in results.items():
        print(f"{model}: {result}")
    
    # Check if any worked
    successful_models = [model for model, result in results.items() if "SUCCESS" in result]
    
    if successful_models:
        print(f"\n🎉 Working models: {successful_models}")
    else:
        print(f"\n❌ No models completed video analysis within 2 minutes")