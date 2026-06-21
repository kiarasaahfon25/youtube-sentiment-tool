from utils import clean_text
from embeddings import getEmbedding
from sklearn.metrics.pairwise import cosine_similarity
from sentiment import analyze_sentiment

RELEVANCE_THRESHOLD = 0.25


def run_pipeline(comments, query, query_emb, video_context_emb=None):
    comments = [clean_text(c) for c in comments]
    comment_embs = getEmbedding(comments)

    results = []

    for comment, emb in zip(comments, comment_embs):
        query_relevance = cosine_similarity([query_emb], [emb])[0][0]

        if video_context_emb is not None:
            context_relevance = cosine_similarity([video_context_emb], [emb])[0][0]
            relevance = max(query_relevance, context_relevance)
        else:
            relevance = query_relevance

        if relevance < RELEVANCE_THRESHOLD:
            sentiment = {"sentiment": "neutral", "score": 0.0}
        else:
            sentiment = analyze_sentiment(comment)

        results.append({
            "comment": comment,
            "relevance": float(relevance),
            "sentiment": sentiment
        })

    return results



#work on using less loops 