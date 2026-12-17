from .document_loader import load_documents
from .retriever import retrieve


def search_notes(db, query, limit=4):
    return retrieve(load_documents(db), query, limit)
