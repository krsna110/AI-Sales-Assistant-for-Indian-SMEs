import sqlite3
from datetime import datetime, timedelta

DATABASE_URL = "./sme_sales.db"

def create_tables():
    """Creates SQLite tables for leads and conversations if they don't exist."""
    conn = sqlite3.connect(DATABASE_URL)
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS leads (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            phone TEXT,
            product_interest TEXT,
            timestamp TEXT NOT NULL,
            intent TEXT NOT NULL,
            status TEXT DEFAULT 'pending' -- 'pending', 'followed_up', 'converted'
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS conversations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            lead_id INTEGER,
            user_message TEXT NOT NULL,
            agent_response TEXT NOT NULL,
            timestamp TEXT NOT NULL,
            FOREIGN KEY (lead_id) REFERENCES leads(id)
        )
    """)

    conn.commit()
    conn.close()

def insert_lead(name: str, phone: str, product_interest: str, intent: str):
    """Inserts a new lead into the leads table."""
    conn = sqlite3.connect(DATABASE_URL)
    cursor = conn.cursor()
    timestamp = datetime.now().isoformat()
    cursor.execute(
        "INSERT INTO leads (name, phone, product_interest, timestamp, intent) VALUES (?, ?, ?, ?, ?)",
        (name, phone, product_interest, timestamp, intent)
    )
    conn.commit()
    lead_id = cursor.lastrowid
    conn.close()
    return lead_id

def insert_conversation(lead_id: int, user_message: str, agent_response: str):
    """Inserts a new conversation turn into the conversations table."""
    conn = sqlite3.connect(DATABASE_URL)
    cursor = conn.cursor()
    timestamp = datetime.now().isoformat()
    cursor.execute(
        "INSERT INTO conversations (lead_id, user_message, agent_response, timestamp) VALUES (?, ?, ?, ?)",
        (lead_id, user_message, agent_response, timestamp)
    )
    conn.commit()
    conn.close()

def get_all_leads():
    """Retrieves all leads from the leads table."""
    conn = sqlite3.connect(DATABASE_URL)
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM leads")
    leads = cursor.fetchall()
    conn.close()
    return leads

def get_lead_by_id(lead_id: int):
    """Retrieves a single lead by its ID."""
    conn = sqlite3.connect(DATABASE_URL)
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM leads WHERE id = ?", (lead_id,))
    lead = cursor.fetchone()
    conn.close()
    return lead

def update_lead_status(lead_id: int, status: str):
    """Updates the status of a lead."""
    conn = sqlite3.connect(DATABASE_URL)
    cursor = conn.cursor()
    cursor.execute("UPDATE leads SET status = ? WHERE id = ?", (status, lead_id))
    conn.commit()
    conn.close()

def get_conversations_for_lead(lead_id: int):
    """Retrieves all conversation turns for a given lead."""
    conn = sqlite3.connect(DATABASE_URL)
    cursor = conn.cursor()
    cursor.execute("SELECT user_message, agent_response, timestamp FROM conversations WHERE lead_id = ? ORDER BY timestamp ASC", (lead_id,))
    conversations = cursor.fetchall()
    conn.close()
    return conversations

def get_hot_leads_for_followup(hours_threshold: int = 24):
    """Retrieves hot leads older than hours_threshold with 'pending' status."""
    conn = sqlite3.connect(DATABASE_URL)
    cursor = conn.cursor()
    # Calculate the timestamp threshold
    threshold_time = datetime.now() - timedelta(hours=hours_threshold)
    cursor.execute(
        "SELECT * FROM leads WHERE intent = 'hot_lead' AND status = 'pending' AND timestamp <= ?",
        (threshold_time.isoformat(),)
    )
    leads = cursor.fetchall()
    conn.close()
    return leads

# Initialize database when this module is imported
create_tables()
