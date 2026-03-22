
import json
import os
import time
from datetime import datetime

NOTIFICATIONS_FILE = "notifications.json"

def add_notification(level, title, message):
    """Adds a new notification to the store."""
    try:
        if os.path.exists(NOTIFICATIONS_FILE):
            with open(NOTIFICATIONS_FILE, "r") as f:
                notifications = json.load(f)
        else:
            notifications = []
        
        new_note = {
            "id": int(time.time() * 1000),
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "level": level.upper(), # INFO, WARNING, ERROR, SUCCESS
            "title": title,
            "message": message,
            "read": False
        }
        
        notifications.insert(0, new_note)
        # Keep only last 50 notifications
        notifications = notifications[:50]
        
        with open(NOTIFICATIONS_FILE, "w") as f:
            json.dump(notifications, f, indent=4)
        return True
    except Exception as e:
        print(f"Error adding notification: {e}")
        return False

def get_notifications(unread_only=False):
    """Returns list of notifications."""
    if not os.path.exists(NOTIFICATIONS_FILE):
        return []
    try:
        with open(NOTIFICATIONS_FILE, "r") as f:
            notifications = json.load(f)
        if unread_only:
            return [n for n in notifications if not n["read"]]
        return notifications
    except:
        return []

def mark_as_read(note_id=None):
    """Marks one or all notifications as read."""
    if not os.path.exists(NOTIFICATIONS_FILE):
        return
    try:
        with open(NOTIFICATIONS_FILE, "r") as f:
            notifications = json.load(f)
        
        for n in notifications:
            if note_id is None or n["id"] == note_id:
                n["read"] = True
        
        with open(NOTIFICATIONS_FILE, "w") as f:
            json.dump(notifications, f, indent=4)
    except:
        pass

def clear_notifications():
    """Deletes all notifications."""
    if os.path.exists(NOTIFICATIONS_FILE):
        os.remove(NOTIFICATIONS_FILE)
