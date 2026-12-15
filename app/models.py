from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String, Numeric, Boolean,TEXT, func
from sqlalchemy.orm import Mapped, mapped_column
from pgvector.sqlalchemy import VECTOR

from app.database import Base


class User(Base):
    __tablename__="users"

    id: Mapped[int]=mapped_column(Integer, primary_key=True)
    email: Mapped[str]= mapped_column(String, nullable=False)
    password_hash: Mapped[str]= mapped_column(String, nullable=False)
    full_name: Mapped[str]= mapped_column(String, nullable=False)
    role: Mapped[str]= mapped_column(String, nullable=False, default="user")
    created_at: Mapped[datetime]= mapped_column(DateTime(timezone=True),nullable=False, server_default=func.now(),)


class Books(Base):
    __tablename__= "books"

    id: Mapped[int]= mapped_column(Integer, primary_key=True)
    title: Mapped[str]= mapped_column(String, nullable=False)
    author: Mapped[str]= mapped_column(String, nullable=False)
    genre: Mapped[str]= mapped_column(String, nullable=True)
    published_year: Mapped[int]= mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime]= mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now(),)


class Myshelf(Base):
    __tablename__="myshelf"

    my_id: Mapped[int]= mapped_column(Integer, primary_key=True)
    user_id: Mapped[int]= mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False,)
    book_id: Mapped[int]= mapped_column(ForeignKey("books.id"),nullable=False,)
    status: Mapped[str]= mapped_column(String, nullable=False, default="read")
    is_favorite: Mapped[bool]= mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime]= mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now(),)


class Reviews(Base):
    __tablename__="reviews"

    id: Mapped[int]= mapped_column(Integer, primary_key=True)
    user_id: Mapped[int]= mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False,)
    book_id: Mapped[int]= mapped_column(ForeignKey("books.id"), nullable=False,)
    review: Mapped[str]= mapped_column(String)
    created_at: Mapped[datetime]= mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now(),)



class Document(Base):
    __tablename__= "documents"

    id: Mapped[int]= mapped_column(Integer, primary_key= True)
    book_id: Mapped[int]=mapped_column(Integer, ForeignKey("books.id"),nullable=False,unique=True)
    description: Mapped[str]= mapped_column(TEXT, nullable=False)
    embedding: Mapped[list[float]]= mapped_column(VECTOR(1536))
    created_at: Mapped[datetime]= mapped_column(DateTime(timezone=True),nullable=False, server_default=func.now(),)