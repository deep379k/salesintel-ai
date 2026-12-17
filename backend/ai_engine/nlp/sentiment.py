from .preprocessing import tokenize

POSITIVE = {'good', 'great', 'excellent', 'love', 'happy', 'helpful', 'satisfied', 'thanks', 'thank', 'interested'}
NEGATIVE = {'bad', 'poor', 'terrible', 'hate', 'unhappy', 'disappointed', 'complaint', 'angry', 'broken', 'cancel'}
NEGATIONS = {'not', 'never', 'no', 'isnt', "isn't", "don't", 'dont'}


def analyze_sentiment(text):
    words = tokenize(text)
    positive = negative = 0
    for i, word in enumerate(words):
        polarity = 1 if word in POSITIVE else -1 if word in NEGATIVE else 0
        if polarity and any(w in NEGATIONS for w in words[max(0, i - 3):i]):
            polarity *= -1
        positive += polarity == 1
        negative += polarity == -1
    label = 'positive' if positive > negative else 'negative' if negative > positive else 'neutral'
    return {'label': label, 'positive_matches': positive, 'negative_matches': negative,
            'method': 'English keyword rules; mixed or unmatched text can be neutral, not a probability.'}
