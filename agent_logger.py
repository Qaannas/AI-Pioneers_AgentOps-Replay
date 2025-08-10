"""
Simple Agent Logger for Simulation and Replay Arena
Uses JSON files for fast prototyping instead of a database
"""
import json
import time
import os
from datetime import datetime
from typing import Dict, List, Any, Optional
import uuid

class SimpleAgentLogger:
    def __init__(self, log_dir: str = "agent_logs"):
        self.log_dir = log_dir
        self.sessions_file = os.path.join(log_dir, "sessions.json")
        self.events_file = os.path.join(log_dir, "events.json")
        
        # Create log directory
        os.makedirs(log_dir, exist_ok=True)
        
        # Initialize files if they don't exist
        for file_path in [self.sessions_file, self.events_file]:
            if not os.path.exists(file_path):
                with open(file_path, 'w') as f:
                    json.dump([], f)
    
    def start_session(self, phone_number: str) -> str:
        """Start a new conversation session"""
        session_id = str(uuid.uuid4())
        session = {
            "session_id": session_id,
            "phone_number": phone_number,
            "start_time": datetime.now().isoformat(),
            "end_time": None,
            "status": "active",
            "total_events": 0
        }
        
        # Load existing sessions
        with open(self.sessions_file, 'r') as f:
            sessions = json.load(f)
        
        # Add new session
        sessions.append(session)
        
        # Save back
        with open(self.sessions_file, 'w') as f:
            json.dump(sessions, f, indent=2)
        
        return session_id
    
    def log_event(self, session_id: str, event_type: str, data: Dict[str, Any]):
        """Log an agent event with full context"""
        event = {
            "event_id": str(uuid.uuid4()),
            "session_id": session_id,
            "timestamp": datetime.now().isoformat(),
            "event_type": event_type,  # 'user_message', 'ai_prompt', 'ai_response', 'tool_call', 'whatsapp_send'
            "data": data
        }
        
        # Load existing events
        with open(self.events_file, 'r') as f:
            events = json.load(f)
        
        # Add new event
        events.append(event)
        
        # Save back
        with open(self.events_file, 'w') as f:
            json.dump(events, f, indent=2)
        
        # Update session event count
        self._update_session_stats(session_id)
    
    def end_session(self, session_id: str):
        """Mark session as completed"""
        with open(self.sessions_file, 'r') as f:
            sessions = json.load(f)
        
        for session in sessions:
            if session["session_id"] == session_id:
                session["end_time"] = datetime.now().isoformat()
                session["status"] = "completed"
                break
        
        with open(self.sessions_file, 'w') as f:
            json.dump(sessions, f, indent=2)
    
    def get_sessions(self) -> List[Dict]:
        """Get all sessions"""
        with open(self.sessions_file, 'r') as f:
            return json.load(f)
    
    def get_session_events(self, session_id: str) -> List[Dict]:
        """Get all events for a specific session"""
        with open(self.events_file, 'r') as f:
            events = json.load(f)
        
        return [event for event in events if event["session_id"] == session_id]
    
    def get_all_events(self) -> List[Dict]:
        """Get all events across all sessions"""
        with open(self.events_file, 'r') as f:
            return json.load(f)
    
    def _update_session_stats(self, session_id: str):
        """Update session statistics"""
        with open(self.sessions_file, 'r') as f:
            sessions = json.load(f)
        
        # Count events for this session
        with open(self.events_file, 'r') as f:
            events = json.load(f)
        
        event_count = len([e for e in events if e["session_id"] == session_id])
        
        # Update session
        for session in sessions:
            if session["session_id"] == session_id:
                session["total_events"] = event_count
                break
        
        with open(self.sessions_file, 'w') as f:
            json.dump(sessions, f, indent=2)

# Global logger instance
agent_logger = SimpleAgentLogger()

# Helper functions for easy logging
def log_user_message(session_id: str, phone_number: str, message: str):
    """Log incoming user message"""
    agent_logger.log_event(session_id, "user_message", {
        "phone_number": phone_number,
        "message": message,
        "message_length": len(message)
    })

def log_ai_prompt(session_id: str, prompt: str, model: str = "gemini-2.0-flash"):
    """Log AI prompt sent to model"""
    agent_logger.log_event(session_id, "ai_prompt", {
        "prompt": prompt,
        "model": model,
        "prompt_length": len(prompt)
    })

def log_ai_response(session_id: str, response: str, model: str, generation_config: Dict = None):
    """Log AI model response"""
    agent_logger.log_event(session_id, "ai_response", {
        "response": response,
        "model": model,
        "response_length": len(response),
        "generation_config": generation_config or {}
    })

def log_tool_call(session_id: str, tool_name: str, parameters: Dict, result: Any):
    """Log tool call (e.g., WhatsApp API, file loading)"""
    agent_logger.log_event(session_id, "tool_call", {
        "tool_name": tool_name,
        "parameters": parameters,
        "result": str(result)[:500],  # Truncate long results
        "success": True
    })

def log_whatsapp_send(session_id: str, to: str, message: str, success: bool):
    """Log WhatsApp message sending"""
    agent_logger.log_event(session_id, "whatsapp_send", {
        "to": to,
        "message": message,
        "message_length": len(message),
        "success": success
    })

def get_or_create_session(phone_number: str) -> str:
    """Get existing active session or create new one"""
    sessions = agent_logger.get_sessions()
    
    # Look for active session for this phone number
    for session in reversed(sessions):  # Check most recent first
        if session["phone_number"] == phone_number and session["status"] == "active":
            return session["session_id"]
    
    # Create new session
    return agent_logger.start_session(phone_number)
