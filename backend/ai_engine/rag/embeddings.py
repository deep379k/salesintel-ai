"""Local sparse TF-IDF vectors, not neural embeddings."""
import math
from collections import Counter
from ai_engine.nlp.preprocessing import tokenize

STOPWORDS = {'what', 'when', 'where', 'which', 'who', 'how', 'why', 'the', 'and', 'for', 'are', 'with', 'our', 'your', 'does', 'about', 'from', 'that', 'this', 'have', 'can', 'you', 'please', 'tell', 'me', 'is', 'a', 'an', 'of', 'to', 'in'}


def terms(text):
    return [word for word in tokenize(text) if word not in STOPWORDS]


def vectors(documents, query):
    counts = [Counter(terms(document)) for document in documents]
    query_count = Counter(terms(query))
    if not query_count:
        return [], {}
    frequencies = Counter(word for count in counts for word in count)
    idf = {word: math.log((1 + len(counts)) / (1 + frequencies[word])) + 1 for word in query_count}
    def vector(count):
        return {word: count[word] * weight for word, weight in idf.items() if count[word]}
    return [vector(count) for count in counts], vector(query_count)
