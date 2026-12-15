import os
import redis

"""
Redis client configuration for the application.

Initializes a Redis client using the specified host and port.
Enables response decoding so Redis returns string values instead
of bytes when retrieving stored data.
"""

redis_client = redis.Redis(
    host= os.getenv("REDIS_HOST", "localhost"),
    port= int(os.getenv("REDIS_PORT", 6379)),
    decode_responses=True
)