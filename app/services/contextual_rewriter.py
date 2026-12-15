from openai import OpenAI
from dotenv import load_dotenv
from langsmith import traceable
import os
import json

load_dotenv(override=True)

client= OpenAI()

@traceable
def rewrite_contextual_query(query: str, history: list):
    """
    Rewrite the user's latest question into a standalone question
    using the available conversation history.

    Sends the conversation history and latest user question to the
    OpenAI language model to resolve contextual references such as
    pronouns and incomplete follow-up questions.

    Preserves the user's original intent without introducing
    additional information. If the latest question is already
    clear and standalone, returns it unchanged.

    Args:
        query (str): User's latest question or follow-up message.
        history (list): Previous conversation messages used to
            understand the context of the latest question.

    Returns:
        str: A standalone question with contextual references
            resolved using the conversation history.
    """

    response= client.chat.completions.create(
        model= "gpt-4.1-mini",
        messages=[
            {
                "role": "system",
                "content": """
                You are a conversational query rewriting assistant.

                Your task is to rewrite the user's latest question
                into a standalone question using the conversation history.

                Rules:
                1. Use conversation history to understand references.
                2. Resolve words such as it, this, that, those, them,
                   and the first one using previous messages.
                3. Preserve the user's original intent.
                4. Do not invent information or assume missing context.
                5. Do not answer the question.
                6. If the question is already clear and standalone,
                   return it unchanged.
                7. Return only the rewritten question.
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