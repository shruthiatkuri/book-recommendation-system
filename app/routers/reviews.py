from fastapi import APIRouter, Depends,Query, HTTPException, Response
from app.database import get_db
from sqlalchemy.orm import Session
from app.schemas import ReviewOut, ReviewCreate, ReviewUpdate
from app.security.authorization import get_current_user
from app.models import Reviews, User, Books

router=APIRouter()


@router.get("/reviews", response_model= list[ReviewOut], description="Retrieve book reviews written by users in the book recommendation system.")
def reviews_list(book_id: int | None= Query(None, description="Filter reviews for a specific book using its book ID."),
                 review: str| None= Query(None, description="Filter reviews by their exact review text."),
                 skip: int= Query(0, ge=0, description="Number of reviews to skip for pagination. Default: 0."),
                 limit: int= Query(10, ge=1, le=100, description="Maximum number of reviews to return (1-100). Default: 10."),
                 current_user: User=Depends(get_current_user),
                 db: Session=Depends(get_db)):
    
        """Retrieve book reviews written by users in the book recommendation system.

        Any authenticated user can view reviews written by other users.
        Users can filter reviews by book ID to explore feedback about a specific book.

        Args:
            book_id: Optional book ID used to retrieve reviews for a specific book.
            review: Optional exact review text used to filter results.
            skip: Number of reviews to skip for pagination.
            limit: Maximum number of reviews to return.
            current_user: The authenticated user requesting the reviews.
            db: The database session used to retrieve reviews.

        Returns:
            list[ReviewOut]: Reviews matching the provided filters.

        Raises:
            HTTPException: If the user is not authenticated
                (401 Unauthorized).
        """

        query= db.query(Reviews)

        if book_id is not None:
            query=query.filter(Reviews.book_id == book_id)

        if review is not None:
            query=query.filter(Reviews.review == review)


        reviews= query.order_by(Reviews.id).offset(skip).limit(limit).all()
        return reviews


@router.post("/reviews", response_model= ReviewOut, status_code=201, description="Add a review for a book.")
def add_review(payload: ReviewCreate,
               current_user: User=Depends(get_current_user),
               db: Session=Depends(get_db)):
        """Add a review for a book.

        Authenticated users can write reviews only under their own accounts.
        Each user can submit only one review per book.

        Args:
            payload: The book ID and review text submitted by the user.
            current_user: The authenticated user submitting the review.
            db: The database session used to create and store the review.

        Returns:
            ReviewOut: The newly created book review.

        Raises:
            HTTPException: If the requested book does not exist
                (404 Not Found).
            HTTPException: If the user has already reviewed the book
                (400 Bad Request).
            HTTPException: If the user is not authenticated
                (401 Unauthorized).
        """       
        review=db.query(Reviews).filter(Reviews.user_id == current_user.id,
              Reviews.book_id == payload.book_id).first()
        if review is not None:
            raise HTTPException(status_code= 400,
                                detail="review already exists")
        
        new_review= Reviews(user_id = current_user.id,
                            book_id= payload.book_id,
                            review= payload.review)

        db.add(new_review)
        db.commit()
        db.refresh(new_review)
        return new_review


@router.patch("/reviews/{review_id}", response_model= ReviewOut, description="Update a review written by the authenticated user.")
def update_review(review_id:int,
                  payload: ReviewUpdate,
                  current_user: User=Depends(get_current_user),
                  db:Session=Depends(get_db)):
        """Update a review written by the authenticated user.

        Users can update only their own book reviews.

        Args:
            review_id: The unique ID of the review to update.
            payload: The review fields to update. Only supplied fields are modified.
            current_user: The authenticated user who wrote the review.
            db: The database session used to retrieve and update the review.

        Returns:
            ReviewOut: The updated book review.

        Raises:
            HTTPException: If the review does not exist or does not belong
                to the authenticated user (404 Not Found).
            HTTPException: If the user is not authenticated
                (401 Unauthorized).
        """
        review=db.get(Reviews, review_id)
        if review is None or review.user_id != current_user.id:
            raise HTTPException(status_code= 404,
            detail="Review not found")
        
        for field, value in payload.model_dump(exclude_unset=True).items():
            setattr(review, field, value)

        db.commit()
        db.refresh(review)
        return review


@router.delete("/reviews/{review_id}", status_code=204, description="Delete a book review written by the authenticated user.")
def delete_review(review_id: int,
                  current_user: User=Depends(get_current_user),
                  db:Session=Depends(get_db)):
        """Delete a book review written by the authenticated user.

        Users can delete only their own book reviews.

        Args:
            review_id: The unique ID of the review to delete.
            current_user: The authenticated user who wrote the review.
            db: The database session used to retrieve and delete the review.

        Returns:
            Response: An empty response with status code 204 after successful deletion.

        Raises:
            HTTPException: If the review does not exist or does not belong
                to the authenticated user (404 Not Found).
            HTTPException: If the user is not authenticated
                (401 Unauthorized).
        """
        review= db.get(Reviews, review_id)
        
        if review is None or review.user_id != current_user.id:
            raise HTTPException(status_code=404,
                                detail="Review not found")
        db.delete(review)
        db.commit()
        return Response(status_code=204)
                
        



        