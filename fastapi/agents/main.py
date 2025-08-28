# finance_app/routers/sales_router.py
from fastapi import APIRouter
from finance_app.agents.sales_agent import SalesAgent

router = APIRouter(prefix="/sales", tags=["sales"])
agent = SalesAgent()

@router.post("/ask")
async def ask_sales_agent(query: str):
    """Permite interactuar con el agente de ventas."""
    return {"response": agent.handle_request(query)}
