"""
This file contains a manual implementation of the RAG pipeline for learning
and understanding its internal workflow. Answer generation
function was implemented and tested manually to understand each component 
and how they work together.

The final RAG application uses a LangChain-based pipeline, implemented in
langchain_rag_service.py, for document retrieval and answer generation. The manual
implementations in this file were used for learning, experimentation, and
testing rather than as part of the final application's execution flow.
"""

import json
from dotenv import load_dotenv
from openai import OpenAI
from app.services.vector_search import retrieve_books
from langsmith import traceable

load_dotenv(override=True)
client= OpenAI()

def extract_streaming_answer(raw_json: str):
    """
    Extract the answer value from a partially received JSON string.

    Searches for the "answer" key in the raw JSON string, locates its
    corresponding string value, and handles escaped characters such
    as quotation marks and backslashes while identifying the end of
    the value.

    If the answer string is incomplete because the JSON response is
    still streaming, attempts to complete the string before parsing it.
    Returns None if the answer key is missing or the value cannot
    be successfully decoded.

    Args:
        raw_json (str): Raw JSON string that may contain a complete
            or partially received answer field.

    Returns:
        str | None: Extracted answer text if successfully decoded;
            otherwise, None.
    """

    marker = '"answer"'

    key_position = raw_json.find(marker)

    if key_position == -1:
        return None

    colon_position = raw_json.find(":", key_position)
    start = raw_json.find('"', colon_position)

    if start == -1:
        return None

    escaped = False

    for i in range(start + 1, len(raw_json)):
        char = raw_json[i]

        if escaped:
            escaped = False

        elif char == "\\":
            escaped = True

        elif char == '"':
            return json.loads(raw_json[start:i + 1])

    try:
        return json.loads(raw_json[start:] + '"')
    except json.JSONDecodeError:
        return None


def generate_answer(query:str):
    """
    Generate a book recommendation answer using retrieval-augmented
    generation (RAG) and stream the response to the caller.

    Rewrites the user's query for better retrieval, retrieves relevant
    books using vector similarity search, and sends the retrieved
    context to the OpenAI language model to generate recommendations.

    Streams the response through two event types:
        - sources: Retrieved book metadata, initially containing all
          retrieved books.
        - token: Newly generated portions of the answer text.

    After generation is complete, parses the JSON response, extracts
    the recommended book IDs, and filters the retrieved sources to
    include only the books recommended by the model.

    Args:
        query (str): Original user query requesting book recommendations.

    Yields:
        dict: Streaming events containing:
            - type (str): Event type, either "sources" or "token".
            - data (list[dict]): Book metadata associated with a
              sources event.
            - content (str): Newly generated answer text associated
              with a token event.

    Raises:
        json.JSONDecodeError: If the completed model response is not
            valid JSON.
        KeyError: If the parsed JSON response does not contain the
            expected "answer" or "recommended_book_ids" keys.
    """

    rewritten_query= rewrite_query(query)

    print("Original query:", query)
    print("Rewritten query:", rewritten_query)
   
    context, sources= retrieve_books(rewritten_query)

    
    response= client.chat.completions.create(
        model= "gpt-4.1-mini",
        messages=[
            {
                "role": "system", 
                "content": """
                You are a book recommendation assistant.
                Recommend books using only the provided context.
                Do not invent book details.
                If the context does not contain relevant books,
                say that you could not find suitable books.
                For every recommended book, include its exact book_id
                from the provided context.
                Do not invent or modify book IDs.
                Only include books you actually recommend.
                Return your response as valid JSON with this structure:
                {
                    "answer": "Your recommendation explanation here",
                    "recommended_book_ids": [62, 96]
                }
                Rules:
                - answer must contain the recommendation explanation.
                - recommended_book_ids must contain the exact book IDs of recommended books.
                - Only include books from the provided context.
                - Do not invent book IDs.
                - Return an empty array if no suitable books are found.
                - Do not include Markdown code fences.
                - Evaluate the retrieved books against the user's original question.
                - Recommend books when their descriptions are relevant to the user's question.
                - Evaluate whether each book directly addresses the main subject requested by the user.
                - A book must provide meaningful information about the requested subject, not merely share a loosely related topic.
                - Do not recommend books solely because they belong to a neighboring or related field.
                - For example, coastal science and marine biology are related fields, but a book about coastal dunes is not automatically a suitable recommendation for marine biology.
                - Recommend only books whose descriptions provide sufficient evidence that they address the requested subject.
                - If none of the retrieved books sufficiently address the requested subject, return an empty recommended_book_ids array and explain that suitable books could not be found in the library.
                - Return an empty recommended_book_ids array only when all retrieved books are entirely unrelated to the user's question.
                """
            },
            {
                "role":"user",
                "content": f"""
                Context:
                {context}
                
                user question:
                {query}
                """
            }
        ],
        response_format={"type": "json_object"},
        stream=True
    )

    yield {
        "type": "sources",
        "data": sources
    }
    
    answer = ""
    displayed_answer = ""

    for chunk in response:
        content = chunk.choices[0].delta.content

        if content:
            answer += content

            partial_answer = extract_streaming_answer(answer)
            
            if partial_answer and partial_answer.startswith(displayed_answer):

                new_content = partial_answer[len(displayed_answer):]

                if new_content:
                    yield {
                        "type": "token",
                        "content": new_content
                    }

                displayed_answer = partial_answer
    data = json.loads(answer)

    final_answer = data["answer"]
    recommended_book_ids = data["recommended_book_ids"]

    recommended_sources = [
        book for book in sources
        if book["book_id"] in recommended_book_ids
    ]

    yield {
        "type": "sources",
        "data": recommended_sources
    }


def rewrite_query(query:str):
    """
    Rewrite a user's query into a clear and grammatically correct
    search query while preserving its original meaning and intent.

    Sends the original query to the OpenAI language model, which
    improves its clarity and grammar without introducing additional
    information, changing book titles or author names, or altering
    the requested action.

    The rewritten query is used by the retrieval pipeline to improve
    semantic search results.

    Args:
        query (str): Original user query to be rewritten.

    Returns:
        str: Rewritten search query with improved clarity and grammar.
    """

    response= client.chat.completions.create(
        model= "gpt-4.1-mini",
        messages=[
            {
                "role": "system",
                "content":"""
                You are a search query rewriting assistant.

                Rewrite the user's query into a clear,
                grammatically correct search query.

                Rules:
                - Preserve the original meaning.
                - Do not add new information.
                - Keep book titles and author names unchanged.
                - Do not answer the question.
                - Return only the rewritten query.
                - Do not assume additional details about a book, author, series, genre, or topic.
                - Do not expand a book title into a series name.
                - Preserve the exact entities mentioned by the user.
                - Only improve clarity and grammar.
                - Preserve the user's search intent exactly.
                - If the user asks for book recommendations,
                keep the rewritten query focused on finding books.
                - Do not convert recommendation requests into
                definition or explanation requests.
                - Preserve the action requested by the user,
                such as recommend, find, compare, or explain.
                - Do not remove important words that describe
                what the user wants to retrieve."""
            },
            {
                "role": "user",
                "content": query
            }
        ]
    )

    return response.choices[0].message.content.strip()


    

    