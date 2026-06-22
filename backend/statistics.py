def calculateSummary(results): 
    positive = 0
    negative = 0
    neutral = 0

    for result in results: 
        sentiment = result["sentiment"]["sentiment"] #accounts for the fact that the sentiments are nested

        if sentiment == "positive":
            positive += 1
        elif sentiment == "negative":
            negative += 1
        else:
            neutral += 1
    

    total = len(results)

    return {
        "positive_count": positive,
        "negative_count": negative,
        "neutral_count": neutral,
        "positive_percentage": (positive / total * 100) if total else 0,
        "negative_percentage": (negative / total * 100) if total else 0,
        "neutral_percentage": (neutral / total * 100) if total else 0,
    }
