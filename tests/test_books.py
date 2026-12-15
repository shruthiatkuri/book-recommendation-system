
def test_unauthenticated_client(client):
    assert client is not None


def test_normal_user_authentication(user_client):
    response = user_client.get("/me")
    
    assert response.status_code == 200


def test_admin_authentication(admin_client):
    response = admin_client.get("/me")

    assert response.status_code == 200


def test_get_books_unauthenticated(client):
    response= client.get("/books")

    assert response.status_code == 401


def test_get_books_normal_user(user_client):
    response = user_client.get("/books")

    assert response.status_code == 200


def test_get_books_admin(admin_client):
    response = admin_client.get("/books")

    assert response.status_code == 200


def test_get_book_by_id_unauthenticated(client):
    response= client.get("/books/1")

    assert response.status_code == 401


def test_get_book_by_id_normal_user(user_client, test_book):
    response= user_client.get(f"/books/{test_book.id}")

    assert response.status_code == 200

def test_get_book_by_id_admin(admin_client, test_book):
    response= admin_client.get(f"/books/{test_book.id}")

    assert response.status_code == 200

def test_get_nonexistent_book(user_client):
    response= user_client.get("/books/99999")

    assert response.status_code == 404


def test_create_book_unauthenticated(client):
    response= client.post("/books", json={
        "title": "New test Book",
        "author": "Test Author",
        "genre": "Techology",
        "published_year": 2026
    })

    assert response.status_code == 401


def test_creat_book_normal_user(user_client):
    response= user_client.post("/books", json={
        "title": "New test Book",
        "author": "Test Author",
        "genre": "Techology",
        "published_year": 2026
    })

    assert response.status_code == 403


def test_creat_book_admin(admin_client):
    response=admin_client.post("/books", json={
        "title": "New test Book",
        "author": "Test Author",
        "genre": "Techology",
        "published_year": 2026
    })

    assert response.status_code == 201


def test_update_book_unauthencticated(client, test_book):
    response= client.patch(f"/books/{test_book.id}", json={
        "author": "Updated Author",
        "genre": "Science",
        "published_year": 2026
    }) 

    assert response.status_code == 401


def test_update_book_normal_user(user_client, test_book):
    response= user_client.patch(f"/books/{test_book.id}", json={
        "author": "Updated Author",
        "genre": "Science",
        "published_year": 2026
    }) 

    assert response.status_code == 403


def test_update_book_admin(admin_client, test_book):
    response= admin_client.patch(f"/books/{test_book.id}", json={
        "author": "Updated Author",
        "genre": "Science",
        "published_year": 2026
    }) 

    assert response.status_code == 200
    data= response.json()
    assert data["author"] == "Updated Author"
    assert data["genre"] == "Science"
    assert data["published_year"] == 2026


def test_delete_book_unauthenticated(client, test_book):
    response= client.delete(f"/books/{test_book.id}")

    assert response.status_code == 401


def test_delete_book_normal_user(user_client, test_book):
    response= user_client.delete(f"/books/{test_book.id}")

    assert response.status_code == 403

from app.models import Books

def test_delete_book_admin(admin_client, test_book, db_session):
    response= admin_client.delete(f"/books/{test_book.id}")

    assert response.status_code == 204

    #deleted_book= db_session.get(Books, test_book.id)
    #assert deleted_book is None