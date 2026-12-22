import os
import psycopg 
from dotenv import load_dotenv
from langchain_core.tools import tool

load_dotenv()

conn= psycopg.connect(os.environ["DATABASE_URL"])
@tool("get_book_reviews")
def get_book_reviews(book_title: str):
    """Retrieve reader reviews for a specific book.

    Use this tool only when the user asks about reader opinions,
    feedback, experiences, or reviews of a book.

    Args:
        book_title: Exact title of the book.
    """
    #print("get_book_reviews ARGUMENT:", book_title, flush=True)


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

@tool("get_book_favorite_count")
def get_book_favorite_count(book_title:str):
    """Retrieve the number of users who have marked a specific
    book as their favorite.

    Use this tool only when the user asks about a book's
    favorite count or popularity based on user favorites.

    Args:
        book_title: Exact title of the book.
    """
    #print("get_book_favorite_count ARGUMENT:", book_title, flush=True)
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
        