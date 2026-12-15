
from unittest.mock import patch


def test_ingest_book_success(admin_client, test_book):
    """Test successful book description ingestion."""

    with patch(
        "app.routers.ingestion.ingest_documents"
    ) as mock_ingest:

        mock_ingest.return_value = {
            "message": "Book embedding stored successfully"
        }

        response = admin_client.post(
            "/ingestion/add_descriptions",
            json={
                "book_id": test_book.id,
                "description": "A book about technology."
            }
        )
    #print(response.json())

    assert response.status_code == 200

    mock_ingest.assert_called_once_with(
        test_book.id,
        "A book about technology."
    )


def test_ingest_book_not_found(admin_client):
    """Test ingestion with a non-existent book ID."""

    with patch(
        "app.routers.ingestion.ingest_documents"
    ) as mock_ingest:

        mock_ingest.side_effect = ValueError("Book not found")

        response = admin_client.post(
            "/ingestion/add_descriptions",
            json={
                "book_id": 999999,
                "description": "A test description."
            }
        )

    assert response.status_code == 404
    assert response.json()["detail"] == "Book not found"


def test_ingest_book_forbidden(user_client, test_book):
    """Test that normal users cannot ingest book descriptions."""

    response = user_client.post(
        "/ingestion/add_descriptions",
        json={
            "book_id": test_book.id,
            "description": "A test description."
        }
    )

    assert response.status_code == 403


def test_ingest_book_unauthorized(client, test_book):
    """Test that unauthenticated users cannot ingest books."""

    response = client.post(
        "/ingestion/add_descriptions",
        json={
            "book_id": test_book.id,
            "description": "A test description."
        }
    )

    assert response.status_code == 401


def test_ingest_book_invalid_payload(admin_client):
    """Test ingestion with an invalid request payload."""

    response = admin_client.post(
        "/ingestion/add_descriptions",
        json={}
    )

    assert response.status_code == 422
