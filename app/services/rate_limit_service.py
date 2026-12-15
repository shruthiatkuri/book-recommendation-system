from fastapi import HTTPException
from app.redis_client import redis_client

def check_request_limit(user_id: int):
    """
    Check whether a user has exceeded the allowed API request limits.

    Uses Redis counters to track the number of requests made by a
    user within a one-minute window and a daily window.

    Sets expiration times on the counters when they are first
    created so that the minute counter resets after 60 seconds
    and the daily counter resets after 24 hours.

    Raises an HTTP 429 error if the user exceeds either limit.

    Args:
        user_id (int): Unique ID of the authenticated user.

    Raises:
        HTTPException: If the user exceeds 5 requests per minute
            or 50 requests per day.
    """

    minute_key= f"rate_limit:user:{user_id}:minute"
    daily_key= f"rate_limit:user:{user_id}:daily"

    minute_count= redis_client.incr(minute_key)
    #print("USER:", user_id)
    #print("MINUTE COUNT:", minute_count, flush=True)
    
    if minute_count == 1:
        redis_client.expire(minute_key, 60)

    if minute_count > 5:
        raise HTTPException(
            status_code= 429,
            detail="Rate limit exceeded. Try again in a minute."
        )

    daily_count= redis_client.incr(daily_key)

    if daily_count == 1:
        redis_client.expire(daily_key, 86400)

    if daily_count > 50:
        raise HTTPException(
            status_code=429,
            detail="Daily request limit exceeded. Try again tomorrow"
        )
