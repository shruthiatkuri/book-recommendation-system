# AI-Powered Book Recommendation System

An AI-powered book recommendation application that combines a personal digital library with conversational book discovery. Users can manage their reading activity, share reviews, discover books through semantic search, and ask follow-up questions using an LLM-powered assistant.

## Project Links

- **Live Application:** http://43.202.215.135:8501/recommend_books
- **API Documentation:** http://43.202.215.135:8000/docs
- **GitHub Repository:** https://github.com/shruthiatkuri/book-recommendation-system

## Table of Contents

- [Overview](#overview)
- [Features](#features)
- [How the AI Assistant Works](#how-the-ai-assistant-works)
- [Architecture](#architecture)
- [Technology Stack](#technology-stack)
- [Getting Started](#getting-started)
  - [Prerequisites](#prerequisites)
  - [Run Locally](#run-locally)
  - [Run with Docker Compose](#run-with-docker-compose)
- [Environment Variables](#environment-variables)
- [API Usage](#api-usage)
- [Run Tests](#run-tests)
- [Observability with LangSmith](#observability-with-langsmith)
- [Live Application](#live-application)

---

## Overview

The application brings three reading-related capabilities into one platform:

1. **Personal Library Management:** Users can organize their books, track reading progress, and manage their personal bookshelf.
2. **Reader Reviews:** Users can create, view, update, and delete their own reviews. Other readers can use these reviews when deciding what to read.
3. **AI-Powered Book Discovery:** Users can ask natural-language questions to discover books by topic and retrieve book information, reader reviews, and favorite counts through a conversational AI assistant.

The backend is built with FastAPI and PostgreSQL. JWT authentication secures user-specific operations, while the AI assistant combines OpenAI models, Retrieval-Augmented Generation (RAG), pgvector, and tool calling to answer book-related questions.

## Features

### User Authentication and Access Control

- User registration and login.
- JWT-based authentication for protected API endpoints.
- Role-based access control for administrative book-management operations.
- User-specific access restrictions for bookshelf and review operations.

### Book Catalogue

- Browse available books.
- Retrieve individual books by ID.
- View book details, including title, author, genre, and publication year.
- Allow authorized administrators to create, update, and delete book records.

### Personal Digital Library

- Add books to a personal bookshelf.
- Track reading status: `read` or `currently_reading`.
- Mark books as favorites.
- View, update, and remove personal bookshelf entries.

### Book Reviews

- View reviews associated with a book.
- Add reviews for books.
- Update or delete reviews owned by the authenticated user.
- Display reviewer information alongside review content.

### AI-Powered Book Assistant

- Retrieve books relevant to a user's topic or question.
- Answer book-related questions using retrieved book information.
- Retrieve actual reader reviews for a specific book.
- Retrieve the favorite count for a specific book.
- Understand follow-up questions using relevant conversation context.
- Stream generated responses to the Streamlit interface.

---

## How the AI Assistant Works

The AI assistant combines a Retrieval-Augmented Generation (RAG) pipeline with an LLM-powered agent that can select and execute backend tools.

### 1. Retrieval-Augmented Generation (RAG)

The RAG pipeline retrieves relevant book descriptions before the LLM generates an answer.

**Retrieval workflow:**

1. The user's question is processed and, when relevant, rewritten using conversation context.
2. The query is converted into an embedding using OpenAI's `text-embedding-3-small` model.
3. PostgreSQL with pgvector compares the query embedding against stored book-description embeddings using cosine distance.
4. The most relevant book descriptions are retrieved as context.
5. The LLM uses the retrieved context to generate a natural-language response.
6. The application returns the recommended books as sources.

The `documents` table stores book descriptions and their corresponding vector embeddings. Each document is associated with a book record.

### 2. Agent Tools

For questions that require information beyond semantic book retrieval, the agent can select a dedicated backend tool.

| Tool | Purpose |
|---|---|
| `search_books` | Searches the book knowledge base through the RAG pipeline. |
| `get_book_reviews` | Retrieves reviews and reviewer information for a specific book. |
| `get_book_favorite_count` | Retrieves the number of users who favorited a specific book. |

The agent determines which tool is appropriate based on the user's question, supplies the required arguments, and receives the tool result. It then uses the returned information to formulate a natural-language response.

The LLM does not directly query database tables. Database access is handled by backend functions exposed through the tools.

### 3. Contextual Conversations

The assistant uses relevant earlier messages to interpret follow-up questions. This allows users to continue a conversation without repeating book titles or topics.

**Example conversation:**

```text
User: In The Girl with the Dragon Tattoo, who hires Mikael Blomkvist and Lisbeth Salander to investigate Harriet Vanger's disappearance?

User: What is his relationship with Harriet Vanger?

User: What other information does the book reveal about the Vanger family's involvement in the disappearance?

User: What do readers think about this book?
```

The assistant uses conversation context to resolve references such as "those books" and select the appropriate capability, such as book retrieval or review retrieval.

### Example Questions

**Book Discovery**

- Recommend books that explain how human behavior influences financial decisions.
- Find books about life sciences and human life.
- Suggest travel books about different cultures and destinations.
- Recommend books about psychology and social interactions.

**Reviews and Favorites**

- What do readers think about *Stories about Stories*?
- Who wrote the reviews for this book?
- How many users have favorited *Stories about Stories*?

**Follow-up Questions**

- What do readers think about those books?
- Are they suitable for beginners?
- Can you recommend something more practical?

---

## Architecture

The application uses FastAPI for backend operations, PostgreSQL for application data and vector storage, Redis for caching and conversation context, and Streamlit for the user interface.

### System Architecture

![System Architecture](screenshots/system-architecture.png)

**Request flow:**

1. The user signs in through the Streamlit interface and receives a JWT access token.
2. Streamlit sends authenticated requests to FastAPI.
3. When the user asks an AI-related question, the backend processes the query and checks the cache.
4. On a cache miss, the agent selects the appropriate tool.
5. The book-search tool executes the RAG retrieval workflow. The review and favorite tools retrieve their respective database information.
6. The agent uses the tool results to prepare the response.
7. FastAPI streams the generated answer and returns source information to Streamlit.

---

## Technology Stack

| Component | Technology | Purpose |
|---|---|---|
| Backend API | FastAPI | REST endpoints, authentication, and application logic |
| Frontend | Streamlit | Login and conversational AI interface |
| Database | PostgreSQL | Users, books, bookshelves, and reviews |
| Vector Search | pgvector | Similarity search over book descriptions |
| Cache and Conversation Context | Redis | Query caching and conversation history |
| LLM | OpenAI `gpt-4.1-mini` | Answer generation and tool selection |
| Embeddings | OpenAI `text-embedding-3-small` | Query and book-description embeddings |
| Agent Tools | OpenAI Function/Tool Calling | Book search, review retrieval, and favorite counts |
| Tracing and Evaluation | LangSmith | LLM workflow tracing and evaluation |
| Containerization | Docker Compose | Multi-service application deployment |

---

## Getting Started

### Prerequisites

Install or configure the following before starting:

- Python 3.11
- PostgreSQL with the pgvector extension
- Redis
- Git
- Docker and Docker Compose (for containerized execution)
- OpenAI API key
- Books API key (optional, if retrieving descriptions from an external book-data source)
- LangSmith API key (optional, for tracing)

### Run Locally

#### 1. Clone the Repository

```bash
git clone https://github.com/shruthiatkuri/book-recommendation-system
cd book-recommendation-system
```

#### 2. Create and Activate a Virtual Environment

**Windows PowerShell:**

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

**macOS / Linux:**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

#### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

#### 4. Configure Environment Variables

Create a `.env` file in the project root using `.env.example` as a reference.

Add the required database connection details and API keys.

See [Environment Variables](#environment-variables) for details.

#### 5. Create and Initialize the Database

Create a PostgreSQL database, enable the pgvector extension, and execute the project's SQL initialization file:

```bash
psql -U [POSTGRES_USER] -d [DATABASE_NAME] -f database/init.sql
```

The initialization file creates the application schema and inserts the project's seed data.

Ensure that the database name and credentials in `DATABASE_URL` match the database you created.

#### 6. Start Redis

Start your local Redis server and ensure the host and port match the application's Redis configuration.

#### 7. Prepare Book Descriptions and Generate Embeddings

The RAG feature requires book descriptions and their corresponding embeddings in the `documents` table.

If preparing the knowledge base yourself:

1. Export book IDs, titles, and authors from the `books` table.
2. Retrieve descriptions for those books from a book-data source.
3. Prepare a CSV containing the matching book IDs and descriptions.
4. Place the CSV at the path expected by `app/services/embedding_service.py`.
5. Run the ingestion module:

```bash
python -m app.services.embedding_service
```

The ingestion process generates embeddings and stores the descriptions and vectors in the `documents` table. It skips books that already have embeddings.

**Important:** Book IDs in the CSV must match the corresponding records in the `books` table. Verify the CSV path in `embedding_service.py` before running ingestion.

#### 8. Start the Backend and Frontend

Start FastAPI:

```bash
uvicorn app.main:app --reload
```

Start Streamlit in a second terminal:

```bash
streamlit run streamlit_app.py
```

Open the applications:

- **Streamlit:** http://localhost:8501
- **FastAPI documentation:** http://localhost:8000/docs

Register or log in to access the application.

---

### Run with Docker Compose

Docker Compose starts all application services together:

- PostgreSQL with pgvector
- Redis
- FastAPI
- Streamlit

#### 1. Clone the Repository and Configure the Environment

```bash
git clone https://github.com/shruthiatkuri/book-recommendation-system
cd book-recommendation-system
```

Create a `.env` file from `.env.example` and configure the required variables.

#### 2. Prepare the Book-Description CSV

Place the CSV used for embedding ingestion at:

```text
corpus_documents/books_with_descriptions.csv
```

The Docker Compose configuration mounts this folder into the API container.

Ensure that the path in `embedding_service.py` matches the mounted container path.

#### 3. Build and Start the Containers

```bash
docker compose up -d --build
```

#### 4. Check Container Status

```bash
docker compose ps
```

Wait until PostgreSQL and Redis report healthy status and the API and Streamlit services are running.

#### 5. Ingest Book Descriptions and Embeddings

The database schema and seed data are initialized through the SQL file mounted in the PostgreSQL container.

**Note:** The initialization script runs when PostgreSQL creates a new, empty data directory. It does not execute again on every restart.

After the containers are running, execute the ingestion module inside the API container:

```bash
docker compose exec api python -m app.services.embedding_service
```

This reads the mounted CSV, generates embeddings using OpenAI, and inserts the descriptions and vectors into the `documents` table.

#### 6. Open the Application

- **Streamlit:** http://localhost:8501
- **FastAPI documentation:** http://localhost:8000/docs

**Docker networking note:** The Streamlit container must communicate with FastAPI using the Docker Compose service address `http://api:8000`, not `127.0.0.1`. The browser accesses Streamlit through `localhost:8501`.

---

## Environment Variables

Create a `.env` file in the project root. Do not commit this file or expose its secrets.

| Variable | Description |
|---|---|
| `DATABASE_URL` | PostgreSQL connection URL. Use `localhost` for local execution and the Compose database service name (for example, `db`) from inside Docker. |
| `SECRET_KEY` | Secret used to sign and validate JWT access tokens. |
| `TEST_DATABASE_URL` | Connection URL for the separate test database. |
| `BOOKS_API` | API key for the external book-data source used to retrieve book descriptions, if applicable. |
| `OPENAI_API_KEY` | OpenAI API key used for LLM responses and embedding generation. |
| `LANGSMITH_API_KEY` | API key used to send traces to LangSmith. |
| `LANGSMITH_PROJECT` | LangSmith project name under which traces are organized. |
| `LANGSMITH_TRACING` | Enables or disables LangSmith tracing. Set to `true` when tracing is required. |

See `.env.example` for the environment variable names expected by the project.

**Security:**

- Keep real credentials in `.env`.
- Use placeholder values in `.env.example`.
- Never commit real API keys, database passwords, or JWT secrets.
- Keep test database credentials separate from application database credentials.

---

## API Usage

The FastAPI service exposes endpoints for authentication, book management, personal bookshelf operations, reviews, and AI-powered recommendations.

Interactive API documentation:

[Open FastAPI Swagger Documentation](http://43.202.215.135:8000/docs)

### 1. Authenticate

The login endpoint accepts form data and returns an access token.

```bash
curl -X POST "http://localhost:8000/token" \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=[USERNAME]&password=[PASSWORD]"
```

Use the returned `access_token` as a Bearer token when calling protected endpoints.

### 2. Read the Book Catalogue

Example authenticated request:

```bash
curl -X GET "http://localhost:8000/books" \
  -H "Authorization: Bearer [ACCESS_TOKEN]"
```

### 3. Ask the AI Assistant

The recommendation endpoint accepts a question and a session ID. The response is streamed to the client.

```bash
curl -N -X POST "http://localhost:8000/recommend_books" \
  -H "Authorization: Bearer [ACCESS_TOKEN]" \
  -H "Content-Type: application/json" \
  -d '{
    "query": "Recommend books about human behavior and financial decision-making.",
    "session_id": "[SESSION_ID]"
  }'
```

Replace the placeholders with your credentials and a session ID.

Use the same session ID when continuing a conversation so the application can associate follow-up questions with the relevant conversation context.

For additional endpoints, request schemas, CRUD operations, and response formats, refer to the FastAPI Swagger documentation.

---

## Run Tests

The project uses a separate test database to prevent tests from modifying application data.

### 1. Configure the Test Database

Create the test database and configure `TEST_DATABASE_URL` in `.env`.

### 2. Run the Test Suite

```bash
pytest
```

Run an individual test file:

```bash
pytest tests/test_books.py
```

Ensure that the test database is available and that `tests/conftest.py` points to `TEST_DATABASE_URL` before running tests.

---

## Observability with LangSmith

LangSmith is used to trace and inspect the AI workflow, including query processing, retrieval, agent execution, tool selection, and answer generation.

The tracing workflow covers:

- Contextual query rewriting.
- Agent execution and tool selection.
- RAG query processing and retrieval.
- Vector search over book descriptions.
- Answer generation.

**LangSmith Project:** `book-recommendation-project`

### Trace Screenshots

![LangSmith Tracing](screenshots/langsmith-tracing.png)


---

## Live Application

The application is deployed using Docker Compose on an AWS Lightsail server.

### Application Links

- **Live Streamlit Application:** http://43.202.215.135:8501/recommend_books
- **FastAPI Swagger Documentation:** http://43.202.215.135:8000/docs
### Application Screenshots

**Streamlit Interface**

![Book Recommendation Application](screenshots/book_recommendation_demo.png)

**FastAPI Swagger Documentation**

![FastAPI Swagger Documentation](screenshots/swagger.png)

