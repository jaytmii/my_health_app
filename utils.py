import os
from datetime import datetime, timedelta

def get_safe_path(relative_path=''):
    """Returns the absolute path to the project root directory, optionally joined with a relative path."""
    base = os.path.dirname(os.path.abspath(__file__))
    if relative_path:
        return os.path.join(base, relative_path)
    return base

def date_range(start_date: str, end_date: str) -> list[str]:
    """Gets a list of dates itertator when two dates are provided"""
    start = datetime.strptime(start_date, "%Y-%m-%d")
    end = datetime.strptime(end_date, "%Y-%m-%d")
    
    return [
        (start + timedelta(days=i)).strftime("%Y-%m-%d")
        for i in range((end - start).days + 1)
    ]

def timestamp_to_date(timestamp: str) -> str:
    dt = datetime.fromisoformat(timestamp)
    return dt.strftime("%Y-%m-%d")

