from datetime import datetime, timezone
from typing import Optional
from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, model_validator
from utils import clean_text, extract_video_id
from youtube_api import get_video_by_id
from comments_api import get_comments
from cache import get_cached, save_result
from pipeline import PIPELINE_VERSION, run_pipeline
from embeddings import getEmbedding
from video_context import build_video_context
from statistics import calculateSummary
from topics import extract_top_topics
from youtube_client import YouTubeError
#Fast API instance creation
app = FastAPI(title="YouTube Sentiment API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], #allows all frontend domains
    allow_credentials=True, # Allow cookies / authentication headers to be included in requests
    allow_methods=["*"], #Allow ALL HTTP methods (GET, POST, PUT, DELETE, etc.)
    allow_headers=["*"],
)


#Same {"detail": ...} shape as HTTPException, which the side panel already displays
@app.exception_handler(YouTubeError)
def handle_youtube_error(request, error):
    return JSONResponse(status_code=error.status_code, content={"detail": error.message})


#Most comments analyzed per video, to limit waiting time and YouTube quota
MAX_COMMENTS = 1000


class VideoRequest(BaseModel):
    url: Optional[str] = None #if no string is passed, defualt is none
    video_id: Optional[str] = None
    max_comments: int = MAX_COMMENTS  # use e.g. 20 for testing

    @model_validator(mode="after")
    def require_url_or_video_id(self):
        if not self.url and not self.video_id:
            raise ValueError("Provide either 'url' or 'video_id'.")
        return self


class AnalyzeRequest(VideoRequest):
    refresh: bool = False  # True ignores the saved result and analyzes again

    @model_validator(mode="after")
    def validate_max_comments(self):
        if not 1 <= self.max_comments <= MAX_COMMENTS:
            raise ValueError(f"max_comments must be between 1 and {MAX_COMMENTS}.")
        return self


def resolve_video_id(url: Optional[str], video_id: Optional[str]) -> str:
    if video_id: #in the case that a video id is passed in 
        resolved = extract_video_id(video_id)
        if not resolved:
            raise HTTPException(status_code=400, detail="Invalid video_id.")
        return resolved

    resolved = extract_video_id(url or "") #in the case that a url is passed in 
    if not resolved:
        raise HTTPException(status_code=400, detail="Could not extract video ID from URL.")
    return resolved

#Health API endpoint to ensure backend is alive
@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/extract-video-id")
def extract_video_id_endpoint(body: VideoRequest):
    video_id = resolve_video_id(body.url, body.video_id)
    return {"video_id": video_id}


@app.post("/analyze")
def analyze_video(body: AnalyzeRequest):
    video_id = resolve_video_id(body.url, body.video_id)

    if not body.refresh:
        cached = get_cached(video_id, body.max_comments, PIPELINE_VERSION)
        if cached:
            return {**cached, "cached": True}

    video = get_video_by_id(video_id)
    if not video:
        raise HTTPException(status_code=404, detail=f"No video found for ID: {video_id}")

    comments = get_comments(video_id, max_results=body.max_comments)
    if not comments:
        raise HTTPException(status_code=404, detail="No comments found for this video.")

    video_context = build_video_context(video)
    video_context_emb = getEmbedding(video_context)
    comment_results, comment_embs = run_pipeline(
        comments, video_context_emb=video_context_emb, return_embeddings=True
    )
    statistics = calculateSummary(comment_results)
    top_topics = extract_top_topics(
        comment_results, comment_embs, video_title=video["title"]
    )

    result = {
        "video_id": video_id,
        "analyzed_at": datetime.now(timezone.utc).isoformat(),
        "video": {
            "title": video["title"],
            "channel": video["channel"],
            "view_count": int(video["view_count"]),
        },
        "max_comments": body.max_comments,
        "comments_fetched": len(comments),
        "comments_analyzed": len(comment_results),
        "positive_percentage": statistics["positive_percentage"],
        "negative_percentage": statistics["negative_percentage"],
        "neutral_percentage": statistics["neutral_percentage"],
        "top_topics": top_topics,
        "comments": comment_results,
    }
    save_result(video_id, body.max_comments, PIPELINE_VERSION, result)
    return {**result, "cached": False}
