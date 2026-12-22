from fastapi import APIRouter, Depends,Query, HTTPException, Response
from app.database import get_db
from sqlalchemy.orm import Session
from app.schemas import MyshelfOut, MyshelfUpdate, MyshelfCreate
from app.security.authorization import get_current_user
from app.models import Myshelf, User

router=APIRouter()


@router.get("/myshelf", response_model= list[MyshelfOut], description= "Retrieve the authenticated user's personal book collection.")
def get_myshelflist(book_id: int| None=Query(None, description="Filter your shelf by a specific book ID."),
                    status: str | None= Query(None, description="Filter your books by reading status, for example: read or currently_reading."),
                    is_favorite: bool | None=Query(None, description="Filter your shelf by favorite status. Use true for favorites and false for non-favorites."),
                    skip: int = Query(0, ge=0,  description="Number of shelf records to skip for pagination. Default: 0."),
                    limit:int =Query(10, ge=1, le=100, description="Maximum number of shelf records to return (1-100). Default: 10."),
                    current_user: User=Depends(get_current_user),
                    db: Session=Depends(get_db)):
    """Retrieve the authenticated user's personal book collection.

    Users can view only the books in their own shelf.
    Optional filters can be used to narrow down their collection.

    Args:
        book_id: Optional book ID used to filter the user's shelf.
        status: Optional reading status used to filter the user's books.
        is_favorite: Optional filter to retrieve favorite or non-favorite books.
        skip: Number of shelf records to skip for pagination.
        limit: Maximum number of shelf records to return.
        current_user: The authenticated user whose book collection is retrieved.
        db: The database session used to query the user's shelf.

    Returns:
        list[MyshelfOut]: The authenticated user's book collection matching
        the provided filters.

    Raises:
        HTTPException: If the user is not authenticated
            (401 Unauthorized).
    """

    query= db.query(Myshelf).filter(
        Myshelf.user_id == current_user.id)
    
    if book_id is not None:
        query=query.filter(Myshelf.book_id == book_id )
    
    if status is not None:
        query= query.filter(Myshelf.status ==  status)

    if is_favorite is not None:
        query= query.filter(Myshelf.is_favorite == is_favorite)

    mybooks= query.offset(skip).limit(limit).all()
    return mybooks


@router.get("/myshelf/{myshelf_id}", response_model= MyshelfOut, description="Retrieve a book record from the authenticated user's personal shelf.")
def get_myshelf(myshelf_id: int,
                current_user: User=Depends(get_current_user),
                db: Session=Depends(get_db)):
    """Retrieve a book record from the authenticated user's personal shelf.

    Users can view only their own shelf records.

    Args:
        myshelf_id: The unique ID of the user's shelf record.
        current_user: The authenticated user requesting the shelf record.
        db: The database session used to retrieve the shelf record.

    Returns:
        MyshelfOut: The requested shelf record, including its book details
        and reading status.

    Raises:
        HTTPException: If the shelf record does not exist or does not
            belong to the authenticated user (404 Not Found).
        HTTPException: If the user is not authenticated
            (401 Unauthorized).
    """
    mybook= db.get(Myshelf, myshelf_id)
    if mybook is None or mybook.user_id != current_user.id:
        raise HTTPException(status_code= 404,
                            detail= "Shelf record not found")
    return mybook


@router.post("/myshelf", response_model=MyshelfOut, status_code= 201, description="Add a book to the authenticated user's personal shelf.")
def add_mybook(payload: MyshelfCreate,
               current_user: User=Depends(get_current_user),
               db:Session=Depends(get_db)):
    """Add a book to the authenticated user's personal shelf.

    Users can add books only to their own personal shelf.
    Newly added books are assigned the currently_reading status.

    Args:
        payload: The book ID to add to the user's shelf.
        current_user: The authenticated user who owns the personal shelf.
        db: The database session used to create the shelf record.

    Returns:
        MyshelfOut: The newly created shelf record.

    Raises:
        HTTPException: If the book does not exist (404 Not Found).
        HTTPException: If the book is already in the user's shelf
            (400 Bad Request).
        HTTPException: If the user is not authenticated
            (401 Unauthorized).
    """
    existing_book = db.query(Myshelf).filter(
        Myshelf.user_id == current_user.id,
        Myshelf.book_id == payload.book_id
    ).first()

    if existing_book is not None:
        raise HTTPException(
            status_code=400,
            detail="Book already exists in your shelf"
        )

    new_book= Myshelf(user_id= current_user.id,
                      book_id= payload.book_id,
                      status= "currently_reading",
                      is_favorite=False)
    db.add(new_book)
    db.commit()
    db.refresh(new_book)
    return new_book


@router.patch("/myshelf/{myshelf_id}", response_model=MyshelfOut, description="Update a book's information in the authenticated user's personal shelf.")
def update_myshelf(myshelf_id: int,
                payload: MyshelfUpdate,
                current_user: User=Depends(get_current_user),
                db: Session= Depends(get_db)):
    """Update a book's information in the authenticated user's personal shelf.

    Users can update only their own shelf records.

    Args:
        myshelf_id: The unique ID of the shelf record to update.
        payload: The shelf fields to update, such as reading status
            or favorite status. Only supplied fields are modified.
        current_user: The authenticated user who owns the personal shelf.
        db: The database session used to retrieve and update the shelf record.

    Returns:
        MyshelfOut: The updated personal shelf record.

    Raises:
        HTTPException: If the shelf record does not exist or does not
            belong to the authenticated user (404 Not Found).
        HTTPException: If the user is not authenticated
            (401 Unauthorized).
    """
    book= db.get(Myshelf, myshelf_id)
    if book is None or book.user_id != current_user.id:
        raise HTTPException(status_code= 404,
                            detail= "Shelf record not found")
    
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(book, field, value)
    db.commit()
    db.refresh(book)
    return book


@router.delete("/myshelf/{myshelf_id}", status_code= 204, description="Remove a book from the authenticated user's personal shelf")
def delete_myshelf(myshelf_id: int,
                current_user: User=Depends(get_current_user),
                db: Session=Depends(get_db)):
    """Remove a book from the authenticated user's personal shelf.

    Users can remove books only from their own personal shelf.
    The book itself remains in the book catalog.

    Args:
        myshelf_id: The unique ID of the shelf record to delete.
        current_user: The authenticated user who owns the personal shelf.
        db: The database session used to retrieve and delete the shelf record.

    Returns:
        Response: An empty response with status code 204 after successful deletion.

    Raises:
        HTTPException: If the shelf record does not exist or does not
            belong to the authenticated user (404 Not Found).
        HTTPException: If the user is not authenticated
            (401 Unauthorized).
    """
    book= db.get(Myshelf, myshelf_id)
    if book is None or book.user_id != current_user.id:
        raise HTTPException(status_code= 404,
                            detail= "Shelf record not found")
    db.delete(book)
    db.commit()
    return Response(status_code= 204)








