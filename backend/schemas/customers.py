from datetime import date, datetime
from typing import Literal
from pydantic import BaseModel, Field


class CustomerInput(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    company: str = Field(default='', max_length=120)
    email: str = Field(default='', max_length=254)
    phone: str = Field(default='', max_length=40)
