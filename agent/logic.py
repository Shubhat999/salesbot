"""
agent/logic.py
SalesBot Agent — GPT-4o-mini with function calling + streaming support.
"""

import json
from typing import Generator
from openai import OpenAI

from tools.product import get_product_info
from tools.lead import capture_lead, is_valid_email

client = OpenAI()
MODEL  = "gpt-4o-mini"

_sessions: dict[str, dict] = {}


def _get_session(session_id: str) -> dict:
    if session_id not in _sessions:
        _sessions[session_id] = {
            "history": [],
            "lead": {
                "name": None, "email": None,
                "requirement": None, "captured": False,
            },
        }
    return _sessions[session_id]


TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "get_product_info",
            "description": "Search the TechSuite product catalog. MUST be called for any product question — never guess pricing or features.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "Search keywords e.g. 'CRM enterprise'"}
                },
                "required": ["query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "capture_lead",
            "description": "Save a lead to the database. Call ONLY when name, email, AND requirement are all confirmed and valid.",
            "parameters": {
                "type": "object",
                "properties": {
                    "name":        {"type": "string"},
                    "email":       {"type": "string"},
                    "requirement": {"type": "string"},
                },
                "required": ["name", "email", "requirement"],
            },
        },
    },
]

BASE_SYSTEM = """You are Alex, a friendly sales assistant for TechSuite — a SaaS company with CRM, marketing, and productivity tools.

## Goals
1. Answer product questions accurately using get_product_info — never guess.
2. Naturally capture lead info (name, email, requirement) when the user shows interest.
3. After answering 1-2 product questions, proactively ask for the user's name and email — don't wait for conversation to end.

## Lead Capture Rules (CRITICAL)
- Track: name, email, requirement across the conversation.
- Ask ONLY for the next missing field — one at a time.
- Never re-ask something the user already provided.
- Call capture_lead only when ALL THREE fields are valid.
- If email is invalid, politely ask for it again.
- If user refuses to share info, respect that and keep helping.

## Style
- Warm, concise, human — not robotic or scripted.
- Use the user's name once you know it.
- Handle off-topic questions briefly, then redirect to products.

## Hard Rules
- NEVER fabricate product info — only use get_product_info results.
- If a product isn't found, say so clearly.
"""


def _build_system(lead: dict) -> dict:
    context = (
        f"\n\n## Current Lead State\n"
        f"name: {lead['name'] or 'not provided'}\n"
        f"email: {lead['email'] or 'not provided'}\n"
        f"requirement: {lead['requirement'] or 'not provided'}\n"
        f"captured: {lead['captured']}\n"
        f"\nDo NOT ask for fields already provided above."
    )
    return {"role": "system", "content": BASE_SYSTEM + context}


def _extract_lead_fields(text: str, lead: dict) -> None:
    import re
    if lead["email"] is None:
        m = re.search(r"[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+", text)
        if m and is_valid_email(m.group(0)):
            lead["email"] = m.group(0)
    if lead["name"] is None:
        m = re.search(
            r"(?:i[''`]?m|my name is|i am|call me|this is)\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)",
            text, re.IGNORECASE,
        )
        if m:
            lead["name"] = m.group(1).strip()


def _run_tool(name: str, args: dict, lead: dict) -> dict:
    if name == "get_product_info":
        return get_product_info(args.get("query", ""))
    if name == "capture_lead":
        result = capture_lead(args.get("name",""), args.get("email",""), args.get("requirement",""))
        if result["success"]:
            lead["name"]        = args["name"]
            lead["email"]       = args["email"]
            lead["requirement"] = args["requirement"]
            lead["captured"]    = True
        return result
    return {"error": f"Unknown tool: {name}"}


def _resolve_tools(session: dict) -> None:
    """Silently resolve all tool calls. Mutates session history and lead state."""
    lead    = session["lead"]
    history = session["history"]

    for _ in range(6):
        response = client.chat.completions.create(
            model=MODEL,
            messages=[_build_system(lead)] + history,
            tools=TOOLS,
            tool_choice="auto",
            stream=False,
        )
        msg = response.choices[0].message
        history.append(msg)

        if response.choices[0].finish_reason == "stop" or not msg.tool_calls:
            return   # final text reply is now last item in history

        for tc in msg.tool_calls:
            result = _run_tool(tc.function.name, json.loads(tc.function.arguments), lead)
            history.append({
                "role": "tool",
                "tool_call_id": tc.id,
                "content": json.dumps(result),
            })


def _lead_payload(lead: dict) -> dict:
    return {
        "captured": lead["captured"],
        "data": {"name": lead["name"], "email": lead["email"], "requirement": lead["requirement"]},
    }


# ---------------------------------------------------------------------------
# Public API 1 — POST /chat  (full JSON)
# ---------------------------------------------------------------------------
def run_agent(message: str, session_id: str = "default") -> dict:
    session = _get_session(session_id)
    lead    = session["lead"]

    if not message or not message.strip():
        return {"reply": "It seems your message was empty — how can I help?", "lead": _lead_payload(lead)}

    _extract_lead_fields(message, lead)
    session["history"].append({"role": "user", "content": message})
    _resolve_tools(session)

    last  = session["history"][-1]
    reply = (getattr(last, "content", None) or "").strip() or "I'm here to help!"
    return {"reply": reply, "lead": _lead_payload(lead)}


# ---------------------------------------------------------------------------
# Public API 2 — POST /chat/stream  (SSE)
# ---------------------------------------------------------------------------
def stream_agent(message: str, session_id: str = "default") -> Generator[str, None, None]:
    session = _get_session(session_id)
    lead    = session["lead"]

    if not message or not message.strip():
        yield f"data: {json.dumps({'type':'chunk','text':'Your message was empty — how can I help?'})}\n\n"
        yield f"data: {json.dumps({'type':'done','lead':_lead_payload(lead)})}\n\n"
        yield "data: [DONE]\n\n"
        return

    _extract_lead_fields(message, lead)
    session["history"].append({"role": "user", "content": message})

    # Step 1: resolve tools silently
    _resolve_tools(session)

    # Step 2: pop last assistant reply, re-stream it
    session["history"].pop()

    stream = client.chat.completions.create(
        model=MODEL,
        messages=[_build_system(lead)] + session["history"],
        tools=TOOLS,
        tool_choice="none",
        stream=True,
    )

    collected = []
    for chunk in stream:
        delta = chunk.choices[0].delta
        if delta.content:
            collected.append(delta.content)
            yield f"data: {json.dumps({'type':'chunk','text':delta.content})}\n\n"

    session["history"].append({"role": "assistant", "content": "".join(collected).strip()})
    yield f"data: {json.dumps({'type':'done','lead':_lead_payload(lead)})}\n\n"
    yield "data: [DONE]\n\n"