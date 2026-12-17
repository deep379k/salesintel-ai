def load_documents(db):
    return [dict(row) for row in db.execute('SELECT id, title, content, updated_at FROM knowledge_documents').fetchall()]
