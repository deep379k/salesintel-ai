from .preprocessing import tokenize


def detect_intent(text):
    words = set(tokenize(text))
    groups = {'support': {'help', 'issue', 'problem', 'broken', 'support'},
              'pricing': {'price', 'pricing', 'cost', 'quote'},
              'purchase': {'buy', 'purchase', 'order'},
              'cancellation': {'cancel', 'refund', 'unsubscribe'}}
    matches = [label for label, terms in groups.items() if words & terms]
    return {'intent': matches[0] if len(matches) == 1 else 'unclear', 'matched_intents': matches,
            'method': 'English keyword rules; ambiguous or unmatched requests are unclear.'}
