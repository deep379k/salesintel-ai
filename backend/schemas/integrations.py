import re
from pydantic import BaseModel, Field, field_validator


class DraftInput(BaseModel):
    recipient: str = Field(min_length=3, max_length=254)
    subject: str = Field(min_length=1, max_length=200)
    body: str = Field(min_length=1, max_length=20000)

    @field_validator('recipient')
    @classmethod
    def valid_recipient(cls, value):
        value = value.strip()
        if not re.fullmatch(r'[^\s@<>\r\n]+@[^\s@<>\r\n]+\.[^\s@<>\r\n]+', value):
            raise ValueError('Enter one valid email address')
        return value

    @field_validator('subject')
    @classmethod
    def valid_subject(cls, value):
        if '\r' in value or '\n' in value or not value.strip():
            raise ValueError('Enter a subject on one line')
        return value.strip()
