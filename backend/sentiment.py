from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer

analyzer = SentimentIntensityAnalyzer()

# Common informal/sports praise VADER doesn't know about
SLANG_LEXICON = {
    "beast": 2.0,
    "goat": 2.5,
    "clutch": 1.5,
    "fire": 1.8,
    "elite": 2.0,
    "dominant": 2.0,
    "unreal": 2.0,
    "legend": 2.0,
    "goated": 2.5,
    "demon": 1.5,
    "cold": 1.5,
    "nasty": 1.5,
    "filthy": 1.5,
    "hooper": 1.5,
    "bucket": 1.0,
    "buckets": 1.5,
}
analyzer.lexicon.update(SLANG_LEXICON)


def analyze_sentiment(text):
    scores = analyzer.polarity_scores(text)

    compound = scores["compound"]

    if compound >= 0.05:
        sentiment = "positive"
    elif compound <= -0.05:
        sentiment = "negative"
    else:
        sentiment = "neutral"

    return {
        "sentiment": sentiment,
        "score": compound
    }

#can change to hugging face roberta after once I've confirmed things are working properly, can use roberta to just get more accurate results