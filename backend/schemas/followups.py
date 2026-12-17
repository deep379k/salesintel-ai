from datetime import date, datetime
from typing import Literal
from pydantic import BaseModel, Field


class FollowUpInput(BaseModel):
    lead_id: int = Field(gt=0)
    due_at: datetime
    note: str = Field(default='', max_length=500)
    status: Literal['Pending', 'Completed'] = 'Pending'
