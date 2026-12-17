from datetime import date
from statistics import mean


def forecast_monthly(rows, today=None):
    today = today or date.today()
    month_index = today.year * 12 + today.month - 1
    totals = {month_index - i: 0.0 for i in range(1, 4)}
    has_record = set()
    for row in rows:
        try:
            day = date.fromisoformat(row['transaction_date'])
        except (ValueError, TypeError):
            continue
        index = day.year * 12 + day.month - 1
        if index in totals:
            totals[index] += row['amount']
            has_record.add(index)
    if len(has_record) < 3:
        return {'available': False, 'message': 'At least one recorded sale in each of the last three completed months is required.'}
    months = [{'month': f'{i // 12:04d}-{i % 12 + 1:02d}', 'sales': totals[i]} for i in sorted(totals)]
    return {'available': True, 'forecast': round(mean(totals.values()), 2), 'recent_min': min(totals.values()), 'recent_max': max(totals.values()), 'target_month': f'{today.year:04d}-{today.month:02d}',
            'months': months, 'method': 'Average recorded sales in the last three completed months; a baseline estimate, not a guarantee.'}
