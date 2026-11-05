import time
from typing import Dict, List, Optional
from fastapi import HTTPException
from config import MAX_REQUESTS, TIME_WINDOW

# In-memory dictionary tracking timestamps per client_id/role
request_tracker: Dict[str, List[float]] = {}


def rate_limit(client_id: str, max_requests: int = MAX_REQUESTS, time_window: int = TIME_WINDOW) -> None:
    """
    Simple sliding-window rate limiter per client_id.
    Raises HTTPException(429) if the limit is exceeded.
    """
    current_time = time.time()
    requests = request_tracker.get(client_id, [])

    # Filter out timestamps outside the active time window
    requests = [
        request_time
        for request_time in requests
        if current_time - request_time < time_window
    ]

    if len(requests) >= max_requests:
        raise HTTPException(
            status_code=429,
            detail="Too many requests. Please try again later."
        )

    requests.append(current_time)
    request_tracker[client_id] = requests


def get_rate_limit_status(client_id: str) -> dict:
    """
    Returns current rate-limit usage details for Swagger evaluation.
    """
    current_time = time.time()
    requests = request_tracker.get(client_id, [])
    active_requests = [
        t for t in requests
        if current_time - t < TIME_WINDOW
    ]
    return {
        "client_id": client_id,
        "active_requests_in_window": len(active_requests),
        "max_allowed": MAX_REQUESTS,
        "time_window_seconds": TIME_WINDOW,
        "remaining_requests": max(0, MAX_REQUESTS - len(active_requests))
    }


def reset_rate_limit(client_id: Optional[str] = None) -> dict:
    """
    Resets the rate limit tracker for a given client_id or all clients.
    """
    global request_tracker
    if client_id:
        request_tracker.pop(client_id, None)
        return {"message": f"Rate limit tracker reset for {client_id}"}
    else:
        request_tracker.clear()
        return {"message": "All rate limit trackers reset"}

