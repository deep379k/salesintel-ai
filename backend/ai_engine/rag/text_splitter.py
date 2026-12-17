def split_text(text, size=700, overlap=120):
    if size <= 0 or overlap < 0 or overlap >= size:
        raise ValueError('Invalid chunk size or overlap')
    chunks = []
    start = 0
    while start < len(text):
        end = min(start + size, len(text))
        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)
        if end == len(text):
            break
        start = end - overlap
    return chunks
