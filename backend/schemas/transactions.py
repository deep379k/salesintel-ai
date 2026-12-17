from datetime import date, datetime
from typing import Literal
from pydantic import BaseModel, Field


class TransactionInput(BaseModel):
    kind: Literal['Sale', 'Expense']
    description: str = Field(min_length=1, max_length=200)
    amount: float = Field(gt=0, allow_inf_nan=False)
    transaction_date: str = Field(pattern=r'^\d{4}-\d{2}-\d{2}$')
