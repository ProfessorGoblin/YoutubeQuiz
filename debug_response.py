#!/usr/bin/env python3
import sys
sys.path.append('.')
import logging

# Test the specific response processing that's failing
logging.basicConfig(level=logging.INFO)

try:
    from quiz_generator import QuizGenerator
    
    # Create a mock response like what Gemini returns
    class MockResponse:
        def __init__(self, text):
            self.text = text
    
    # Use actual Gemini response format
    mock_text = '''```json
{
  "questions": [
    {
      "question": "What is the main promise repeatedly made throughout the song?",
      "options": {
        "A": "Never to give up, let down, run around and desert",
        "B": "To always be truthful",
        "C": "To commit long-term",
        "D": "To put others first"
      },
      "correct_answer": "A",
      "explanation": "The song repeatedly promises never to give up, let down, run around and desert, make cry, say goodbye, or tell a lie."
    }
  ]
}
```'''
    
    mock_response = MockResponse(mock_text)
    
    generator = QuizGenerator()
    result = generator._process_and_validate_response(mock_response)
    
    print(f'Processing result: {result}')
    if result:
        print(f'SUCCESS: Processed {len(result)} questions')
        print(f'First question: {result[0].get("question", "No question")}')
    else:
        print('FAILED: Processing returned None')
        
except Exception as e:
    print(f'Processing error: {e}')
    import traceback
    traceback.print_exc()