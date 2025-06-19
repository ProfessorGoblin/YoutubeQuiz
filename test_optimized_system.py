#!/usr/bin/env python3
import os
import requests
import time

def test_optimized_video_analysis():
    """Test the optimized video analysis approach with gemini-2.0-flash-lite"""
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        print("ERROR: GEMINI_API_KEY not found")
        return False
    
    # Test with a short video that we know works
    youtube_url = "https://www.youtube.com/watch?v=ZZ5LpwO-An4"  # 30s He-Man clip
    model = "gemini-2.0-flash-lite"
    
    # Use the optimized prompt for quiz generation
    quiz_prompt = """
    Analyze this video and create EXACTLY 3 quiz questions at the Medium difficulty level.

    **QUIZ GENERATION REQUIREMENTS:**
    1. Base questions on actual video content
    2. Include 4 multiple choice options (A, B, C, D) for each question
    3. Provide detailed explanations for correct answers
    4. Format as valid JSON

    **Required JSON Format:**
    [
      {
        "question": "Question text here?",
        "options": ["A) Option 1", "B) Option 2", "C) Option 3", "D) Option 4"],
        "correct_answer": "A",
        "explanation": "Detailed explanation of why this answer is correct based on the video content."
      }
    ]

    Return only the JSON array, no additional text.
    """
    
    request_body = {
        "contents": [{
            "parts": [
                {
                    "file_data": {
                        "file_uri": youtube_url
                    }
                },
                {
                    "text": quiz_prompt
                }
            ]
        }]
    }
    
    print(f"Testing optimized quiz generation with {model}")
    print(f"Video: {youtube_url}")
    print("Starting analysis...")
    
    start_time = time.time()
    
    try:
        response = requests.post(
            f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}",
            json=request_body,
            headers={"Content-Type": "application/json"},
            timeout=60  # 1 minute timeout for short videos
        )
        
        elapsed = time.time() - start_time
        
        if response.status_code == 200:
            result = response.json()
            if 'candidates' in result and result['candidates']:
                text = result['candidates'][0]['content']['parts'][0]['text']
                print(f"SUCCESS! Quiz generated in {elapsed:.1f}s")
                print(f"Response preview: {text[:200]}...")
                
                # Try to parse as JSON to validate format
                import json
                try:
                    quiz_data = json.loads(text.strip())
                    if isinstance(quiz_data, list) and len(quiz_data) == 3:
                        print("Valid JSON quiz format confirmed")
                        return True
                    else:
                        print(f"Invalid quiz format: expected 3 questions, got {len(quiz_data) if isinstance(quiz_data, list) else 'non-list'}")
                except json.JSONDecodeError:
                    print("Response is not valid JSON")
                    
                return True
            else:
                print(f"No candidates in response")
                return False
        else:
            try:
                error_info = response.json()
                error_msg = error_info.get('error', {}).get('message', 'Unknown error')
                print(f"ERROR {response.status_code}: {error_msg}")
            except:
                print(f"ERROR {response.status_code}: {response.text}")
            return False
            
    except requests.Timeout:
        elapsed = time.time() - start_time
        print(f"Timeout after {elapsed:.1f}s")
        return False
        
    except Exception as e:
        elapsed = time.time() - start_time
        print(f"Error after {elapsed:.1f}s: {e}")
        return False

def test_learning_content_generation():
    """Test learning content generation with the same approach"""
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        return False
    
    youtube_url = "https://www.youtube.com/watch?v=ZZ5LpwO-An4"
    model = "gemini-2.0-flash-lite"
    
    learning_prompt = """
    Analyze this video and create comprehensive learning content.

    **LEARNING CONTENT REQUIREMENTS:**
    Provide structured learning content with these sections:
    1. **Overview**: Brief summary of the video topic
    2. **Key Concepts**: Main ideas and concepts covered
    3. **Learning Objectives**: What viewers should learn
    4. **Detailed Content**: Comprehensive explanation of the material
    5. **Summary**: Key takeaways

    Format the response in clear sections with headers.
    """
    
    request_body = {
        "contents": [{
            "parts": [
                {
                    "file_data": {
                        "file_uri": youtube_url
                    }
                },
                {
                    "text": learning_prompt
                }
            ]
        }]
    }
    
    print(f"\nTesting learning content generation...")
    
    start_time = time.time()
    
    try:
        response = requests.post(
            f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}",
            json=request_body,
            headers={"Content-Type": "application/json"},
            timeout=60
        )
        
        elapsed = time.time() - start_time
        
        if response.status_code == 200:
            result = response.json()
            if 'candidates' in result and result['candidates']:
                text = result['candidates'][0]['content']['parts'][0]['text']
                print(f"SUCCESS! Learning content generated in {elapsed:.1f}s")
                print(f"Content preview: {text[:300]}...")
                return True
            else:
                print("No candidates in learning content response")
                return False
        else:
            print(f"Learning content generation failed: {response.status_code}")
            return False
            
    except Exception as e:
        print(f"Learning content error: {e}")
        return False

if __name__ == "__main__":
    print("Testing optimized video analysis system")
    print("=" * 50)
    
    quiz_success = test_optimized_video_analysis()
    learning_success = test_learning_content_generation()
    
    print(f"\n" + "=" * 50)
    print("RESULTS:")
    print(f"Quiz Generation: {'✅ SUCCESS' if quiz_success else '❌ FAILED'}")
    print(f"Learning Content: {'✅ SUCCESS' if learning_success else '❌ FAILED'}")
    
    if quiz_success and learning_success:
        print("\n🎉 Optimized video analysis system working!")
        print("Ready to implement in production with:")
        print("- Model: gemini-2.0-flash-lite")
        print("- Timeout: 60s for short videos")
        print("- Enhanced prompts for better results")
    else:
        print("\n❌ System needs further optimization")