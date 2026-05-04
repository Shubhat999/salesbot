# SalesBot — AI Lead Capture Assistant

Conversational sales assistant powered by **GPT-4o-mini**. Answers product questions from SQLite and captures lead info (name, email, requirement) naturally across conversation turns.

---

## Setup (using uv)

### 1. Install uv (if not already)
```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

### 2. Clone / unzip the project
```bash
cd salesbot
```

### 3. Add your OpenAI key in `.env`
```
OPENAI_API_KEY=sk-your-key-here
```

### 4. Install dependencies
```bash
uv sync
```

### 5. Run
```bash
uv run python main.py
```

---

## That's it!

On first run, SQLite DB is auto-created with:
- 12 sample products (products table)
- Empty leads table (fills as users chat)

---

## URLs

| URL | What |
|---|---|
| `http://localhost:8000` | Chat UI |
| `http://localhost:8000/docs` | Swagger API docs |
| `http://localhost:8000/leads` | View all captured leads |

---

## Agent Behavior

- GPT-4o-mini dynamically decides when to answer vs when to ask for more info
- **No hardcoded flow** — agent drives conversation naturally
- Collects name, email, requirement **one at a time** — never re-asks
- Proactively asks for user info after 1-2 product questions
- Handles **incomplete input** — empty messages return a helpful prompt
- Handles **irrelevant queries** — briefly addresses then redirects to products
- Respects user if they refuse to share personal info
- Lead state tracked across all conversation turns via session

---

## MCP Tools

### 1. `get_product_info(query)`

Searches SQLite database for matching products using keyword matching on name, description, and features. Returns real DB rows only — **zero hallucination**.

**Input Schema:**
```json
{
  "query": "string"
}
```

**Output Schema (found):**
```json
{
  "found": true,
  "products": [
    {
      "id": 1,
      "name": "string",
      "price": "$29.99/month",
      "description": "string",
      "features": ["string"]
    }
  ]
}
```

**Output Schema (not found):**
```json
{
  "found": false,
  "message": "No products found matching 'query'."
}
```

**Error Handling:**
- Empty query → `{ "found": false, "message": "Search query was empty." }`
- No DB match → clear not-found message, no fabrication

---

### 2. `capture_lead(name, email, requirement)`

Validates all fields and saves lead to SQLite. Called **only** when all three fields are confirmed and valid.

**Input Schema:**
```json
{
  "name": "string",
  "email": "string",
  "requirement": "string"
}
```

**Output Schema (success):**
```json
{
  "success": true,
  "message": "Lead captured successfully.",
  "data": {
    "id": 1,
    "name": "string",
    "email": "string",
    "requirement": "string",
    "created_at": "2024-01-01T10:00:00"
  }
}
```

**Error Handling:**
- Empty name → `{ "success": false, "message": "Name cannot be empty." }`
- Empty email → `{ "success": false, "message": "Email cannot be empty." }`
- Invalid email format → `{ "success": false, "message": "'xyz' is not a valid email address." }`
- Empty requirement → `{ "success": false, "message": "Requirement cannot be empty." }`

---

## API Contract

### POST /chat

**Request:**
```json
{
  "message": "Tell me about CRM plans",
  "session_id": "user1"
}
```

**Response — lead not yet captured:**
```json
{
  "reply": "We have ProCRM Basic at $29.99/mo, ProCRM Professional at $79.99/mo, and ProCRM Enterprise at $199.99/mo. Which one interests you?",
  "lead": {
    "captured": false,
    "data": {
      "name": null,
      "email": null,
      "requirement": null
    }
  }
}
```

**Response — lead captured:**
```json
{
  "reply": "Great! Your information has been captured successfully. Our team will reach out to you soon.",
  "lead": {
    "captured": true,
    "data": {
      "name": "Rahul",
      "email": "rahul@gmail.com",
      "requirement": "Lead generation using ChatSales Bot"
    }
  }
}
```

**Response — empty message:**
```json
{
  "reply": "It seems your message was empty — how can I help?",
  "lead": {
    "captured": false,
    "data": {
      "name": null,
      "email": null,
      "requirement": null
    }
  }
}
```

---

### POST /chat/stream

Same request format as `/chat` — streams reply as **Server-Sent Events** (used by the Chat UI).

**Stream events:**
```
data: {"type": "chunk", "text": "We have"}
data: {"type": "chunk", "text": " ProCRM Basic..."}
data: {"type": "done", "lead": {"captured": false, "data": {...}}}
data: [DONE]
```

---

### GET /leads

Returns all captured leads from the database.

**Response:**
```json
{
  "total": 1,
  "leads": [
    {
      "id": 1,
      "name": "Rahul",
      "email": "rahul@gmail.com",
      "requirement": "Lead generation",
      "created_at": "2024-01-01T10:00:00"
    }
  ]
}
```

---

## Constraints Handling

| Constraint | How Handled |
|---|---|
| Empty user message | Returns helpful fallback, no crash |
| Irrelevant queries | Agent briefly addresses, redirects to products |
| Incomplete lead info | Asks for missing fields one at a time |
| Invalid email | `capture_lead` validates with regex, asks again |
| Product not in DB | Returns not-found message, never fabricates |
| User refuses to share info | Agent respects and continues helping |

---

## Project Structure

```
salesbot/
├── main.py              # FastAPI app
├── agent/logic.py       # GPT-4o-mini agent + tool calling + streaming
├── tools/product.py     # get_product_info → SQLite keyword search
├── tools/lead.py        # capture_lead → validate + save to DB
├── db/database.py       # SQLite init + 12 product seeds
├── models/schemas.py    # Pydantic schemas
├── index.html           # Chat UI
├── pyproject.toml       # uv dependencies
├── .env                 # Your OpenAI key (edit this)
└── .env.example         # Template
```

---

## Evaluation Criteria Coverage

| Criteria | How Covered |
|---|---|
| ✅ Working system | Full FastAPI + SQLite + GPT-4o-mini stack running on localhost:8000 |
| ✅ Basic agent logic | Dynamic tool calling — agent decides when to answer vs ask |
| ✅ Tool integration | `get_product_info` + `capture_lead` with schemas + error handling |
| ✅ API clarity | REST endpoints with Swagger docs at `/docs` |
| ✅ Code readability | Modular structure — agent, tools, db, models separated cleanly |