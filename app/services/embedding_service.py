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

def ingest_documents():
    """
    Generate embeddings for book descriptions and store them in the
    PostgreSQL documents table.

    Reads book IDs and descriptions from a CSV file, skips empty
    descriptions and books that already have embeddings, generates
    embeddings using OpenAI's text-embedding-3-small model, and
    inserts the descriptions and embeddings into the database.

    Returns:
        dict: A dictionary containing:
            - pocessed (int): Number of book embeddings successfully
              processed and inserted.
            - message (str): Confirmation message indicating that
              book embeddings were stored successfully.
    """

    df= pd.read_csv("corpus_documents/books_with_descriptions.csv",
               keep_default_na=False)

    df= df[["book_id", "description"]]

    df= df[df["description"].str.strip() !=""]
    processed=0
    with engine.begin() as connection:
        existing_ids = set(
            connection.execute(
                text("SELECT book_id FROM documents")
            ).scalars().all()
        )
        
        for _, row in df.iterrows():


            book_id= int(row["book_id"])
            
            if book_id in existing_ids:
                continue
            
            description= row["description"].strip()

            response= client.embeddings.create(
                model= "text-embedding-3-small",
                input= description
            )

            embedding= response.data[0].embedding

            connection.execute(text(
                """INSERT INTO documents (book_id, description, embedding)
                VALUES (:book_id, :description, :embedding)
                ON CONFLICT (book_id) DO NOTHING
                """),
                {
                    "book_id": book_id,
                    "description": description,
                    "embedding": str(embedding)
                }
            )
            existing_ids.add(book_id)
            processed += 1

    return {
        "processed": processed,
        "message": "Book embeddings stored sucessfully"
    }

if __name__ == "__main__":
    result = ingest_documents()
    print(result)