import re

import numpy as np
from bertopic import BERTopic
from hdbscan import HDBSCAN
from sklearn.metrics.pairwise import cosine_similarity
from umap import UMAP

from gemini_labels import generate_topic_labels

TOP_N_TOPICS = 5 #top 5 topics

#UMAP reduces to 5 dimensions and needs at least 2 more comments than that, otherwise it crashes
MIN_COMMENTS_FOR_TOPICS = 7
#BERTopic crashes if all comments together contain fewer than 2 distinct words (e.g. everyone says "first")
MIN_WORDS_FOR_TOPICS = 2

WEIGHT_SIZE = 0.30
WEIGHT_LIKES = 0.35
WEIGHT_COHESION = 0.35


def _cluster_cohesion(embeddings):
    if len(embeddings) < 2:
        return 1.0
    
    #find center/average of cluster (centroid)
    #keep dimensions
    centroid = embeddings.mean(axis=0, keepdims=True)
    '''  returns a single cohesion score for the cluster 
    — a number showing how tightly all comment embeddings “hug” the centroid'''
    return float(cosine_similarity(embeddings, centroid).mean())

#min-max normalization
#smallest value becomes 0
#largest value becomes 1
def _normalize_scores(values):
    if not values:
        return []
    min_val = min(values)
    max_val = max(values)
    if max_val == min_val:
        return [1.0] * len(values)
    #apply min-max formula to each value    
    return [(v - min_val) / (max_val - min_val) for v in values]


def _build_topic_model(comment_count, top_n, permissive=False):
    #neighbours are between 2 and 15
    n_neighbors = min(15, max(2, comment_count - 1))
    #lower component space, less noise.
    #Components are the number of dimensions UMAP reduces your embeddings into
    #Small components, allow for smaller, more "specific clusters" (but is also depends)
    n_components = min(5, max(2, comment_count - 1))
    
    #UMAP shrinks embeddings
    umap_model = UMAP(
        n_neighbors=n_neighbors,
        n_components=n_components,
        min_dist=0.0, #allows points to cluster very tightly 
        metric="cosine", #measure similarity
        random_state=42, #make predictable results
    )
    #cluster must be atleast 5% of the total comments
    min_cluster_size = 2 if permissive else max(2, comment_count // 20)
    hdbscan_model = HDBSCAN(
        min_cluster_size=min_cluster_size,
        min_samples=1, #cluster boundaries will not be strict
        metric="euclidean", #umap output works best with euclidean distance
        #leaf allows for more detailed topics while eom allows for "main topics"
        cluster_selection_method="leaf" if permissive else "eom", 
        prediction_data=True, #allows assigning new comments later, will be great for live data 
    )

    return BERTopic(
        #"english" deletes all non-English characters and crashes if nothing is left
        language="multilingual",
        umap_model=umap_model,
        hdbscan_model=hdbscan_model,
        nr_topics=top_n,
        calculate_probabilities=False,
        verbose=False, #no printing of logs
    )

#permisive = false, allows for main topics to be shown instead of smaller "sub-topics"
#docs - raw comments before embedding
def _cluster_comments(docs, embeddings, top_n, permissive=False):
    topic_model = _build_topic_model(len(docs), top_n, permissive=permissive)
    #docs are needed to name and descrive clusters formed from embeddings
    #topic_model.fit_transform returns topics ( a list of topic IDs, one per document) and probabities
    topics, _ = topic_model.fit_transform(docs, embeddings=embeddings)

    clusters = {}
    for idx, topic_id in enumerate(topics):
        if topic_id == -1:
            continue
        #create dictionary that groups document indices by topic ID, 
        clusters.setdefault(int(topic_id), []).append(idx)

    return clusters, topic_model


def _has_enough_to_cluster(docs):
    if len(docs) < MIN_COMMENTS_FOR_TOPICS:
        return False
    #same rule BERTopic uses by default: a word is 2 or more characters
    words = set(re.findall(r"\b\w\w+\b", " ".join(docs).lower()))
    return len(words) >= MIN_WORDS_FOR_TOPICS


def extract_top_topics(comment_results, embeddings, video_title="", top_n=TOP_N_TOPICS):
    """
    Cluster comment embeddings with BERTopic, rank topics, and label with Gemini.
    Returns an empty list when there is too little text to cluster.
    """
    #add all comments to docs
    docs = [c["comment"] for c in comment_results]
    if not _has_enough_to_cluster(docs):
        return []

    #covert to numpy array for better formatting
    embeddings = np.asarray(embeddings)

    clusters, topic_model = _cluster_comments(docs, embeddings, top_n)

    if not clusters:
        clusters, topic_model = _cluster_comments(docs, embeddings, top_n, permissive=True)

    if not clusters:
        return []

    cluster_stats = []
    for cluster_id, indices in clusters.items():
        cluster_embs = embeddings[indices]
        cluster_comments = [comment_results[i] for i in indices]
        likes = [c.get("likes", 0) for c in cluster_comments]
        texts = [c["comment"] for c in cluster_comments]

        bertopic_keywords = topic_model.get_topic(cluster_id)
        keyword_label = ", ".join(word for word, _ in bertopic_keywords[:3] if word) if bertopic_keywords else ""

        cluster_stats.append({
            "cluster_id": cluster_id,
            "indices": indices,
            "comment_count": len(indices),
            "avg_likes": float(np.mean(likes)) if likes else 0.0,
            "total_likes": int(sum(likes)),
            "cohesion": _cluster_cohesion(cluster_embs),
            "texts": texts,
            "keyword_label": keyword_label,
        })

    size_norm = _normalize_scores([c["comment_count"] for c in cluster_stats])
    likes_norm = _normalize_scores([c["avg_likes"] for c in cluster_stats])
    cohesion_norm = _normalize_scores([c["cohesion"] for c in cluster_stats])

    for i, cluster in enumerate(cluster_stats):
        cluster["rank_score"] = round(
            WEIGHT_SIZE * size_norm[i]
            + WEIGHT_LIKES * likes_norm[i]
            + WEIGHT_COHESION * cohesion_norm[i],
            4,
        )

    cluster_stats.sort(key=lambda c: c["rank_score"], reverse=True)
    top_clusters = cluster_stats[:top_n]

    for cluster in top_clusters:
        sorted_by_likes = sorted(
            zip(cluster["texts"], [comment_results[i].get("likes", 0) for i in cluster["indices"]]),
            key=lambda x: x[1],
            reverse=True,
        )
        #ensures that the comments we send to llm are representative of overall sentiment (more likes means more people might feel the same way)
        cluster["sample_comments"] = [text for text, _ in sorted_by_likes[:8]]

    #one request names every topic
    labels = generate_topic_labels([c["sample_comments"] for c in top_clusters], video_title=video_title)

    topics = []
    for rank, (cluster, label) in enumerate(zip(top_clusters, labels), start=1):
        topics.append({
            "rank": rank,
            "label": label,
            "keywords": cluster["keyword_label"],
            "comment_count": cluster["comment_count"],
            "avg_likes": round(cluster["avg_likes"], 2),
            "total_likes": cluster["total_likes"],
            "cohesion_score": round(cluster["cohesion"], 4),
            "rank_score": cluster["rank_score"],
            "sample_comments": cluster["sample_comments"][:5],
        })

    return topics
