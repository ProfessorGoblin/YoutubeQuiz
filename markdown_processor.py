import markdown
import re

def process_markdown_content(raw_content):
    """Convert markdown content to properly formatted HTML"""
    if not raw_content:
        return ""
    
    # Initialize markdown processor with extensions
    md = markdown.Markdown(extensions=[
        'markdown.extensions.extra',
        'markdown.extensions.codehilite',
        'markdown.extensions.toc',
        'markdown.extensions.nl2br'
    ])
    
    # Clean up the content first
    cleaned_content = clean_markdown_content(raw_content)
    
    # Convert markdown to HTML
    html_content = md.convert(cleaned_content)
    
    return html_content

def clean_markdown_content(content: str) -> str:
    """Clean and format markdown content for better rendering"""
    # Remove any object references or memory addresses
    content = re.sub(r'<.*?object at 0x[0-9a-fA-F]+>', '', content)
    
    # Remove standalone numbers on their own lines (common formatting artifact)
    content = re.sub(r'^\s*\d+\s*$', '', content, flags=re.MULTILINE)
    
    # Remove duplicate numbering at start of lines (e.g., "2. 2. Text" -> "2. Text")
    content = re.sub(r'^(\s*)(\d+)\.\s*\2\.\s*', r'\1\2. ', content, flags=re.MULTILINE)
    
    # Clean up malformed list items that have numbering artifacts
    content = re.sub(r'^(\s*)(\d+)\.\s*(\d+)\s+([A-Z])', r'\1\2. \4', content, flags=re.MULTILINE)
    
    # Remove random standalone periods with numbers
    content = re.sub(r'^\s*\d+\.\s*$', '', content, flags=re.MULTILINE)
    
    # Fix spacing in numbered lists
    content = re.sub(r'^(\d+)\.\s*([A-Z])', r'\1. \2', content, flags=re.MULTILINE)
    
    # Remove lines that are just numbers followed by periods and whitespace
    content = re.sub(r'^\s*\d+\.\s*\n', '', content, flags=re.MULTILINE)
    
    # Fix multiple consecutive dashes
    content = re.sub(r'-{4,}', '---', content)
    
    # Ensure proper spacing around headers
    content = re.sub(r'(^|\n)(#{1,6})\s*([^\n]+)', r'\1\2 \3\n', content, flags=re.MULTILINE)
    
    # Fix bullet points formatting
    content = re.sub(r'^(\s*)-\s*(\*\*[^*]+\*\*)', r'\1- \2', content, flags=re.MULTILINE)
    
    # Clean up excessive line breaks but preserve paragraph structure
    content = re.sub(r'\n{3,}', '\n\n', content)
    
    # Remove trailing whitespace from lines
    content = re.sub(r'[ \t]+$', '', content, flags=re.MULTILINE)
    
    # Final cleanup of empty lines
    content = re.sub(r'\n\s*\n\s*\n', '\n\n', content)
    
    return content.strip()