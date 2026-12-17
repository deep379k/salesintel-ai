import re


def extract_entities(text):
    emails = list(dict.fromkeys(re.findall(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b', text)))
    dates = list(dict.fromkeys(re.findall(r'\b\d{4}-\d{2}-\d{2}\b', text)))
    return {'emails': emails[:20], 'date_strings': dates[:20], 'method': 'Pattern matches; dates are not validated.'}
