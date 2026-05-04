"""
models/schemas.py
Pydantic v2 request/response schemas for the API.
"""

from pydantic import BaseModel
from typing import Optional


class ChatRequest(BaseModel):
    message: str
    session_id: Optional[str] = "default"   # optional; one session per user


class LeadData(BaseModel):
    name:        Optional[str] = None
    email:       Optional[str] = None
    requirement: Optional[str] = None


class LeadStatus(BaseModel):
    captured: bool
    data:     LeadData


class ChatResponse(BaseModel):
    reply: str
    lead:  LeadStatus
