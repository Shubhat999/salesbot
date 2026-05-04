"""
db/database.py
SQLite connection, table creation, and product seeding.
Auto-runs on startup — no manual DB setup needed.
"""

import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(__file__), "salesbot.db")

SAMPLE_PRODUCTS = [
    {
        "name": "ProCRM Basic",
        "price": 29.99,
        "description": "Entry-level CRM for small businesses to manage contacts and deals.",
        "features": "Contact management, Deal pipeline, Email integration, 5 users max",
    },
    {
        "name": "ProCRM Professional",
        "price": 79.99,
        "description": "Full-featured CRM with automation and analytics for growing teams.",
        "features": "All Basic features, Workflow automation, Advanced analytics, 25 users, API access",
    },
    {
        "name": "ProCRM Enterprise",
        "price": 199.99,
        "description": "Enterprise-grade CRM with AI insights, unlimited users and custom integrations.",
        "features": "All Pro features, AI scoring, Custom integrations, Unlimited users, SLA support",
    },
    {
        "name": "SalesTrack Lite",
        "price": 19.99,
        "description": "Lightweight sales tracking tool designed for freelancers and solopreneurs.",
        "features": "Lead tracking, Follow-up reminders, Simple dashboard, 1 user",
    },
    {
        "name": "SalesTrack Pro",
        "price": 59.99,
        "description": "Advanced sales tracking with team collaboration and reporting.",
        "features": "All Lite features, Team collaboration, Custom reports, 10 users, Mobile app",
    },
    {
        "name": "EmailBlast Pro",
        "price": 39.99,
        "description": "Bulk email marketing platform with smart segmentation and A/B testing.",
        "features": "Drag-and-drop editor, Segmentation, A/B testing, Analytics, 50K emails/month",
    },
    {
        "name": "LeadGen AI",
        "price": 149.99,
        "description": "AI-powered lead generation tool that finds and qualifies prospects automatically.",
        "features": "AI prospecting, LinkedIn integration, Email finder, Lead scoring, CRM sync",
    },
    {
        "name": "SupportDesk",
        "price": 49.99,
        "description": "Customer support ticketing system with live chat and knowledge base.",
        "features": "Ticketing system, Live chat, Knowledge base, SLA management, 10 agents",
    },
    {
        "name": "AnalyticsPulse",
        "price": 89.99,
        "description": "Business intelligence dashboard with real-time sales and marketing insights.",
        "features": "Real-time dashboards, Custom KPIs, Multi-source data, Scheduled reports, Alerts",
    },
    {
        "name": "FormCapture",
        "price": 24.99,
        "description": "Smart web form builder to capture leads directly from your website.",
        "features": "Drag-and-drop form builder, CRM integration, Conditional logic, 10K submissions/mo",
    },
    {
        "name": "Pipeline Manager",
        "price": 44.99,
        "description": "Visual deal pipeline tool for sales teams to track opportunities at every stage.",
        "features": "Visual Kanban board, Stage automation, Revenue forecasting, Team quotas, Reminders",
    },
    {
        "name": "ChatSales Bot",
        "price": 99.99,
        "description": "AI chatbot that qualifies leads on your website 24/7 and books meetings automatically.",
        "features": "AI conversations, Lead qualification, Calendar booking, CRM sync, Multi-language",
    },
]


def get_connection() -> sqlite3.Connection:
    """Return a SQLite connection with row_factory enabled for dict-like access."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    """Create tables and seed product data if not already present."""
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS products (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT    NOT NULL,
            price       REAL    NOT NULL,
            description TEXT    NOT NULL,
            features    TEXT    NOT NULL
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS leads (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT    NOT NULL,
            email       TEXT    NOT NULL,
            requirement TEXT    NOT NULL,
            created_at  TEXT    NOT NULL DEFAULT (datetime('now'))
        )
    """)

    if cur.execute("SELECT COUNT(*) FROM products").fetchone()[0] == 0:
        cur.executemany(
            "INSERT INTO products (name, price, description, features) VALUES (:name, :price, :description, :features)",
            SAMPLE_PRODUCTS,
        )
        print(f"[DB] Seeded {len(SAMPLE_PRODUCTS)} products.")

    conn.commit()
    conn.close()
    print("[DB] Ready.")
