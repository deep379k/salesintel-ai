"""Create a Gmail draft without sending it."""
import base64
from email.message import EmailMessage
from integrations.http import request_json


def create_draft(token, recipient, subject, body):
    message = EmailMessage()
    message['To'] = recipient
    message['Subject'] = subject
    message.set_content(body)
    raw = base64.urlsafe_b64encode(message.as_bytes()).decode('ascii')
    result = request_json('https://gmail.googleapis.com/gmail/v1/users/me/drafts', token, {'message': {'raw': raw}})
    return {'id': result.get('id')}
