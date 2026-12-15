import json
import hashlib
from app.redis_client import redis_client
from langsmith import traceable


def generate_cache_key(query: str, user_id: int):
    """
    Generate a unique Redis cache key for a user's query.

    Combines the user ID and query into a single string, generates
    a SHA-256 hash of the combined value, and prefixes the hash
    with "cache:" to create a Redis cache key.

    Including the user ID ensures that identical queries from
    different users generate separate cache keys.

    Args:
        query (str): User's search query to generate a cache key for.
        user_id (int): Unique ID of the user submitting the query.

    Returns:
        str: Redis cache key containing the SHA-256 hash of the
            combined user ID and query.
    """

    cache_input = f"{user_id}:{query}"

    query_hash = hashlib.sha256(
        cache_input.encode("utf-8")
    ).hexdigest()

    return f"cache:{query_hash}"



def save_cache(query: str, user_id: int, result: dict):
    """
    Store a user's query result in Redis for future retrieval.

    Generates a unique cache key using the user's ID and query,
    serializes the result dictionary into a JSON string, and stores
    it in Redis with a time-to-live (TTL) of 24 hours.

    Args:
        query (str): User's original query used to generate the cache key.
        user_id (int): Unique ID of the user associated with the cache.
        result (dict): Response data to serialize and store in Redis.

    """

    key = generate_cache_key(query, user_id)

    redis_client.set(
        key,
        json.dumps(result),
        ex=18000
    )

@traceable
def get_cache(query: str, user_id: int):
    """
    Retrieve a cached response for a user's query from Redis.

    Generates the cache key using the user's ID and query, then
    searches Redis for the corresponding cached result. If a cached
    value exists, deserializes the JSON string into a Python object.
    Returns None if no cached value is found or the entry has expired.

    Args:
        query (str): User's original query used to generate the cache key.
        user_id (int): Unique ID of the user associated with the cache.

    Returns:
        dict | None: Cached response as a Python dictionary if found;
            otherwise, None.
    """

    key = generate_cache_key(query, user_id)


    result = redis_client.get(key)

    if result:
        return json.loads(result)

    return None


