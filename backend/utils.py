import re
import unicodedata


YOUTUBE_ID_PATTERN = re.compile(
    r"(?:youtube\.com/(?:watch\?v=|embed/|shorts/|live/)|youtu\.be/)([a-zA-Z0-9_-]{11})"
)


def extract_video_id(url_or_id):
    """Extract an 11-char YouTube video ID from a URL or raw ID string."""
    value = url_or_id.strip()
    
    #Case 1 
    #check if it's already a valid yt video id 
    ## YouTube IDs are exactly 11 characters
    if re.fullmatch(r"[a-zA-Z0-9_-]{11}", value):
        return value

    # Case 2: find match/id in  regex pattern 
    match = YOUTUBE_ID_PATTERN.search(value)
    if match:
        return match.group(1)

    #Case 3: manually extract id from standard YouTube URL query parameter (?v=VIDEO_ID)
    #https://www.youtube.com/watch?v=dQw4w9WgXcQ
    v_param = re.search(r"[?&]v=([a-zA-Z0-9_-]{11})", value)
    if v_param:
        return v_param.group(1)

    # Case 4: nothing matched → invalid input
    return None


def clean_text(text):
    """Minimally clean text while preserving sentiment information."""
    if not isinstance(text, str):
        return ""

    # Normalize Unicode characters
    text = unicodedata.normalize("NFC", text)

    # Remove links
    text = re.sub(r"https?://\S+", " ", text)

    # Remove extra whitespace
    text = re.sub(r"\s+", " ", text).strip()

    return text