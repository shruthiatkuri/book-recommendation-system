from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String, Numeric, Boolean,TEXT, func
from sqlalchemy.orm import Mapped, mapped_column
from pgvector.sqlalchemy import VECTOR

from app.database import Base


class User(Base):
    """Represents a registered user in the application.

    Attributes:
        id: Unique identifier for the user.
        email: User's email address.
        password_hash: Hashed password used for authentication.
        full_name: Full name of the user.
        role: User's application role (user or admin).
        created_at: Timestamp indicating when the user was created.
    """
    __tablename__="users"

    id: Mapped[int]=mapped_column(Integer, primary_key=True)
    email: Mapped[str]= mapped_column(String, nullable=False)
    password_hash: Mapped[str]= mapped_column(String, nullable=False)
    full_name: Mapped[str]= mapped_column(String, nullable=False)
    role: Mapped[str]= mapped_column(String, nullable=False, default="user")
    created_at: Mapped[datetime]= mapped_column(DateTime(timezone=True),nullable=False, server_default=func.now(),)


class Books(Base):
    """Represents a book stored in the application's library.

    Attributes:
        id: Unique identifier for the book.
        title: Title of the book.
        author: Name of the book's author.
        genre: Genre or category of the book.
        published_year: Year the book was published.
        created_at: Timestamp indicating when the book was added to the database.
    """
    __tablename__= "books"

    id: Mapped[int]= mapped_column(Integer, primary_key=True)
    title: Mapped[str]= mapped_column(String, nullable=False)
    author: Mapped[str]= mapped_column(String, nullable=False)
    genre: Mapped[str]= mapped_column(String, nullable=True)
    published_year: Mapped[int]= mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime]= mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now(),)


class Myshelf(Base):
    """Represents a user's personal book collection.

    Stores books added to a user's shelf along with their reading
    status and favorite status.

    Attributes:
        my_id: Unique identifier for the user's shelf entry.
        user_id: Foreign key referencing the user who owns the shelf entry.
        book_id: Foreign key referencing the book added to the shelf.
        status: Reading status of the book (read or currently_reading).
        is_favorite: Indicates whether the user has marked the book as a favorite.
        created_at: Timestamp indicating when the book was added to the shelf.
    """
    __tablename__="myshelf"

    my_id: Mapped[int]= mapped_column(Integer, primary_key=True)
    user_id: Mapped[int]= mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False,)
    book_id: Mapped[int]= mapped_column(ForeignKey("books.id"),nullable=False,)
    status: Mapped[str]= mapped_column(String, nullable=False, default="read")
    is_favorite: Mapped[bool]= mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime]= mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now(),)


class Reviews(Base):
    """Represents a user's review of a book.

    Stores the review written by a user for a particular book.

    Attributes:
        id: Unique identifier for the review.
        user_id: Foreign key referencing the user who submitted the review.
        book_id: Foreign key referencing the book being reviewed.
        review: Text content of the user's review.
        created_at: Timestamp indicating when the review was created.
    """
    __tablename__="reviews"

    id: Mapped[int]= mapped_column(Integer, primary_key=True)
    user_id: Mapped[int]= mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False,)
    book_id: Mapped[int]= mapped_column(ForeignKey("books.id"), nullable=False,)
    review: Mapped[str]= mapped_column(String)
    created_at: Mapped[datetime]= mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now(),)



class Document(Base):
    """Represents a chunk of a book's description with its vector embedding.

    Each book can have multiple chunks. Each chunk stores its text content
    and corresponding vector embedding for semantic search and retrieval.

    Attributes:
        id: Unique identifier for the document chunk.
        book_id: Foreign key referencing the book associated with the chunk.
        chunk_index: Position of the chunk within the book's description.
        description: Text content of the document chunk.
        embedding: Vector representation of the chunk used for similarity search.
        created_at: Timestamp indicating when the chunk was added to the database.
    """
    __tablename__= "documents"

    id: Mapped[int]= mapped_column(Integer, primary_key= True)
    book_id: Mapped[int]=mapped_column(Integer, ForeignKey("books.id"),nullable=False)
    chunk_index: Mapped[int] = mapped_column(Integer,nullable=False)
    description: Mapped[str]= mapped_column(TEXT, nullable=False)
    embedding: Mapped[list[float]]= mapped_column(VECTOR(1536))
    created_at: Mapped[datetime]= mapped_column(DateTime(timezone=True),nullable=False, server_default=func.now(),)