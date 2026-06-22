from youtube_transcript_api import YouTubeTranscriptApi
from youtube_transcript_api._errors import (
    CouldNotRetrieveTranscript,
    NoTranscriptFound,
    TranscriptsDisabled,
    VideoUnavailable,
    YouTubeTranscriptApiException,
)

MAX_TRANSCRIPT_CHARS = 2000

_transcript_api = YouTubeTranscriptApi()


def get_transcript_text(video_id):
    """Fetch video transcript text. Returns empty string if unavailable."""
    try:
        transcript = _transcript_api.fetch(video_id)
        text = " ".join(snippet.text for snippet in transcript)
        return text[:MAX_TRANSCRIPT_CHARS]

    except (
        NoTranscriptFound,
        TranscriptsDisabled,
        VideoUnavailable,
        CouldNotRetrieveTranscript,
        YouTubeTranscriptApiException,
    ):
        return ""
