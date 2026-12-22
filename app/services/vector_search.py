"""
This file contains a manual implementation of vector seacrh RAG pipeline for learning
and understanding its internal workflow.Retrieval function was implemented and tested manually to understand each component 
and how they work together.

The final RAG application uses a LangChain-based pipeline, implemented in
langchain_rag_service.py, for document retrieval and answer generation. The manual
implementations in this file were used for learning, experimentation, and
testing rather than as part of the final application's execution flow.
"""

import os
import psycopg
from openai import OpenAI
from sqlalchemy import create_engine, text
from pgvector.psycopg import register_vector
from dotenv import load_dotenv
from langsmith import traceable

load_dotenv(override= True)

client= OpenAI()
conn= psycopg.connect(os.environ["DATABASE_URL"])
register_vector(conn)

def create_query_embedding(query:str):
    """
    Generate an embedding vector for a user query using OpenAI's
    text-embedding-3-small model.

    Converts the input text into a numerical vector representation
    that captures its semantic meaning. The generated embedding can
    be used for similarity searches against stored book embeddings
    in the PostgreSQL vector database.

    Args:
        query (str): User's search query to convert into an embedding.

    Returns:
        list[float]: Numerical embedding vector representing the
            semantic meaning of the input query.
    """
    
    response= client.embeddings.create(
        model="text-embedding-3-small",
        input= query
    )

    return response.data[0].embedding

def search_books(query:str, limit:int= 5):
    """
    Retrieve books that are semantically similar to a user query
    using vector similarity search.

    Generates an embedding for the input query and compares it
    against stored book description embeddings using PostgreSQL's
    pgvector cosine distance operator. Joins the documents table
    with the books table to retrieve book metadata and descriptions,
    then returns the closest matches.

    Args:
        query (str): User's search query used to find semantically
            relevant books.
        limit (int): Maximum number of matching books to retrieve.
            Defaults to 5.

    Returns:
        list[tuple]: A list of tuples containing the retrieved
            book ID, title, author, description, and cosine
            distance score, ordered from most similar to least
            similar.
    """

    query_embedding= create_query_embedding(query)

    with conn.cursor() as cur:
        cur.execute("""
            WITH ranked_chunks AS (
                SELECT b.id, b.title, b.author, d.description, d.embedding <=> %s::vector AS distance,
                    ROW_NUMBER() OVER (
                        PARTITION BY b.id
                        ORDER BY d.embedding <=> %s::vector
                    ) AS chunk_rank
                FROM documents d
                JOIN books b ON b.id = d.book_id
            )
            SELECT id, title, author, description, distance
            FROM ranked_chunks
            WHERE chunk_rank = 1
            ORDER BY distance
            LIMIT %s;""",
            (query_embedding, query_embedding, limit)
            )
        result= cur.fetchall()
        #print("RETRIEVAL COMPLETED", flush=True)
        #print("NUMBER OF RESULTS:", len(result), flush=True)
        #print("RETRIEVED BOOKS:", result, flush=True)

    return result


def retrieve_books(query: str, limit: int= 5):
    """
    Retrieve relevant books and prepare their information as context
    and source metadata for the RAG pipeline.

    Calls search_books() to perform vector similarity search and
    retrieve the most relevant books. Formats the retrieved book
    information into a context string that can be passed to the LLM
    for answer generation and collects book metadata in a separate
    sources list for reference.

    Args:
        query (str): User's search query used to retrieve relevant books.
        limit (int): Maximum number of books to retrieve.
            Defaults to 5.

    Returns:
        tuple: A tuple containing:
            - context (str): Formatted text containing the retrieved
              books' IDs, titles, authors, and descriptions.
            - sources (list[dict]): List of dictionaries containing
              the retrieved books' IDs, titles, authors, and
              descriptions.
    """
    results= search_books(query, limit)

    context= ""
    sources= []

    for book in results:
        book_id, title, author, description, distance= book

        context += f"""
        Book ID: {book_id}
        Title: {title}
        Author: {author}
        Description: {description}
        """

        sources.append({
            "book_id": book_id,
            "title": title,
            "author": author,
            "description": description
        })

    return context,sources

