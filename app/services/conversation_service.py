import json
from app.redis_client import redis_client

def save_message(user_id: int, session_id: str, role: str, content:str, sources=None):
    """
    Store a conversation message in Redis and maintain the most
    recent 10 messages for a user's session.

    Generates a Redis key using the user ID and session ID, creates
    a message dictionary containing the role, content, and source
    metadata, and appends the serialized message to a Redis list.

    Uses Redis list trimming to retain only the latest 10 messages
    and sets the conversation history to expire after 24 hours.

    Args:
        user_id (int): Unique ID of the user associated with the conversation.
        session_id (str): Unique identifier for the conversation session.
        role (str): Role of the message sender, such as "user" or "assistant".
        content (str): Text content of the conversation message.
        sources (list, optional): Retrieved book sources associated
            with the message. Defaults to an empty list.
    """

    key = f"conversation:{user_id}:{session_id}"

    message= {
        "role": role,
        "content": content,
        "sources": sources or []
    }

    redis_client.rpush(key, json.dumps(message))

    redis_client.ltrim(key, -10, -1)
    redis_client.expire(key, 86400)


def get_conversation(user_id: int, session_id: str):
    """
    Retrieve the conversation history for a specific user's session
    from Redis.

    Generates the Redis key using the user ID and session ID,
    retrieves all messages stored in the corresponding Redis list,
    and deserializes each JSON message into a Python dictionary.

    Args:
        user_id (int): Unique ID of the user associated with the conversation.
        session_id (str): Unique identifier for the conversation session.

    Returns:
        list[dict]: A list of conversation messages, where each
            dictionary contains:
                - role (str): Role of the message sender, such as
                  "user" or "assistant".
                - content (str): Text content of the message.

            Returns an empty list if no conversation history exists.
    """

    key = f"conversation:{user_id}:{session_id}"

    messages= redis_client.lrange(key, 0, -1)

    return [json.loads(message) for message in messages]
