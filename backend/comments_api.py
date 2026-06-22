from googleapiclient.discovery import build
from dotenv import load_dotenv
import os

load_dotenv()  # loads .env

api_key =os.getenv("YT_API_KEY")

youtube = build("youtube", "v3", developerKey=api_key)


def get_comments(video_id, max_results=20):
    request = youtube.commentThreads().list(
        part="snippet",
        videoId=video_id,
        maxResults=max_results,
        textFormat="plainText"
    )

    response = request.execute()

    comments = []

    for item in response["items"]:
        comment = item["snippet"]["topLevelComment"]["snippet"]["textDisplay"]
        comments.append(comment)

    return comments