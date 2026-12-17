from .embeddings import vectors, terms
from .text_splitter import split_text
from .vector_store import cosine


def retrieve(documents, query, limit=4):
    chunks = []
    for document in documents:
        for index, text in enumerate(split_text(document['content'])):
            chunks.append({'id': document['id'], 'title': document['title'], 'snippet': text,
                           'updated_at': document['updated_at'], 'chunk': index + 1})
    chunk_vectors, query_vector = vectors([f"{item['title']} {item['snippet']}" for item in chunks], query)
    ranked = []
    for item, vector in zip(chunks, chunk_vectors):
        score = cosine(vector, query_vector)
        if score:
            item['matched_terms'] = len(set(terms(query)) & set(terms(item['title'] + ' ' + item['snippet'])))
            ranked.append((score, item))
    ranked.sort(key=lambda pair: (-pair[0], -pair[1]['id'], pair[1]['chunk']))
    return [item for _, item in ranked[:limit]]
