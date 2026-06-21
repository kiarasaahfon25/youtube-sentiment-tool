import sys

from youtube_api import get_video_data
from relevance import relevance_score
from utils import clean_text
from comments_api import get_comments
from pipeline import run_pipeline
from embeddings import getEmbedding

if len(sys.argv) < 2:
    print("Usage: python app.py <search query>")
    sys.exit(1)

query = sys.argv[1]
results = get_video_data(query)
query_embedding = getEmbedding(query)


filtered = []


for video in results:

    score = relevance_score(video["title"], query)

    if score > 0.4:
        video["score"] = score
        filtered.append(video)

filtered.sort(key=lambda x: x["score"], reverse=True)



for video in filtered:

    print("\nVIDEO:", video["title"])

    comments = get_comments(video["video_id"])

    video_context = clean_text(f"{video['title']} {video.get('description', '')}")
    video_context_emb = getEmbedding(video_context)

    result = run_pipeline(
            comments,
            query=query,
            query_emb=query_embedding,
            video_context_emb=video_context_emb
        )

    print("Result:", result)

#might have to also clean query 