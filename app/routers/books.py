from fastapi import APIRouter, Depends,Query, HTTPException, Response
from app.database import get_db
from sqlalchemy.orm import Session
from app.schemas import BooksOut, BookCreate, BookUpdate
from app.models import Books,User
from app.security.authorization import get_current_user, require_admin


router=APIRouter()


@router.get("/books", response_model=list[BooksOut], description="Retrieve a paginated list of books with optional filters.")
def get_books_list(title: str | None= Query(default=None, description="Filter books by title."),
           author:str | None=Query(default=None, description="Filter books by author."),
           genre:str | None=Query(default=None, description= "genre: Filter books by genre."),
           published_year:int | None=Query(default=None, description="Filter books by publication year."),
           skip: int=Query(default=0, ge=0, description="Number of records to skip. Defaults to 0."),
           limit:int=Query(10, ge=1, le=100, description="Maximum number of records to return. Defaults to 10."),
           current_user: User=Depends(get_current_user),
           db:Session=Depends(get_db)):
            """Retrieve a paginated list of books with optional filters.

            Any authenticated user can access this endpoint.

            Args:
                title: Optional exact title used to filter books.
                author: Optional exact author name used to filter books.
                genre: Optional genre used to filter books.
                published_year: Optional publication year used to filter books.
                skip: Number of books to skip for pagination.
                limit: Maximum number of books to return.
                current_user: The authenticated user making the request.
                db: The database session used to query books.

            Returns:
                list[BooksOut]: A list of books matching the provided filters.

            Raises:
                HTTPException: 401 (Unauthorized) if the user is not authenticated.
            """

            query= db.query(Books)
            if title is not None:
                query=query.filter(Books.title== title)
            if author is not None:
                query=query.filter(Books.author==author)
            if genre is not None:
                query=query.filter(Books.genre== genre)
            if published_year is not None:
                query= query.filter(Books.published_year==published_year)
            books= query.offset(skip).limit(limit).all()
            return books


@router.get("/books/{book_id}", response_model=BooksOut, description="Retrieve a book by its ID.")
def get_book(book_id: int,
           current_user: User=Depends(get_current_user),
           db: Session=Depends(get_db)):
    """Retrieve a book by its ID.

    Any authenticated user can view a book.

    Args:
        book_id: The unique ID of the book to retrieve.
        current_user: The authenticated user making the request.
        db: The database session used to retrieve the book.

    Returns:
        BooksOut: The requested book's details.

    Raises:
        HTTPException: If the book does not exist (404 Not Found).
        HTTPException: If the user is not authenticated (401 Unauthorized).
    """
    book= db.get(Books, book_id)
    if book is None:
        raise HTTPException(status_code= 404,
        detail="Book not found")
    return book


@router.post("/books", response_model=BooksOut, status_code=201, description="Add a new book to the book recommendation system.")
def create_book(payload:BookCreate,
                admin: User=Depends(require_admin),
                db:Session=Depends(get_db)):
    """Add a new book to the book recommendation system.

    Only administrators can add new books to the book catalog.

    Args:
        payload: Book details including title, author, genre, and publication year.
        admin: The authenticated administrator authorized to add books.
        db: The database session used to create and store the book.

    Returns:
        BooksOut: The newly created book with its generated ID and details.

    Raises:
        HTTPException: If a book with the same title already exists
            (400 Bad Request).
        HTTPException: If the user is not authenticated
            (401 Unauthorized).
        HTTPException: If the authenticated user is not an administrator
            (403 Forbidden).
    """
    book= db.query(Books).filter(Books.title == payload.title).first()
         
    if book is not None:
        raise HTTPException(status_code= 400,
                            detail= "book already exists")

    new_book= Books(title= payload.title,
                    author=payload.author,
                    genre=payload.genre,
                    published_year=payload.published_year)
    db.add(new_book)
    db.commit()
    db.refresh(new_book)
    return new_book


@router.patch("/books/{book_id}", response_model=BooksOut, description="Update the details of an existing book.")
def update_book(book_id:int,
                payload: BookUpdate,
                admin: User=Depends(require_admin),
                db:Session=Depends(get_db)):
    """Update the details of an existing book.

    Only administrators can update book details in the book catalog.

    Args:
        book_id: The unique ID of the book to update.
        payload: The book fields to update. Only supplied fields are modified.
        admin: The authenticated administrator authorized to update books.
        db: The database session used to retrieve and update the book.

    Returns:
        BooksOut: The updated book details.

    Raises:
        HTTPException: If the book does not exist (404 Not Found).
        HTTPException: If the user is not authenticated (401 Unauthorized).
        HTTPException: If the user is not an administrator (403 Forbidden).
    """
    book= db.get(Books, book_id)
    if book is None:
        raise HTTPException(status_code= 404,
                            detail= "Book not found")
         
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(book, field, value)

    db.commit()
    db.refresh(book)
    return book


@router.delete("/books/{book_id}", status_code=204, description="Delete a book from the book catalog.")
def delete_book(book_id:int,
                admin: User= Depends(require_admin),
                db:Session=Depends(get_db)):
    """Delete a book from the book catalog.

    Only administrators can delete books from the book recommendation system.

    Args:
        book_id: The unique ID of the book to delete.
        admin: The authenticated administrator authorized to delete books.
        db: The database session used to retrieve and delete the book.

    Returns:
        Response: An empty response with status code 204 after successful deletion.

    Raises:
        HTTPException: If the book does not exist (404 Not Found).
        HTTPException: If the user is not authenticated (401 Unauthorized).
        HTTPException: If the user is not an administrator (403 Forbidden).
    """
    book= db.get(Books, book_id)
    if book is None:
        raise HTTPException(status_code= 404,
                            detail="Book not found")

    db.delete(book)
    db.commit()
    return Response(status_code=204)





    





    
 