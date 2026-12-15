import os
import pandas as pd

from openai import OpenAI
from dotenv import load_dotenv
from sqlalchemy import create_engine, text


load_dotenv(override=True)
client= OpenAI()

engine= create_engine(
    os.environ["DATABASE_URL"].replace("postgresql://", "postgresql+psycopg2://")
)

def ingest_documents(book_id:int, description:str):
    """
    Generate an embedding for a book description and store it in the
    PostgreSQL documents table.

    Verifies that the book exists in the books table, generates an
    embedding using OpenAI's text-embedding-3-small model, and inserts
    the description and embedding into the documents table. If an
    embedding already exists for the book, updates the existing record.

    Args:
        book_id (int): Unique ID of the book whose description is
            being embedded.
        description (str): Text description of the book used to
            generate the embedding.

    Returns:
        dict: A dictionary containing a success message with the
            corresponding book ID.

    Raises:
        ValueError: If the specified book ID does not exist in the
            books table.
    """

    with engine.begin() as connection:

        result = connection.execute(
            text("SELECT id FROM books WHERE id = :book_id"),
            {"book_id": book_id}
        )

        if result.fetchone() is None:
            raise ValueError(f"Book with id {book_id} not found")
    
    
        response= client.embeddings.create(
            model= "text-embedding-3-small",
            input= description
        )

        embedding= response.data[0].embedding    

        connection.execute(text(
            """INSERT INTO documents (book_id, description, embedding)
            VALUES (:book_id, :description, :embedding)
            ON CONFLICT (book_id)
            DO UPDATE SET
            description= EXCLUDED.description,
            embedding= EXCLUDED.embedding"""),

            {
                "book_id": book_id,
                "description": description,
                "embedding": str(embedding)
            }
        )
                
    
    return {
        "message": f"Embeddings for book_id {book_id} stored successfully"
    }