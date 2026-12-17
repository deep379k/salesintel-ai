def segment_leads(rows):
    stages = ('New', 'Contacted', 'Qualified', 'Won', 'Lost')
    return [{'stage': stage, 'count': sum(row['status'] == stage for row in rows)} for stage in stages]
