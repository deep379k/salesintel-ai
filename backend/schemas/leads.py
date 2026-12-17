from datetime import date, datetime
from typing import Literal
from pydantic import BaseModel, Field


class LeadInput(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    company: str = Field(default='', max_length=120)
    email: str = Field(default='', max_length=254)
    status: Literal['New', 'Contacted', 'Qualified', 'Won', 'Lost'] = 'New'
    value: float = Field(default=0, ge=0, allow_inf_nan=False)
    customer_id: int | None = Field(default=None, gt=0)

class ImportInput(BaseModel):
    leads: list[LeadInput] = Field(min_length=1, max_length=1000)
