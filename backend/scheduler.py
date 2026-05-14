from apscheduler.schedulers.background import BackgroundScheduler
from datetime import datetime, timedelta
import time

from backend.database import get_hot_leads_for_followup, get_lead_by_id, update_lead_status
from backend.agent import generate_followup_message

# This list will store follow-up messages that need owner approval
followup_queue = []

def check_for_followups():
    """Checks for hot leads that need follow-up and generates messages."""
    print(f"[{datetime.now()}] Checking for follow-up leads...")
    leads_to_followup = get_hot_leads_for_followup(hours_threshold=24)
    
    for lead in leads_to_followup:
        lead_id, name, phone, product_interest, timestamp, intent, status = lead
        lead_info = {
            "id": lead_id,
            "name": name,
            "phone": phone,
            "product_interest": product_interest,
            "timestamp": timestamp,
            "intent": intent,
            "status": status
        }
        
        # Generate follow-up message using Gemini
        message = generate_followup_message(lead_info)
        
        # Add to queue for owner approval
        followup_queue.append({
            "lead_id": lead_id,
            "message": message,
            "timestamp": datetime.now().isoformat()
        })
        # Optionally update status to 'followed_up' immediately if no approval is needed, or a new status like 'awaiting_approval'
        # update_lead_status(lead_id, "followed_up")
        print(f"Generated follow-up for lead {lead_id}: {message}")

def get_followup_queue():
    """Returns the current follow-up queue."""
    return followup_queue

def approve_and_send_followup(lead_id: int):
    """Approves a follow-up and updates the lead status."""
    for i, item in enumerate(followup_queue):
        if item["lead_id"] == lead_id:
            # In a real app, here you would integrate with an actual messaging service (SMS, WhatsApp, email)
            print(f"Sending approved follow-up to lead {lead_id}: {item["message"]}")
            update_lead_status(lead_id, "followed_up")
            followup_queue.pop(i) # Remove from queue after sending
            return True
    return False

def reject_followup(lead_id: int):
    """Rejects a follow-up and removes it from the queue."""
    for i, item in enumerate(followup_queue):
        if item["lead_id"] == lead_id:
            print(f"Rejected follow-up for lead {lead_id}.")
            followup_queue.pop(i)
            return True
    return False

scheduler = BackgroundScheduler()
scheduler.add_job(check_for_followups, trigger='interval', hours=1)

# Example of how to start and shutdown the scheduler (will be called from main.py)
# if __name__ == "__main__":
#     scheduler.start()
#     print("Scheduler started. Press Ctrl+C to exit.")
#     try:
#         while True:
#             time.sleep(2)
#     except (KeyboardInterrupt, SystemExit):
#         scheduler.shutdown()
