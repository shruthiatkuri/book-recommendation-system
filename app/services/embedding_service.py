import os
import pandas as pd
from openai import OpenAI
from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from langchain_text_splitters import RecursiveCharacterTextSplitter


load_dotenv(override=True)
client= OpenAI()

engine= create_engine(
    os.environ["DATABASE_URL"].replace("postgresql://", "postgresql+psycopg2://")
)

text_splitter = RecursiveCharacterTextSplitter.from_tiktoken_encoder(
    encoding_name="cl100k_base",
    chunk_size=500,
    chunk_overlap=60
)


def ingest_documents():
    """
    Generate embeddings for book description chunks and store them
    in the PostgreSQL documents table.

    Reads book IDs and descriptions from a CSV file, splits non-empty
    descriptions into chunks, generates embeddings using OpenAI's
    text-embedding-3-small model, and inserts the chunks and embeddings
    into the database.

    Skips existing chunks based on the unique combination of book_id
    and chunk_index. Empty descriptions are stored without embeddings.

    Returns:
        dict: Contains:
            - processed_chunks (int): Number of new chunks successfully inserted.
            - message (str): Ingestion status message.
    """

    df= pd.read_csv("corpus_documents/books_with_descriptions_final.csv",
               keep_default_na=False)

    processed=0
   
    with engine.begin() as connection:
        
        for _, row in df.iterrows():

            book_id = int(row["book_id"])
            description = str(row["description"]).strip()
            
            if not description:
                chunks = [""]
            else:
                chunks = text_splitter.split_text(description)

            for chunk_index, chunk in enumerate(chunks):                

                if chunk:
                    response = client.embeddings.create(
                        model="text-embedding-3-small",
                        input=chunk
                    )
                    embedding = response.data[0].embedding
                else:
                    embedding = None

                result= connection.execute(text(
                    """INSERT INTO documents (book_id, chunk_index, description, embedding)
                    VALUES (:book_id, :chunk_index, :description, :embedding)
                    ON CONFLICT (book_id, chunk_index) DO NOTHING
                    """),
                    {
                        "book_id": book_id,
                        "chunk_index": chunk_index,
                        "description": chunk,
                        "embedding": str(embedding) if embedding is not None else None
                    }
                )
                if result.rowcount == 1:
                    processed += 1

        return {
            "processed_chunks": processed,
            "message": "Book description chunks and embeddings stored successfully"
        }

if __name__ == "__main__":
    result = ingest_documents()
    print(result)