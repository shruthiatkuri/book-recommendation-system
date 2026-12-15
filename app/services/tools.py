import os
import psycopg 
from dotenv import load_dotenv
from langsmith import traceable

load_dotenv()

conn= psycopg.connect(os.environ["DATABASE_URL"])

@traceable
def get_book_reviews(book_title: str):
    """
    Retrieve all user reviews associated with a specific book title.

    Queries the reviews, books, and users tables by joining them
    using their respective foreign keys. Performs a case-insensitive
    comparison of the book title and retrieves the review along with
    the book title and reviewer's full name.

    If no reviews are found, returns a message indicating that
    the specified book has no available reviews.

    Args:
        book_title (str): Title of the book whose reviews are
            being retrieved.

    Returns:
        list[dict] | dict: If reviews exist, returns a list of
            dictionaries containing:
                - title (str): Book title.
                - username (str): Full name of the reviewer.
                - review (str): Review written by the user.

            If no reviews exist, returns a dictionary containing
            a message indicating that no reviews were found.
    """

    with conn.cursor() as cur:
        cur.execute("""
            SELECT b.title, u.full_name, r.review
            FROM reviews r
            JOIN books b ON b.id = r.book_id
            JOIN users u ON u.id = r.user_id
            WHERE LOWER(b.title) = LOWER(%s); """,
            (book_title,)
        )

        results= cur.fetchall()

        if not results:
            return {
                "message": f"No reviews found for {book_title}"
            }

        return [
            {
                "title": row[0],
                "username": row[1],
                "review": row[2]
            }
            for row in results
        ]


@traceable
def get_book_favorite_count(book_title:str):
    """
    Retrieve the number of users who have marked a specific book
    as a favorite.

    Queries the myshelf and books tables by joining them using
    their book IDs. Performs a case-insensitive comparison of the
    book title and counts the number of shelf records where
    is_favorite is TRUE.

    Args:
        book_title (str): Title of the book whose favorite count
            is being retrieved.

    Returns:
        dict: A dictionary containing:
            - title (str): Title of the requested book.
            - favorite_count (int): Number of users who have
              marked the book as a favorite.
    """

    with conn.cursor() as cur:
        cur.execute("""
            SELECT COUNT(*)
            FROM myshelf m
            JOIN books b ON b.id=m.book_id
            WHERE LOWER(b.title) = LOWER(%s)
            AND m.is_favorite = TRUE;
            """,
            (book_title,)
        )
        result= cur.fetchone()

    return {
        "title": book_title,
        "favorite_count": result[0]
    }
        