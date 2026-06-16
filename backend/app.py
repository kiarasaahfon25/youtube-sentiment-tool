from youtube_api import get_video_data
from relevance import relevance_score
from utils import clean_text
from comments_api import get_comments
from pipeline import run_pipeline
from embeddings import getEmbedding

results = get_video_data("Knicks")



query = "Knicks"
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
    
    result = run_pipeline(
            comments,
            query=query,
            query_emb=query_embedding
        )

    print("Result:", result)

#might have to also clean query 