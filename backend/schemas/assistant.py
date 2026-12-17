from datetime import date, datetime
from typing import Literal
from pydantic import BaseModel, Field


class KnowledgeInput(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    content: str = Field(min_length=1, max_length=50000)

class KnowledgeSearch(BaseModel):
    query: str = Field(min_length=1, max_length=300)

class WorkspaceQuestion(BaseModel):
    metric: Literal['sales', 'expenses', 'net', 'leads', 'customers', 'followups', 'completed_followups', 'pipeline', 'new_leads', 'contacted_leads', 'qualified_leads', 'won_leads', 'lost_leads']

class WorkspaceTextQuestion(BaseModel):
    question: str = Field(min_length=1, max_length=300)
    start_date: date | None = None
    end_date: date | None = None
