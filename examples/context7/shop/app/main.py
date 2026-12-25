from fastapi import FastAPI
from pydantic import BaseModel
from sqlalchemy import select

from app.tables import Order, Session

app = FastAPI(title="shop")


class OrderOut(BaseModel):
    id: int
    customer_id: int
    total_cents: int


@app.get("/orders")
def orders() -> list[OrderOut]:
    with Session() as session:
        return [OrderOut(id=o.id, customer_id=o.customer_id, total_cents=o.total_cents) for o in session.scalars(select(Order))]
