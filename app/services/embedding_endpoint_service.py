import os
from openai import OpenAI
from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from langchain_text_splitters import RecursiveCharacterTextSplitter


load_dotenv(override=True)
client = OpenAI()

engine = create_engine(
    os.environ["DATABASE_URL"].replace(
        "postgresql://", "postgresql+psycopg2://"
    )
)

text_splitter = RecursiveCharacterTextSplitter.from_tiktoken_encoder(
    encoding_name="cl100k_base",
    chunk_size=500,
    chunk_overlap=60
)


def ingest_documents(book_id: int, description: str):
    """
    Generate embeddings for a book description and store them
    in the PostgreSQL documents table.

    Validates that the description is not empty and that the book ID
    exists in the books table. Splits the description into chunks,
    generates embeddings using OpenAI's text-embedding-3-small model,
    and stores each chunk with its corresponding embedding.

    Deletes previously stored chunks for the book before inserting
    the new chunks to prevent outdated descriptions from remaining.

    Args:
        book_id (int): ID of the book whose description is being ingested.
        description (str): Book description to split and convert into embeddings.

    Returns:
        dict: Contains:
            - message (str): Ingestion status message.
            - processed_chunks (int): Number of description chunks inserted.

    Raises:
        ValueError: If the description is empty or the book ID does not
            exist in the books table.
    """

    description = description.strip()

    if not description:
        raise ValueError("Book description cannot be empty")

    chunks = text_splitter.split_text(description)

    with engine.begin() as connection:

       
        result = connection.execute(
            text("SELECT id FROM books WHERE id = :book_id"),
            {"book_id": book_id}
        )

        if result.fetchone() is None:
            raise ValueError(f"Book with id {book_id} not found")

        
        connection.execute(
            text("DELETE FROM documents WHERE book_id = :book_id"),
            {"book_id": book_id}
        )

        
        for chunk_index, chunk in enumerate(chunks):

            response = client.embeddings.create(
                model="text-embedding-3-small",
                input=chunk
            )

            embedding = response.data[0].embedding

            connection.execute(
                text("""
                    INSERT INTO documents (
                        book_id,
                        chunk_index,
                        description,
                        embedding
                    )
                    VALUES (
                        :book_id,
                        :chunk_index,
                        :description,
                        :embedding
                    )
                """),
                {
                    "book_id": book_id,
                    "chunk_index": chunk_index,
                    "description": chunk,
                    "embedding": str(embedding)
                }
            )

    return {
        "message": f"Embeddings for book_id {book_id} stored successfully",
        "processed_chunks": len(chunks)
    }
