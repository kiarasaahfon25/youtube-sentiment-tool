import os
import numpy as np
from utils import clean_text
from embeddings import getEmbedding
from sklearn.metrics.pairwise import cosine_similarity
from sentiment import analyze_sentiment

def run_pipeline(comments, query, query_emb): #this is just for comments

    comments = [clean_text(c) for c in comments]

    comment_embs = getEmbedding(comments)

    # vectorized similarity (NO LOOP NEEDED)
    scores = cosine_similarity([query_emb], comment_embs)[0]


    results = []

    #zip(comments, comment_embs) # links comment to embedding 

    for comment, emb in zip(comments, comment_embs):
        relevance = cosine_similarity([query_emb], [emb])[0][0]

        if relevance < 0.25:
            sentiment = "neutral"
        else:
            sentiment = analyze_sentiment(comment)

        results.append({
            "comment": comment,
            "relevance": float(relevance),
            "sentiment": sentiment
        })

    return results



#work on using less loops 