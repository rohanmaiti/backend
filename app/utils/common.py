import secrets
import string
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
import uuid
import re


def generate_slug(length: int = 8) -> str:
    """Generate a URL-safe slug using letters and numbers"""
    characters = string.ascii_letters + string.digits
    return ''.join(secrets.choice(characters) for _ in range(length))


def generate_secure_token(length: int = 32) -> str:
    """Generate a cryptographically secure token"""
    return secrets.token_urlsafe(length)


def validate_email(email: str) -> bool:
    """Simple email validation"""
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return re.match(pattern, email) is not None


def sanitize_html(text: str) -> str:
    """Basic HTML sanitization"""
    # Remove HTML tags and dangerous characters
    text = re.sub(r'<[^>]+>', '', text)
    text = text.replace('<', '&lt;').replace('>', '&gt;')
    return text.strip()


def calculate_expiry(duration_minutes: int, extra_time: int = 0) -> datetime:
    """Calculate session expiry time"""
    return datetime.utcnow() + timedelta(minutes=duration_minutes + extra_time)


def parse_user_agent(user_agent: str) -> Dict[str, Any]:
    """Parse user agent string for device info"""
    return {
        "user_agent": user_agent,
        "parsed_at": datetime.utcnow().isoformat()
    }


def generate_test_code() -> str:
    """Generate a 6-digit test code for sharing"""
    return ''.join(secrets.choice(string.digits) for _ in range(6))