import re

def extract_id_from_url(url):
    """
    Extracts the Google Drive file ID from a URL or returns the input if it looks like an ID.
    """
    # Regex for Drive IDs (alphanumeric, -, _, length usually 33+)
    id_pattern = r'[a-zA-Z0-9-_]{25,}'
    
    # Check for direct ID match first (if user pasted an ID)
    if re.fullmatch(id_pattern, url):
        return url

    # Patterns for different Drive URLs (Order matters: Check specific /e/ first)
    patterns = [
        r'/d/e/([a-zA-Z0-9-_]+)', # Published to web
        r'/file/d/([a-zA-Z0-9-_]+)',
        r'/document/d/([a-zA-Z0-9-_]+)',
        r'/spreadsheets/d/([a-zA-Z0-9-_]+)',
        r'/presentation/d/([a-zA-Z0-9-_]+)',
        r'/forms/d/([a-zA-Z0-9-_]+)',
        r'id=([a-zA-Z0-9-_]+)'
    ]
    
    for pattern in patterns:
        match = re.search(pattern, url)
        if match:
            return match.group(1)
            
    return None

def is_valid_drive_url(url):
    return extract_id_from_url(url) is not None

def generate_blocking_patterns(doc_id):
    """
    Generates a list of wildcard patterns to block a specific Doc ID across various domains.
    Chrome URL Blacklist format: [scheme://][.]host[:port][/path][@query]
    """
    # We want to catch:
    # docs.google.com/document/d/ID
    # drive.google.com/file/d/ID
    # And variations.
    
    # Chrome URL Blacklist does NOT support wildcards in the path.
    # It checks as a prefix match.
    # So 'docs.google.com/document/d/ID' blocks '.../d/ID/edit', etc.
    patterns = [
        f"https://drive.google.com/file/d/{doc_id}",
        
        # Standard Links
        f"https://docs.google.com/document/d/{doc_id}",
        f"https://docs.google.com/spreadsheets/d/{doc_id}",
        f"https://docs.google.com/presentation/d/{doc_id}",
        f"https://docs.google.com/forms/d/{doc_id}",
        
        # Published Links (/d/e/)
        f"https://docs.google.com/document/d/e/{doc_id}",
        f"https://docs.google.com/spreadsheets/d/e/{doc_id}",
        f"https://docs.google.com/presentation/d/e/{doc_id}",
        f"https://docs.google.com/forms/d/e/{doc_id}"
    ]
    return patterns
