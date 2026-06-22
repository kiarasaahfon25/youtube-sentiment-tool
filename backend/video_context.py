from utils import clean_text
from transcript_api import get_transcript_text


def build_video_context(video):
    """Build text context from title, description, and transcript for relevance embeddings."""
    parts = [
        video.get("title", ""),
        video.get("description", ""),
    ]

    transcript = get_transcript_text(video["video_id"])
    if transcript:
        parts.append(transcript)

    return clean_text(" ".join(parts))
