"""
ZEROo Local Document Agent — Natural Language Agent API Routes
"""

from typing import Any, Dict, Optional
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from backend.app.agent.intent_parser import IntentParser
from backend.app.agent.orchestrator import agent_orchestrator
from backend.app.agent.planner import ExecutionPlan, ExecutionPlanner
from backend.app.agent.tool_registry import tool_registry

router = APIRouter(prefix="/api/agent", tags=["Agent"])

class PlanRequest(BaseModel):
    prompt: str
    source_dir: Optional[str] = "."

class ExecuteRequest(BaseModel):
    plan: ExecutionPlan
    prompt: Optional[str] = ""
    confirmed: bool = False

@router.get("/tools")
def get_available_tools():
    """
    Returns all registered deterministic tools with their schemas.
    """
    return {
        "tools": tool_registry.list_tools()
    }

@router.post("/plan")
def generate_agent_plan(req: PlanRequest):
    """
    Parses human instruction and generates a verifiable DAG execution plan.
    """
    try:
        intent = IntentParser.parse(req.prompt)
        plan = ExecutionPlanner.generate_plan(intent, source_dir_default=req.source_dir or ".")
        return {
            "intent": intent.model_dump(),
            "plan": plan.model_dump()
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.post("/execute")
def execute_agent_plan(req: ExecuteRequest):
    """
    Executes a generated plan with human confirmation checks and verification.
    """
    try:
        intent = IntentParser.parse(req.prompt) if req.prompt else None
        result = agent_orchestrator.execute_plan(
            plan=req.plan,
            intent=intent,
            confirmed=req.confirmed
        )
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
