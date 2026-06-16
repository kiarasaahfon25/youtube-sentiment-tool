from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity

model = SentenceTransformer("all-MiniLM-L6-v2")


def relevance_score(title, query): #text is used for title

    embeddings = model.encode([query, title])

    score = cosine_similarity(
        [embeddings[0]],
        [embeddings[1]]
    )[0][0]

    return score

'''
RELEVANCE_THRESHOLD = 0.25
AMBIGUOUS_THRESHOLD = 0.40

def embedding_relevance(comment, query, query_embedding):
    comment_embedding = get_embedding(comment)

    score = cosine_similarity(comment_embedding, query_embedding)

    if score < RELEVANCE_THRESHOLD:
        return "Irrelevant", score
    elif score < AMBIGUOUS_THRESHOLD:
        return "Ambiguous", score
    else:
        return "Relevant", score

#do query embedding once (since it's the thing that doesnt change for all the comments)
#do not need for now 
'''