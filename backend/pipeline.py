from utils import clean_text
from embeddings import getEmbedding
from sklearn.metrics.pairwise import cosine_similarity
from sentiment import analyze_sentiment

# Used for tagging/filtering only — does not override sentiment labels
RELEVANCE_THRESHOLD = 0.20
# Even low-relevance comments keep most of their sentiment score (0.75–100%)
RELEVANCE_SCORE_FLOOR = 0.75


def _relevance_adjusted_score(raw_score, relevance):
    weight = RELEVANCE_SCORE_FLOOR + (1 - RELEVANCE_SCORE_FLOOR) * max(0.0, relevance)
    return round(raw_score * weight, 4)


def run_pipeline(comments, video_context_emb, query_emb=None):
    cleaned_comments = []
    for item in comments:
        #item.get("text", "")
        #extract the text safely from dictionary, if u cannot, return empty string 
        raw = item if isinstance(item, str) else item.get("text", "") 
        cleaned = clean_text(raw)
        if cleaned:
            cleaned_comments.append(cleaned)

    if not cleaned_comments:
        return []

    comment_embs = getEmbedding(cleaned_comments)

    results = []

    for comment, emb in zip(cleaned_comments, comment_embs):
        context_relevance = cosine_similarity([video_context_emb], [emb])[0][0]

        if query_emb is not None:
            query_relevance = cosine_similarity([query_emb], [emb])[0][0]
            relevance = max(query_relevance, context_relevance)
        else:
            relevance = context_relevance

        sentiment = analyze_sentiment(comment)
        raw_score = float(sentiment["score"])
        relevance = float(relevance)

        results.append({
            "comment": comment,
            "relevance": relevance,
            "relevant": bool(relevance >= RELEVANCE_THRESHOLD),
            "sentiment": {
                "sentiment": sentiment["sentiment"],
                "score": raw_score,
            },
            "probabilities": sentiment["probabilities"], 
            "relevance_adjusted_score": _relevance_adjusted_score(raw_score, relevance),

        })

    return results



#work on using less loops 
