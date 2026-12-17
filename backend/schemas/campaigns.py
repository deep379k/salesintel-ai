from datetime import date, datetime
from typing import Literal
from pydantic import BaseModel, Field


class CampaignInput(BaseModel):
    name: str = Field(min_length=1, max_length=150)
    channel: Literal['Email', 'Phone', 'Social', 'Other'] = 'Email'
    status: Literal['Draft', 'Planned', 'Active', 'Completed'] = 'Draft'
    start_date: str = Field(default='', max_length=10)
    notes: str = Field(default='', max_length=2000)
