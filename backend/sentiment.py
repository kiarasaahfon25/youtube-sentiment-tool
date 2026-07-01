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
from transformers import pipeline
from transformers import AutoTokenizer, AutoModelForSequenceClassification
import torch
import torch.nn.functional as F

MODEL = "cardiffnlp/twitter-roberta-base-sentiment-latest"

tokenizer = AutoTokenizer.from_pretrained(MODEL)
model = AutoModelForSequenceClassification.from_pretrained(MODEL)

labels = ["negative", "neutral", "positive"]




def analyze_sentiment(text):
    if not text or not text.strip():
        return {"sentiment": "neutral", "score": 0.0, "probabilities": {}}

    inputs = tokenizer(text, return_tensors="pt", truncation=True, max_length=512)

    with torch.no_grad():
        outputs = model(**inputs)

    probs = F.softmax(outputs.logits, dim=1)[0]

    probabilities = {
        labels[i]: round(float(probs[i]), 4)
        for i in range(len(labels))
    }

    top_label = max(probabilities, key=probabilities.get)

    return {
        "sentiment": top_label,
        "score": probabilities[top_label],
        "probabilities": probabilities
    }