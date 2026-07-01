from googleapiclient.discovery import build
from dotenv import load_dotenv
import os

load_dotenv()

api_key = os.getenv("YT_API_KEY")

youtube = build("youtube", "v3", developerKey=api_key)

YOUTUBE_PAGE_SIZE = 100


def get_comments(video_id, max_results=None):
    """
    Fetch comments for a video with pagination.
    Keep looping through batch until you get all comments

    Args:
        video_id: YouTube video ID.
        max_results: Cap on comments to return. None fetches all available pages.
                     Use a small number (e.g. 20) for quick testing.
    """
    comments = []
    page_token = None

    while True:
        if max_results is not None:
            remaining = max_results - len(comments)
            if remaining <= 0:
                break
            batch_size = min(YOUTUBE_PAGE_SIZE, remaining)
        else:
            batch_size = YOUTUBE_PAGE_SIZE

        request = youtube.commentThreads().list(
            part="snippet",
            videoId=video_id,
            maxResults=batch_size,
            pageToken=page_token,
            textFormat="plainText",
            order="relevance",
        )

        response = request.execute()
        items = response.get("items", [])

        if not items:
            break

        for item in items:
            snippet = item["snippet"]["topLevelComment"]["snippet"]
            comments.append({
                "text": snippet["textDisplay"],
                "likes": int(snippet.get("likeCount", 0)),
                "author": snippet.get("authorDisplayName", ""),
            })

        page_token = response.get("nextPageToken")
        if not page_token:
            break

    return comments
