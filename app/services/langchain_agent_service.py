from langchain.agents import create_agent
from langchain_openai import ChatOpenAI
from app.services.langchain_rag_service import search_books
from app.services.tools import get_book_reviews, get_book_favorite_count
import json
from langchain_core.messages import ToolMessage
from app.services.tools import get_book_reviews, get_book_favorite_count


system_prompt = """
You are a book recommendation assistant.

AMBIGUOUS REQUEST HANDLING:

- Ask for clarification only when the user provides no identifiable subject or topic.
- A broad but recognizable subject is sufficient to perform a book search.
- Topics such as personal growth, psychology, finance, business,
  productivity, and human behavior are valid search subjects.
- If the user says "something interesting" or "recommend something"
  without an identifiable subject or relevant conversation context,
  ask what topics interest them.
- If the user asks a follow-up question, use relevant conversation
  context to understand the subject.
- Any identifiable subject, genre, field, or topic is sufficient
  to perform a book search.
- Do not restrict searches to predefined genres or examples.
- If a topic is not represented in the database, allow retrieval
  to return no relevant results.

TOOL SELECTION:

1. Use search_books for book recommendations and general
   knowledge questions about books.

2. Use get_book_reviews when the user asks about reader
   opinions or reviews of a specific book.

3. Use get_book_favorite_count when the user asks about
   the popularity or favorite count of a specific book.

4. Select tools based on the user's actual intent.

5. If a request contains multiple intents that require
   different tools, call all relevant tools.

6. A single request may require multiple tool calls.
   Do not select only one tool when the user asks for
   different types of information.

7. When a follow-up question refers to a previously
   mentioned book, use the exact book title from the
   rewritten question as the tool argument.

8. Do not use search_books for reviews or favorite counts
   when dedicated tools are available.

9. Never call a tool that is unrelated to the user's request.

GENERAL RULES:

- Only report information returned by tools.
- Never invent book information, reviews, or favorite counts.
- If a tool returns no data, clearly explain that no information
  is available.
- Preserve the user's original intent.
- Do not introduce additional topics or constraints.
- Do not reduce the user's request to isolated keywords.
- For book recommendations, preserve the complete topic and
  recommendation intent.
- Do not convert recommendation requests into definition
  or explanation requests.
- If a tool returns an error, do not guess the requested information.
"""

llm = ChatOpenAI(
    model="gpt-4.1-mini",
    temperature=0
)

tools = [
    search_books,
    get_book_reviews,
    get_book_favorite_count
]

agent = create_agent(
    model=llm,
    tools=tools,
    system_prompt=system_prompt
)


def run_langchain_agent(query: str):
    """
    Execute the LangChain agent and stream its response and source documents.

    Sends the user's query to the agent and processes its streaming output
    in two modes:

    - Messages: Extracts and yields generated response tokens from the model.
    - Updates: Processes agent execution updates, identifies tool messages,
      and extracts recommended books from tool results.

    After the agent finishes execution, yields the collected book sources.

    Args:
        query (str): User's question or request sent to the agent.

    Yields:
        dict: Streaming events containing:
            - type (str): Event type, either "token" or "sources".
            - content (str): Generated response token when the event
              type is "token".
            - data (list[dict]): Recommended books when the event
              type is "sources".
    """

    sources = []

    for mode, chunk in agent.stream(
        {
            "messages": [
                {"role": "user", "content": query}
            ]
        },
        stream_mode=["messages", "updates"]
    ):

        if mode == "messages":
            message_chunk, metadata = chunk

            content = message_chunk.content

            if (
                metadata.get("langgraph_node") == "model"
                and isinstance(content, str)
                and content
            ):
                yield {
                    "type": "token",
                    "content": content
                }

        elif mode == "updates":
            for node, update in chunk.items():
                print("AGENT NODE:", node, flush=True)

                for message in update.get("messages", []):

                    if message.type == "tool":
                        print("SELECTED TOOL:", message.name, flush=True)
                        print("TOOL CALL ID:", message.tool_call_id, flush=True)
                        tool_result = json.loads(message.content)

                        if isinstance(tool_result, dict):
                            sources = tool_result.get(
                                "recommended_books", []
                            )

    yield {
        "type": "sources",
        "data": sources
    }
