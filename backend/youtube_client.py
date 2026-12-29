"""Shared YouTube client. Turns YouTube failures into errors the user can act on."""
import json
import logging
import os
import ssl
from functools import lru_cache

import httplib2
from dotenv import load_dotenv
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

load_dotenv()

logger = logging.getLogger("uvicorn.error")


class YouTubeError(Exception):
    """A YouTube failure with an HTTP status and a message that is safe to show users."""

    def __init__(self, status_code, message):
        super().__init__(message)
        self.status_code = status_code
        self.message = message


BAD_KEY = (500, "YouTube rejected the backend's API key. Check YT_API_KEY in the .env file, then restart the backend.")
MISSING_KEY = (500, "No YouTube API key is set. Add YT_API_KEY to the .env file, then restart the backend.")
API_BLOCKED = (500, "The backend's API key isn't allowed to use the YouTube Data API. Enable the API and check the key's restrictions in Google Cloud Console.")
QUOTA = (503, "The daily YouTube API quota is used up. It resets at midnight Pacific Time.")
RATE_LIMIT = (503, "Too many YouTube requests at once. Wait a minute, then try again.")
UNREACHABLE = (502, "Couldn't reach YouTube. Check the backend's internet connection, then try again.")
UNAVAILABLE = (502, "YouTube is having problems right now. Try again in a few minutes.")
UNEXPECTED = (502, "YouTube returned an unexpected error. Try again later.")

ERRORS_BY_REASON = {
    "commentsDisabled": (403, "Comments are turned off for this video."),
    "videoNotFound": (404, "This video doesn't exist or is no longer available."),
    "forbidden": (403, "YouTube doesn't allow access to this video's comments. It may be private."),
    "quotaExceeded": QUOTA,
    "dailyLimitExceeded": QUOTA,
    "rateLimitExceeded": RATE_LIMIT,
    "userRateLimitExceeded": RATE_LIMIT,
    "keyInvalid": BAD_KEY,
    "keyExpired": BAD_KEY,
    "accessNotConfigured": API_BLOCKED,
    "ipRefererBlocked": API_BLOCKED,
}


@lru_cache(maxsize=1)
def get_client():
    api_key = os.getenv("YT_API_KEY")
    if not api_key:
        raise YouTubeError(*MISSING_KEY)
    return build("youtube", "v3", developerKey=api_key)


def _reason_and_message(error):
    """Read YouTube's error code and text from the response body."""
    try:
        body = json.loads(error.content)["error"]
        details = body.get("errors") or [{}]
        return details[0].get("reason", ""), body.get("message", "")
    except (ValueError, KeyError, TypeError, AttributeError):
        return "", ""


def _translate(error):
    status = int(error.resp.status)
    reason, message = _reason_and_message(error)
    # Don't log the exception itself: its text includes the request URL, which contains the API key
    logger.warning("YouTube API error: status=%s reason=%s", status, reason or "unknown")

    if reason in ERRORS_BY_REASON:
        return YouTubeError(*ERRORS_BY_REASON[reason])
    # YouTube reports an invalid key as a generic "badRequest", so the text is the only clue
    if status == 400 and "api key" in message.lower():
        return YouTubeError(*BAD_KEY)
    if status == 429:
        return YouTubeError(*RATE_LIMIT)
    if status >= 500:
        return YouTubeError(*UNAVAILABLE)
    return YouTubeError(*UNEXPECTED)


def execute(request):
    """Send a YouTube request, raising YouTubeError if it fails."""
    try:
        return request.execute()
    except HttpError as error:
        # "from None" keeps the original error, and the API key in its URL, out of tracebacks
        raise _translate(error) from None
    except (httplib2.HttpLib2Error, ConnectionError, TimeoutError, ssl.SSLError) as error:
        logger.warning("Could not reach YouTube: %s", type(error).__name__)
        raise YouTubeError(*UNREACHABLE) from None
