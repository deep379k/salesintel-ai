from statistics import median


def detect_anomalies(values):
    values = sorted(float(value) for value in values)
    if len(values) < 8:
        return {'available': False, 'message': 'At least eight recorded transaction amounts are required.'}
    mid = len(values) // 2
    lower, upper = values[:mid], values[(len(values) + 1) // 2:]
    q1, q3 = median(lower), median(upper)
    iqr = q3 - q1
    if not iqr:
        return {'available': False, 'message': 'Amounts do not vary enough for this rule to identify outliers.'}
    low, high = q1 - 1.5 * iqr, q3 + 1.5 * iqr
    return {'available': True, 'lower_bound': low, 'upper_bound': high,
            'outlier_count': sum(value < low or value > high for value in values),
            'method': 'Amounts outside 1.5 times the interquartile range; flags are not proof of errors.'}
