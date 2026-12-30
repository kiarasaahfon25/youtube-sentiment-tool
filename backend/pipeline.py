from utils import clean_text
from embeddings import getEmbedding
from sklearn.metrics.pairwise import cosine_similarity
from sentiment import analyze_sentiments

# Increase this when a change to the models, text cleaning or topics would change results.
# Results saved by older versions are then ignored
PIPELINE_VERSION = "1"

# Used for tagging/filtering only — does not override sentiment labels
RELEVANCE_THRESHOLD = 0.20
# Even low-relevance comments keep most of their sentiment score (0.75–100%)
RELEVANCE_SCORE_FLOOR = 0.75


def _relevance_adjusted_score(raw_score, relevance):
    weight = RELEVANCE_SCORE_FLOOR + (1 - RELEVANCE_SCORE_FLOOR) * max(0.0, relevance)
    return round(raw_score * weight, 4)


def run_pipeline(comments, video_context_emb, query_emb=None, return_embeddings=False):
    processed = []
    for item in comments:
        raw = item if isinstance(item, str) else item.get("text", "")
        cleaned = clean_text(raw)
        if cleaned:
            processed.append({
                "comment": cleaned,
                "likes": int(item.get("likes", 0)) if isinstance(item, dict) else 0,
                "author": item.get("author", "") if isinstance(item, dict) else "",
            })

    if not processed:
        return ([], None) if return_embeddings else []

    texts = [p["comment"] for p in processed]
    comment_embs = getEmbedding(texts)
    sentiments = analyze_sentiments(texts)

    results = []

    for entry, emb, sentiment in zip(processed, comment_embs, sentiments):
        comment = entry["comment"]
        context_relevance = cosine_similarity([video_context_emb], [emb])[0][0]
        
        #to be omitted, relevance is no longer being factored
        if query_emb is not None:
            query_relevance = cosine_similarity([query_emb], [emb])[0][0]
            relevance = max(query_relevance, context_relevance)
        else:
            relevance = context_relevance

        raw_score = float(sentiment["score"])
        relevance = float(relevance)

        results.append({
            "comment": comment,
            "likes": entry["likes"],
            "author": entry["author"],
            "relevance": relevance,
            "relevant": bool(relevance >= RELEVANCE_THRESHOLD),
            "sentiment": {
                "sentiment": sentiment["sentiment"],
                "score": raw_score,
            },
            "probabilities": sentiment.get("probabilities", {}),
            "relevance_adjusted_score": _relevance_adjusted_score(raw_score, relevance),
        })

    if return_embeddings:
        return results, comment_embs
    return results

