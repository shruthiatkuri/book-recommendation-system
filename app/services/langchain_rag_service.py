import os
from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from langchain_openai import OpenAIEmbeddings
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from app.schemas import BookRecommendation
from typing import Any
from langchain_core.documents import Document
from langchain_core.retrievers import BaseRetriever
from langchain_core.callbacks import CallbackManagerForRetrieverRun
from langchain_core.runnables import RunnablePassthrough
from langchain_core.tools import tool
from langchain.tools import ToolRuntime
from langchain_core.messages import HumanMessage


load_dotenv(override=True)

engine = create_engine(
    os.environ["DATABASE_URL"].replace(
        "postgresql://",
        "postgresql+psycopg2://"
    )
)

embeddings = OpenAIEmbeddings(
    model="text-embedding-3-small"
)

class BookRetriever(BaseRetriever):
    """
    Retrieve relevant book description chunks using vector similarity search.

    Uses an embedding model to convert the user's query into a vector
    and PostgreSQL with pgvector to find the most semantically similar
    book description chunks.

    Attributes:
        engine (Any): SQLAlchemy database engine used to connect to PostgreSQL.
        embeddings (Any): Embedding model used to generate query embeddings.
        k (int): Maximum number of relevant document chunks to retrieve.
    """

    engine: Any
    embeddings: Any
    k: int = 5

    def _get_relevant_documents(
        self,
        query: str,
        *,
        run_manager: CallbackManagerForRetrieverRun
    ) -> list[Document]:
        """
        Retrieve the most relevant book description chunks for a query.

        Converts the query into an embedding, performs cosine distance
        search against stored document embeddings, and retrieves the
        top-k matching chunks along with their book metadata.

        Args:
            query (str): User's search query.
            run_manager (CallbackManagerForRetrieverRun): Callback manager
                used by LangChain to track the retriever execution.

        Returns:
            list[Document]: Retrieved document chunks containing the
                book description as page content and book information
                as metadata.
        """

        query_embedding = self.embeddings.embed_query(query)

        with self.engine.connect() as connection:

            results = connection.execute(
                text("""
                    SELECT
                        d.book_id,
                        b.title,
                        b.author,
                        d.chunk_index,
                        d.description
                    FROM documents d
                    JOIN books b ON d.book_id = b.id
                    WHERE d.embedding IS NOT NULL
                    ORDER BY d.embedding <=> CAST(:query_embedding AS vector)
                    LIMIT :k
                """),
                {
                    "query_embedding": str(query_embedding),
                    "k": self.k
                }
            ).fetchall()

        return [
            Document(
                page_content=row.description,
                metadata={
                    "book_id": row.book_id,
                    "title": row.title,
                    "author": row.author,
                    "chunk_index": row.chunk_index
                }
            )
            for row in results
        ]

retriever = BookRetriever(
    engine=engine,
    embeddings=embeddings,
    k=5
)


llm = ChatOpenAI(
    model="gpt-4.1-mini",
    temperature=0
).with_structured_output(BookRecommendation)

prompt = ChatPromptTemplate.from_template("""
You are a book recommendation assistant.

Recommend books using only the provided context.
Do not invent book details.

For every recommended book, include its exact book_id
from the provided context.
Do not invent or modify book IDs.

Evaluate the retrieved books against the user's original question.
Recommendation quantity:
- For general recommendation requests, recommend up to 5 suitable books.
- Recommend at least 3 books when 3 or more relevant books
  are available in the provided context.
- If fewer than 3 relevant books are available, recommend
  all suitable books.
- Never recommend the same book more than once.
- For a query asking about one specific book, return only
  that book if it exists in the context.
Rules:
- Recommend only books whose descriptions provide sufficient evidence
  that they address the requested subject.
- Do not recommend books solely because they belong to a neighboring
  or loosely related field.
- A book must provide meaningful information about the requested subject.
- If no retrieved books sufficiently address the user's question,
  explain that suitable books could not be found.
- Never answer factual questions about a book using your pretrained knowledge.
- A book can only be mentioned if its exact title and book_id
  are present in the provided context.
- If the provided context does not contain the requested book,
  explicitly state that the book is not available in the library.
- Do not identify, guess, or suggest a book based on external knowledge.
- Return an empty recommended_books list if no suitable books
  are found.
- Only include books from the provided context.

RESPONSE INSTRUCTIONS:

1. Write a separate paragraph for every recommended book.
2. Each paragraph must describe exactly one book in one or two sentences.
3. End every paragraph with its exact book ID in this format: Book ID: 1424.
4. Do not combine multiple books into one paragraph.
5. Separate paragraphs with a blank line.
6. recommended_books must contain the book_id and full description
   of each recommended book.
7. Copy descriptions exactly from the provided context.
8. Never invent, modify, or generate book IDs or descriptions.
9. Only recommend books supported by the provided context.
10. If no suitable books are found, return an empty recommended_books list
   and explain why in answer.
Book information:
{context}

User question:
{question}
""")

# Retrieve relevant book description chunks for the user's question
# and combine their content into a single context string.
retrieval_chain = (
    RunnablePassthrough.assign(
        source_documents=lambda x: retriever.invoke(x["question"])
    )
    .assign(
        context=lambda x: "\n\n".join(
            doc.page_content
            for doc in x["source_documents"]
        )
    )
)


def format_docs(docs):
    """
    Format retrieved book documents into a structured context string.

    Extracts book metadata and description content from each retrieved
    document and combines them into a single string. This formatted
    context can be passed to the LLM to generate book recommendations
    based on the retrieved information.

    Args:
        docs (list[Document]): Retrieved book documents containing
            descriptions and metadata.

    Returns:
        str: Formatted string containing the book ID, title, author,
            and description for each retrieved document.
    """

    return "\n\n".join(
        f"Book ID: {doc.metadata['book_id']}\n"
        f"Title: {doc.metadata['title']}\n"
        f"Author: {doc.metadata['author']}\n"
        f"Description: {doc.page_content}"
        for doc in docs
    )

# Retrieve relevant book documents, format them into context,
# and pass the context and user's question to the prompt and LLM
# to generate a structured book recommendation.
rag_chain = (
    RunnablePassthrough.assign(
        docs=lambda x: retriever.invoke(x["question"])
    )
    .assign(
        context=lambda x: format_docs(x["docs"])
    )
    .assign(
        answer=(
            {
                "context": lambda x: x["context"],
                "question": lambda x: x["question"]
            }
            | prompt
            | llm
        )
    )
)


def run_rag(question: str):
    """
    Generate book recommendations using the retrieval-augmented generation pipeline.

    Invokes the RAG chain with the user's question to retrieve relevant
    book description chunks and generate a structured recommendation.

    Matches the recommended book IDs returned by the LLM with the
    retrieved documents to obtain their titles, authors, and descriptions.
    Combines multiple retrieved chunks belonging to the same recommended
    book into a single description.

    Args:
        question (str): User's question or topic for book recommendations.

    Returns:
        dict: Contains:
            - answer (str): Generated recommendation response.
            - recommended_books (list[dict]): Recommended books with
                their IDs, titles, authors, and descriptions.
    """

    result = rag_chain.invoke({
        "question": question
    })
    
    recommendation = result["answer"]

    recommended_books = []

    for book in recommendation.recommended_books:

        matching_docs = [
            doc for doc in result["docs"]
            if doc.metadata["book_id"] == book.book_id
        ]

        if matching_docs:
            recommended_books.append({
                "book_id": book.book_id,
                "title": matching_docs[0].metadata["title"],
                "author": matching_docs[0].metadata["author"],
                "description": "\n\n".join(
                    doc.page_content for doc in matching_docs
                )
            })

    return {
        "answer": recommendation.answer,
        "recommended_books": recommended_books
    }


@tool
def search_books(runtime: ToolRuntime):
    """
    Search the book database to answer questions about book
    information, descriptions, authors, genres, publication
    details, and book recommendations.

    Use this tool when the user asks to:
    - Get information or an overview of a specific book.
    - Understand what a book is about.
    - Find or discover books.
    - Get book recommendations based on a topic or interest.

    Do not use this tool for reader reviews or favorite counts.
    Dedicated tools are available for those requests.

    Retrieve the exact latest user question from the agent
    conversation state without modifying or rewriting it.
    """

    messages = runtime.state["messages"]

    question = next(
        message.content
        for message in reversed(messages)
        if isinstance(message, HumanMessage)
    )
    print("search_books ARGUMENT:", question, flush=True)

    return run_rag(question)

