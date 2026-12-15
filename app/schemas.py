from datetime import datetime, date
from pydantic import BaseModel, EmailStr, Field, ConfigDict
from enum import Enum


class BooksOut(BaseModel):
    model_config= ConfigDict(from_attributes=True)

    id: int
    title: str
    author: str
    genre:str
    published_year:int | None=None
    created_at: datetime


class BookCreate(BaseModel):
    
    title: str
    author: str
    genre: str
    published_year: int | None=None


class BookUpdate(BaseModel):

    author: str | None=None
    genre: str | None=None
    published_year: int |None=None


class MyshelfStatus(str, Enum):
    read= "read"
    currently_reading= "currently_reading"


class MyshelfOut(BaseModel):
    model_config= ConfigDict(from_attributes=True)
   
    my_id: int
    user_id: int
    book_id: int
    status: str
    is_favorite: bool
    created_at: datetime


class MyshelfCreate(BaseModel):
    book_id: int
    status: MyshelfStatus | None=None
    is_favorite: bool | None= None


class MyshelfUpdate(BaseModel):
    
    book_id: int |None=None
    status: MyshelfStatus | None=None
    is_favorite: bool | None= None


class ReviewOut(BaseModel):
    model_config= ConfigDict(from_attributs=True)

    id: int 
    user_id: int 
    book_id: int
    review: str


class ReviewCreate(BaseModel):
    book_id: int 
    review: str


class ReviewUpdate(BaseModel):
    book_id: int | None= None
    review: str  | None= None


class IngestionRequest(BaseModel):
    book_id: int
    description: str

class RecommedBooks(BaseModel):
    query: str
    session_id: str




