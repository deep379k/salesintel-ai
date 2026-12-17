from fastapi import APIRouter
from database.connection import connection
from services.lead_generation import list_candidates, create_from_customer

router = APIRouter()


@router.get('/api/lead-generation/candidates')
def candidates():
    with connection() as db:
        return list_candidates(db)


@router.post('/api/lead-generation/customers/{customer_id}', status_code=201)
def create_customer_lead(customer_id: int):
    with connection() as db:
        return create_from_customer(db, customer_id)
