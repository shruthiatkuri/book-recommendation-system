from openai import OpenAI
from dotenv import load_dotenv
from langsmith import traceable
import os
import json

load_dotenv(override=True)

client= OpenAI()


def rewrite_contextual_query(query: str, history: list):
    """
    Rewrite the user's latest question into a standalone question
    using the conversation history.

    Resolves references to previously recommended books, including
    references to multiple books and books identified by position.

    Args:
        query (str): The user's latest question.
        history (list): Previous conversation messages containing
            user questions and assistant responses.

    Returns:
        str: The rewritten standalone question. If the question is
        already clear, returns it unchanged.
    """

    response= client.chat.completions.create(
        model= "gpt-4.1-mini",
        messages=[
            {
                "role": "system",
                "content": """
                You are a conversational query rewriting assistant.

                Your task is to rewrite the user's latest question into a
                standalone question using the conversation history.

                CONTEXT RESOLUTION:

                1. Use the previous assistant message as the primary context
                for understanding the latest user question.

                2. When the user refers to a previously recommended book using
                expressions such as "that book", "those books", "it",
                "them", or "the first one", identify the exact book title
                from the previous assistant message.

                3. Replace these references with the actual book title or
                titles mentioned in the previous assistant message.

                4. If the previous assistant message contains multiple
                recommended books, preserve the user's intended reference
                to those books. Do not arbitrarily select one.

                5. If the previous assistant message does not contain enough
                information to resolve a reference, do not invent details.

                GENERAL RULES:

                1. Preserve the user's original intent.
                2. Do not answer the user's question.
                3. Do not add new topics or constraints.
                4. If the latest question is already clear and standalone,
                return it unchanged.
                5. Return only the rewritten question.
                """
            },
            {
                "role": "user",
                "content": f"""
                Conversation history:
                {json.dumps(history)}

                Latest question:
                {query}
                """
            }
        ]
    )

    return response.choices[0].message.content.strip()