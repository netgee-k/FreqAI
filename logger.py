# logger.py
from datetime import datetime
from typing import List, Dict
import json
import os

LOG_FILE = "transmissions.json"
LOG = []

def load_logs():
    """Load logs from file"""
    global LOG
    if os.path.exists(LOG_FILE):
        try:
            with open(LOG_FILE, 'r') as f:
                LOG = json.load(f)
        except:
            LOG = []
    return LOG

def save_logs():
    """Save logs to file"""
    try:
        with open(LOG_FILE, 'w') as f:
            json.dump(LOG, f, indent=2)
    except:
        pass

def log_callsign(callsign: str, frequency: str = "UNKNOWN", 
                 mode: str = "CW", text: str = "", 
                 source: str = "microphone"):
    """Log a callsign detection or transmission."""
    entry = {
        "callsign": callsign,
        "frequency": frequency,
        "mode": mode,
        "text": text,
        "source": source,
        "timestamp": datetime.utcnow().isoformat() + "Z"
    }
    
    LOG.append(entry)
    
    # Keep only last 1000 entries
    if len(LOG) > 1000:
        LOG = LOG[-1000:]
    
    save_logs()
    
    return entry

def log_transmission(text: str, frequency: str = "UNKNOWN", 
                    wpm: int = 20, mode: str = "CW"):
    """Log a transmission."""
    from callsign import extract_callsign
    callsign_info = extract_callsign(text)
    
    entry = {
        "text": text,
        "callsign": callsign_info.get("callsign"),
        "country": callsign_info.get("country"),
        "frequency": frequency,
        "wpm": wpm,
        "mode": mode,
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "type": "transmission"
    }
    
    LOG.append(entry)
    
    if len(LOG) > 1000:
        LOG = LOG[-1000:]
    
    save_logs()
    
    return entry

def get_logs(limit: int = 100, filter_type: str = None) -> List[Dict]:
    """Get logs with optional filtering."""
    load_logs()
    
    filtered_logs = LOG
    
    if filter_type == "callsign":
        filtered_logs = [log for log in LOG if log.get("callsign")]
    elif filter_type == "transmission":
        filtered_logs = [log for log in LOG if log.get("type") == "transmission"]
    elif filter_type == "reception":
        filtered_logs = [log for log in LOG if log.get("type") != "transmission"]
    
    return filtered_logs[-limit:]

def clear_logs():
    """Clear all logs."""
    global LOG
    LOG = []
    if os.path.exists(LOG_FILE):
        os.remove(LOG_FILE)
    return {"status": "logs_cleared"}