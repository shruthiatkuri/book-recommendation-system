from datetime import datetime, date
from pydantic import BaseModel, EmailStr, Field, ConfigDict
from enum import Enum


class BooksOut(BaseModel):
    """Schema for returning book information through the API.

    Supports creating a Pydantic model from SQLAlchemy ORM objects
    using attribute-based data extraction.

    Attributes:
        id: Unique identifier of the book.
        title: Title of the book.
        author: Name of the book's author.
        genre: Genre or category of the book.
        published_year: Year the book was published, if available.
        created_at: Timestamp indicating when the book was added to the database.
    """

    model_config= ConfigDict(from_attributes=True)

    id: int
    title: str
    author: str
    genre:str
    published_year:int | None=None
    created_at: datetime


class BookCreate(BaseModel):
    """Schema for validating new book creation data.

    Defines the information required to add a new book to the library.

    Attributes:
        title: Title of the book.
        author: Name of the book's author.
        genre: Genre or category of the book.
        published_year: Year the book was published, if available.
    """
    
    title: str
    author: str
    genre: str
    published_year: int | None=None


class BookUpdate(BaseModel):
    """Schema for validating book update data.

    Allows partial updates to an existing book by providing
    only the fields that need to be changed.

    Attributes:
        author: Updated name of the book's author, if provided.
        genre: Updated genre or category of the book, if provided.
        published_year: Updated publication year, if provided.
    """

    author: str | None=None
    genre: str | None=None
    published_year: int |None=None


class MyshelfStatus(str, Enum):
    """Defines the allowed reading statuses for a user's book shelf.

    Members:
        read: Indicates that the user has completed reading the book.
        currently_reading: Indicates that the user is currently reading the book.
    """

    read= "read"
    currently_reading= "currently_reading"


class MyshelfOut(BaseModel):
    """Schema for returning a user's book shelf information through the API.

    Supports creating a Pydantic model from SQLAlchemy ORM objects
    using attribute-based data extraction.

    Attributes:
        my_id: Unique identifier of the shelf entry.
        user_id: Identifier of the user who owns the shelf entry.
        book_id: Identifier of the book added to the shelf.
        status: Reading status of the book.
        is_favorite: Indicates whether the book is marked as a favorite.
        created_at: Timestamp indicating when the book was added to the shelf.
    """

    model_config= ConfigDict(from_attributes=True)
   
    my_id: int
    user_id: int
    book_id: int
    status: str
    is_favorite: bool
    created_at: datetime


class MyshelfCreate(BaseModel):
    """Schema for validating data when adding a book to a user's shelf.

    Defines the book and optional reading preferences provided
    when creating a new shelf entry.

    Attributes:
        book_id: Identifier of the book to add to the user's shelf.
        status: Reading status of the book, if provided.
        is_favorite: Indicates whether the book should be marked as a favorite.
    """

    book_id: int
    status: MyshelfStatus | None=None
    is_favorite: bool | None= None


class MyshelfUpdate(BaseModel):
    """Schema for validating updates to an existing user's shelf entry.

    Allows partial updates to a shelf entry by providing only
    the fields that need to be changed.

    Attributes:
        book_id: Identifier of the replacement book, if provided.
        status: Updated reading status of the book, if provided.
        is_favorite: Updated favorite status of the book, if provided.
    """
    
    book_id: int |None=None
    status: MyshelfStatus | None=None
    is_favorite: bool | None= None


class ReviewOut(BaseModel):
    """Schema for returning a user's book review through the API.

    Supports creating a Pydantic model from SQLAlchemy ORM objects
    using attribute-based data extraction.

    Attributes:
        id: Unique identifier of the review.
        user_id: Identifier of the user who submitted the review.
        book_id: Identifier of the book being reviewed.
        review: Text content of the user's review.
    """

    model_config= ConfigDict(from_attributes=True)
    id: int 
    user_id: int 
    book_id: int
    review: str


class ReviewCreate(BaseModel):
    """Schema for validating data when a user submits a book review.

    Defines the book and review content required to create a new review.

    Attributes:
        book_id: Identifier of the book being reviewed.
        review: Text content of the review submitted by the user.
    """
    
    book_id: int 
    review: str


class ReviewUpdate(BaseModel):
    """Schema for validating updates to an existing book review.

    Allows partial updates to a review by providing only the fields
    that need to be changed.

    Attributes:
        book_id: Identifier of the replacement book, if provided.
        review: Updated text content of the review, if provided.
    """

    book_id: int | None= None
    review: str  | None= None


class IngestionRequest(BaseModel):
    """Schema for validating book data submitted for document ingestion.

    Defines the book identifier and description that will be processed
    into text chunks and vector embeddings for the RAG pipeline.

    Attributes:
        book_id: Identifier of the book associated with the document.
        description: Book description to be split into chunks and converted
            into vector embeddings.
    """

    book_id: int
    description: str


class RecommedBooks(BaseModel):
    """Schema for validating book recommendation requests.

    Defines the user's query and conversation session identifier
    used by the recommendation system to generate contextual responses.

    Attributes:
        query: User's natural-language request describing the books or
            topics they want recommendations about.
        session_id: Identifier used to maintain conversation context
            across multiple requests within the same session.
    """

    query: str
    session_id: str


class RecommendedBook(BaseModel):
    """Schema for representing a book retrieved for recommendation.

    Stores the book identifier and its description retrieved from
    the vector database to provide context for the recommendation process.

    Attributes:
        book_id: Identifier of the recommended book.
        description: Book description used as contextual information
            for generating recommendations.
    """

    book_id: int
    description: str


class BookRecommendation(BaseModel):
    """Schema for returning the generated book recommendation response.

    Combines the recommendation answer generated by the RAG agent
    with the list of books retrieved as recommendations.

    Attributes:
        answer: Natural-language response generated by the recommendation agent.
        recommended_books: List of books retrieved by the RAG pipeline,
            including their identifiers and descriptions.
    """
    
    answer: str
    recommended_books: list[RecommendedBook]


