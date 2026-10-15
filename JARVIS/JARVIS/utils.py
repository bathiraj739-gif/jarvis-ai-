"""Helper functions for safe text handling and logging."""

def safe_text_for_log(text: str) -> str:
    """Convert text to safe ASCII for logging/printing while preserving original for processing.
    
    This prevents Windows console crashes from Unicode characters while keeping
    the original text intact for AI processing and TTS.
    """
    if text is None:
        return "None"
    try:
        return text.encode('ascii', errors='ignore').decode('ascii')
    except:
        return "[unicode text]"
