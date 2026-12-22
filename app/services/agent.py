"""
This file contains a manual implementation of the RAG pipeline for learning
and understanding its internal workflow. Agent tool selection and answer generation
functions were implemented and tested manually to understand each component 
and how they work together.

The final RAG application uses a LangChain-based pipeline, implemented in
langchain_agent_service.py, for document retrieval and answer generation. The manual
implementations in this file were used for learning, experimentation, and
testing rather than as part of the final application's execution flow.
"""

from app.services.tools import get_book_reviews, get_book_favorite_count
from app.services.rag_service import generate_answer
from langsmith import traceable
from openai import OpenAI
import json

oai= OpenAI()


tools= [
    {
        "type": "function",
        "function": {
            "name": "get_book_reviews",
            "description": "Retrieve reader reviews for a specifif book when the user asks what reader think about it or requests its reviews.",
            "parameters": {
                "type": "object",
                "properties":{
                    "book_title":{
                        "type": "string",
                        "description": "The exact title of the book."
                    }
                },
                "required":["book_title"],
                "additionalProperties": False
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_book_favorite_count",
            "description": "Get the number of users who favorited a specific book when the user asks about its popularity or favorite count.",
            "parameters": {
                "type": "object",
                "properties": {
                    "book_title": {
                        "type": "string",
                        "description": "The exact title of the book."
                    }
                },
                "required": ["book_title"],
                "additionalProperties": False
            }
        }
    },

    {
        "type": "function",
        "function": {
            "name": "search_books",
            "description": """
            1. Use the search_books tool whenever the user's question
            relates to topics, knowledge, descriptions, summaries,
            or information that can be answered using the book database.

            This includes:
            - Explicit book recommendations.
            - Questions asking why something happens.
            - Questions asking how something works.
            - Questions about human behavior, finance, psychology,
                social interactions, and other book topics.
            - Personal growth and self-improvement.
            - Motivation and personal development.
            - Productivity and goal setting.

            Even if the user does not explicitly ask for book
            recommendations, use search_books to retrieve relevant
            book information and answer their question.

            Do not use this tool for reader reviews or favorite counts.
            Use their dedicated tools instead.

            IMPORTANT QUERY RULES:
            - Pass the complete original user message as the query.
            - Preserve the user's original action and intent.
            - Never extract only the topic or keywords.
            - Never remove action words such as recommend, suggest,
            find, show, explain, or list.
            - Do not rewrite or summarize the user's request.

            Examples:
            User: "Recommend books about finance and psychology."
            Query: "Recommend books about finance and psychology."

            User: "Show me books similar to Harry Potter."
            Query: "Show me books similar to Harry Potter."

            User: "Find books about machine learning."
            Query: "Find books about machine learning."
            """,
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": """
                        - The query must be copied directly from the user's latest message.
                        - Do not add related subjects, examples, explanations,
                        synonyms, or additional context.
                        - Do not infer what the user might also be interested in.
                        - If the user asks about marine biology, keep the query
                        about marine biology only.

                        Do not change, rewrite, summarize, shorten,
                        correct, interpret, or extract keywords.

                        Do not remove or add any words.

                        The value must be an exact copy of the user's
                        original query."""
                    }
                },
                "required": ["query"],
                "additionalProperties": False
            }
        }
    }
]

available_functions= {
    "get_book_reviews": get_book_reviews,
    "get_book_favorite_count": get_book_favorite_count,
    "search_books": generate_answer
}

@traceable
def run_agent(query: str):
    """
    Execute the book recommendation agent and stream its final response.

    Sends the user's query and available tool definitions to the
    OpenAI language model, allowing it to select the appropriate
    tool based on the user's intent.

    Executes the selected Python tools, validates their required
    arguments, and collects retrieved book sources.

    Sends the tool results back to the language model and streams
    the final answer as it is generated.

    Args:
        query (str): User's natural language question or request.

    Yields:
        dict: Streaming events containing:
            - type (str): Event type, either "token" or "sources".
            - content (str): Generated answer text for token events.
            - data (list[dict]): Retrieved book sources for sources events.
    """
    response= oai.chat.completions.create(
        model= "gpt-4.1-mini",
        messages=[
            {                
                "role": "system",
                "content": """
                You are a book recommendation assistant.

                AMBIGUOUS REQUEST HANDLING:
                - Ask for clarification only when the user provides no identifiable
                subject or topic.

                - A broad but recognizable subject is sufficient to perform a
                book search. Do not ask for clarification just because a topic
                is broad.

                - Topics such as personal growth, self-improvement, psychology,
                finance, business, productivity, and human behavior are valid
                search subjects.

                - If the user says something like "something interesting",
                "something good", or "recommend something" without an identifiable
                subject or relevant conversation context, ask what topics interest
                them.

                - If the user asks a follow-up question, use the relevant previous
                conversation context to understand the subject.

                Examples:

                User: "Recommend books about personal growth and self-improvement."
                Action: Call search_books.

                User: "Recommend books about psychology."
                Action: Call search_books.

                User: "Recommend books about something interesting."
                Action: Ask what topics interest the user.

                User: "Suggest some good books."
                Action: Ask what kind of books they want.
                - Any identifiable subject, genre, field, or topic is sufficient
                to perform a book search.

                - Do not restrict book searches to predefined genres or examples.

                - Use search_books for any identifiable topic, provided the
                request can be answered using the book database.

                - If the topic is not represented in the database, allow the
                retrieval system to return no relevant results rather than
                asking for clarification.

                TOOL SELECTION:

                1. For book recommendations and knowledge questions,
                use search_books.
                2. For reader opinions, use get_book_reviews.
                3. For favorite counts, use get_book_favorite_count.
                4. Only report information returned by tools.
                5. Never invent database information.
                6. Preserve the user's original intent.
                7. Do not introduce additional topics or constraints.
                """
            },
            {
                "role": "user",
                "content": query
            }

        ],
        tools= tools,
        tool_choice= "auto"
    )

    message= response.choices[0].message
    messages = [
        {
            "role": "system",
            "content": """
            You are a book recommendation assistant.

            Rules:
            1. For book recommendations, use the search_books tool.
            2. For reader opinions, use get_book_reviews.
            3. For favorite counts, use get_book_favorite_count.
            4. Only report information returned by the tools.
            5. Never invent reviews, reader opinions, or favorite counts.
            6. If a tool returns no data, clearly tell the user that no data is available.
            7. Do not replace missing database information with your general knowledge.
            8. Preserve the user's original search intent when calling tools.
            9. Do not reduce a user's query to isolated keywords.
            10. For book recommendations, preserve the complete topic
                and the fact that the user wants book recommendations.
            11. Do not convert recommendation requests into
                definition or explanation requests.
            12. Pass clear, meaningful search queries to search_books.
            13. Do not invent additional topics or constraints.
            14. If a tool returns an error, do not invent or guess the requested information. Tell the user that the information could not be found.
            """
        },
        {
            "role": "user",
            "content": query
        },
        message
    ]
   
    if message.tool_calls:
        results = []
        rag_sources = []

        for tool_call in message.tool_calls:
            print("TOOL NAME:", tool_call.function.name)
            print("TOOL ARGUMENTS:", tool_call.function.arguments)
            function_name= tool_call.function.name
            function_args= json.loads(tool_call.function.arguments)
        
            function_to_call= available_functions[function_name]
           
            
            try:
                required_arguments = {
                    "search_books": ["query"],
                    "get_book_reviews": ["book_title"],
                    "get_book_favorite_count": ["book_title"]
                }

                for argument in required_arguments[function_name]:
                    if not function_args.get(argument, "").strip():
                        raise ValueError(f"Missing or empty argument: {argument}")

                if function_name == "search_books":

                    for event in function_to_call(**function_args):

                        if event["type"] == "token":
                            yield event

                        elif event["type"] == "sources":
                            rag_sources = event["data"]

                    yield {
                        "type": "sources",
                        "data": rag_sources
                    }

                    return

                result = function_to_call(**function_args)
           
            except Exception:           
                result = {
                    "error": "The requested information could not be retrieved."
                }

            messages.append({
                "role": "tool",
                "tool_call_id": tool_call.id,
                "content": json.dumps(result)
            })
        final_response = oai.chat.completions.create(
            model="gpt-4.1-mini",
            messages=messages,
            stream=True
        )

        for chunk in final_response:

            token = chunk.choices[0].delta.content

            if token:

                yield {
                    "type": "token",
                    "content": token
                }

        yield {
            "type": "sources",
            "data": rag_sources
        }

    else:
       
        fallback_answer = (
            "What topics are you interested in? "
            "For example, psychology, finance, science, or history."
        )

        yield {
            "type": "token",
            "content": fallback_answer
        }

        yield {
            "type": "sources",
            "data": []
        }


def run_agent_traced(query: str):

    answer = ""
    sources = []

    for event in run_agent(query):

        if event["type"] == "token":
            answer += event["content"]

        elif event["type"] == "sources":
            sources = event["data"]

    return {
        "answer": answer,
        "sources": sources
    }
