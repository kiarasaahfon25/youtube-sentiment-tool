#youtube search/fetch logic 
from googleapiclient.discovery import build
from dotenv import load_dotenv
import os

load_dotenv()  # loads .env

api_key =os.getenv("YT_API_KEY")


youtube = build("youtube", "v3", developerKey=api_key)

def search_videos(query):
    request = youtube.search().list(
        part="snippet", #title, description, thumbnails, channel title, publish date
        q=query, #search term
        type="video", #return video only
        maxResults=100000#max returns
    )

    response = request.execute() #send request
    return response


def get_video_data(query):
    response = search_videos(query)

    videos = []

    #Collect video IDs
    video_ids = [
        item["id"]["videoId"]
        for item in response["items"]
        if item["id"].get("videoId")
    ]

    if not video_ids:
        return []  # no videos found

    # Fetch statistics for videos
    stats_response = youtube.videos().list(
        part="statistics",
        id=",".join(video_ids)
    ).execute()

    # Map id to stats
    stats_map = {item["id"]: item for item in stats_response["items"]}

    # 4. Build final video list
    for item in response["items"]:
        video_id = item["id"]["videoId"]  #id is just the dictionary id for the video info, videoid is the actual videoid
        stats = stats_map.get(video_id)

        if not stats:
            continue
        
        view_count = stats.get("statistics", {}).get("viewCount")

        if not view_count:
            continue 

        views = int(stats["statistics"]["viewCount"]) #skip videos with missing view counts so we don't run into an error

        if views < 100_000:
            continue

        video = {
            "video_id": video_id,
            "title": item["snippet"]["title"],
            "description": item["snippet"].get("description", ""),
            "channel": item["snippet"]["channelTitle"],
            "published_at": item["snippet"]["publishedAt"]
        }

        videos.append(video)

    return videos


def get_video_by_id(video_id):
    response = youtube.videos().list(
        part="snippet,statistics",
        id=video_id,
    ).execute()

    items = response.get("items", [])
    if not items:
        return None

    item = items[0]
    snippet = item["snippet"]

    return {
        "video_id": video_id,
        "title": snippet["title"],
        "description": snippet.get("description", ""),
        "channel": snippet["channelTitle"],
        "published_at": snippet["publishedAt"],
        "view_count": int(item.get("statistics", {}).get("viewCount", 0)),
    }
