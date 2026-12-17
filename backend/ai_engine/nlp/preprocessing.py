import re


def tokenize(text):
    return re.findall(r"[\w]+(?:'[\w]+)?", text.casefold(), flags=re.UNICODE)
