# --- VADER (commented out) ---
# from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
#
# analyzer = SentimentIntensityAnalyzer()
#
# # Common informal/sports praise VADER doesn't know about
# SLANG_LEXICON = {
#     "beast": 2.0,
#     "goat": 2.5,
#     "clutch": 1.5,
#     "fire": 1.8,
#     "elite": 2.0,
#     "dominant": 2.0,
#     "unreal": 2.0,
#     "legend": 2.0,
#     "goated": 2.5,
#     "demon": 1.5,
#     "cold": 1.5,
#     "nasty": 1.5,
#     "filthy": 1.5,
#     "hooper": 1.5,
#     "bucket": 1.0,
#     "buckets": 1.5,
# }
# analyzer.lexicon.update(SLANG_LEXICON)
#
#
# def analyze_sentiment_vader(text):
#     scores = analyzer.polarity_scores(text)
#
#     compound = scores["compound"]
#
#     if compound >= 0.05:
#         sentiment = "positive"
#     elif compound <= -0.05:
#         sentiment = "negative"
#     else:
#         sentiment = "neutral"
#
#     return {
#         "sentiment": sentiment,
#         "score": compound
#     }

# --- RoBERTa (active) ---
from transformers import AutoTokenizer, AutoModelForSequenceClassification
import torch
import torch.nn.functional as F

MODEL = "cardiffnlp/twitter-roberta-base-sentiment-latest"

tokenizer = AutoTokenizer.from_pretrained(MODEL)
model = AutoModelForSequenceClassification.from_pretrained(MODEL)

labels = ["negative", "neutral", "positive"]

#Comments scored per model run. Bigger batches use more memory for little extra speed
BATCH_SIZE = 32


def analyze_sentiments(texts):
    """Score a list of comments in batches. Results are in the same order as the input."""
    results = [{"sentiment": "neutral", "score": 0.0, "probabilities": {}} for _ in texts]

    #group comments of similar length, so short ones aren't padded to match a very long one
    order = sorted((i for i, t in enumerate(texts) if t and t.strip()), key=lambda i: len(texts[i]))

    for start in range(0, len(order), BATCH_SIZE):
        batch = order[start:start + BATCH_SIZE]
        inputs = tokenizer(
            [texts[i] for i in batch],
            return_tensors="pt",
            padding=True,
            truncation=True,
            max_length=512,
        )

        with torch.no_grad():
            outputs = model(**inputs)

        for i, probs in zip(batch, F.softmax(outputs.logits, dim=1).tolist()):
            probabilities = {label: round(p, 4) for label, p in zip(labels, probs)}
            top_label = max(probabilities, key=probabilities.get)
            results[i] = {
                "sentiment": top_label,
                "score": probabilities[top_label],
                "probabilities": probabilities,
            }

    return results
