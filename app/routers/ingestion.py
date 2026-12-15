from fastapi import APIRouter, Depends, HTTPException
from app.schemas import IngestionRequest
from app.services.embedding_endpoint_service import ingest_documents
from app.security.authorization import require_admin
from app.models import User

router= APIRouter(prefix="/ingestion", tags=["Ingestion"])

@router.post("/add_descriptions")
def ingest_book(payload: IngestionRequest,
                admin: User=Depends(require_admin)):
    """
    Ingest a book description and its generated embedding into the database.

    Accepts a book ID and description through the request payload.
    Requires administrator authentication and delegates embedding
    generation and database storage to the ingest_documents function.

    Args:
        payload (IngestionRequest): Request body containing the book ID
            and its description.
        admin (User): Authenticated administrator authorized to perform
            the ingestion operation.

    Returns:
        dict: A success message confirming that the book embedding
            was stored.

    Raises:
        HTTPException: 404 if the specified book does not exist.
    """
    
    try:
        return ingest_documents(
            payload.book_id,
            payload.description
        )

    except ValueError as e:
        raise HTTPException( status_code= 404, detail= str(e))

