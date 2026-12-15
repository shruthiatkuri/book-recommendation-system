from app.models import Myshelf
def test_get_myshelf_unautenticated(client):
    response = client.get("/myshelf")

    assert response.status_code == 401


def test_get_myshelf_normal_user(user_client):
    response= user_client.get("/myshelf")

    assert response.status_code == 200


def test_get_myshelf_admin(admin_client):
    response= admin_client.get("/myshelf")

    assert response.status_code == 200


def test_get_own_myshelf(user_client, test_myshelf):
    response= user_client.get("/myshelf")

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["book_id"] == test_myshelf.book_id


def test_user_cannot_see_other_users_books(
        user_client,
        test_myshelf,
        other_user,
        other_user_client,
        test_book,
        db_session
):
    
    other_shelf= Myshelf(user_id= other_user.id,
                         book_id= test_book.id,
                         status= "currently_reading",
                         is_favorite= False

    )
    print("USER A TOKEN:", user_client.headers.get("Authorization"))
    print("USER B TOKEN:", other_user_client.headers.get("Authorization"))

    response = user_client.get("/myshelf")

    print("STATUS:", response.status_code)
    print("RESPONSE:", response.json())
    db_session.add(other_shelf)
    db_session.commit()

    response = user_client.get("/myshelf")

    assert response.status_code == 200
    books = response.json()

    assert len(books) == 1
    assert books[0]["book_id"] == test_myshelf.book_id


def test_get_myshelf_by_if_unauthenticated(client, test_myshelf):
    response= client.get(f"/myshelf/{test_myshelf.my_id}")

    assert response.status_code == 401


def test_get_own_myshelf_by_id(user_client, test_myshelf):
    response= user_client.get(f"/myshelf/{test_myshelf.my_id}")

    assert response.status_code == 200
    assert response.json()["my_id"] == test_myshelf.my_id


def test_get_nonexistent_myshelf(user_client):
    response= user_client.get("/myshelf/999999")

    assert response.status_code == 404


def test_get_other_users_myshelf(
        user_client,
        other_user,
        test_book,
        db_session
):
    other_shelf= Myshelf(
        user_id= other_user.id,
        book_id=test_book.id,
        status="read",
        is_favorite=True
    )

    db_session.add(other_shelf)
    db_session.commit()
    db_session.refresh(other_shelf)

    response= user_client.get(f"/myshelf/{other_shelf.my_id}")

    assert response.status_code == 404


def test_filter_myshelf_by_status(user_client, test_myshelf_records):
    response= user_client.get("/myshelf?status=read")

    assert response.status_code == 200
    assert len(response.json()) == 2

    for book in response.json():
        assert book["status"] == "read"


def test_filter_favorite_books(user_client, test_myshelf_records):
    response = user_client.get("/myshelf?is_favorite=true")

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["is_favorite"] is True


def test_filter_non_favorite_books(user_client, test_myshelf_records):
    response = user_client.get("/myshelf?is_favorite=false")

    assert response.status_code == 200
    assert len(response.json()) == 2

    for book in response.json():
        assert book["is_favorite"] is False


def test_filter_myshelf_by_book_id(user_client, test_myshelf_records):
    book_id = test_myshelf_records[0].book_id

    response = user_client.get(f"/myshelf?book_id={book_id}")

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["book_id"] == book_id


def test_myshelf_pagination_limit(user_client, test_myshelf_records):
    response = user_client.get("/myshelf?limit=2")

    assert response.status_code == 200
    assert len(response.json()) == 2


def test_myshelf_pagination_skip(user_client, test_myshelf_records):
    response = user_client.get("/myshelf?skip=1&limit=2")

    assert response.status_code == 200
    assert len(response.json()) == 2


def test_add_book_to_myshelf(user_client, test_book):
    response = user_client.post(
        "/myshelf",
        json={"book_id": test_book.id}
    )

    assert response.status_code == 201

    data = response.json()
    assert data["book_id"] == test_book.id
    assert data["status"] == "currently_reading"
    assert data["is_favorite"] is False


def test_add_duplicate_book_to_myshelf(user_client, test_myshelf):
    response = user_client.post(
        "/myshelf",
        json={"book_id": test_myshelf.book_id}
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Book already exists in your shelf"


def test_add_book_to_myshelf_unauthenticated(client, test_book):
    response = client.post(
        "/myshelf",
        json={"book_id": test_book.id}
    )

    assert response.status_code == 401


def test_update_own_myshelf(user_client, test_myshelf):
    response = user_client.patch(
        f"/myshelf/{test_myshelf.my_id}",
        json={"status": "read", "is_favorite": True}
    )

    assert response.status_code == 200

    data = response.json()
    assert data["status"] == "read"
    assert data["is_favorite"] is True


def test_update_myshelf_unauthenticated(client, test_myshelf):
    response = client.patch(
        f"/myshelf/{test_myshelf.my_id}",
        json={"status": "read"}
    )

    assert response.status_code == 401


def test_update_nonexistent_myshelf(user_client):
    response = user_client.patch(
        "/myshelf/99999",
        json={"status": "read"}
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Shelf record not found"


def test_update_other_users_myshelf(
    user_client, other_user, test_book, db_session
):
    other_shelf = Myshelf(
        user_id=other_user.id,
        book_id=test_book.id,
        status="read",
        is_favorite=False
    )
    db_session.add(other_shelf)
    db_session.commit()
    db_session.refresh(other_shelf)

    response = user_client.patch(
        f"/myshelf/{other_shelf.my_id}",
        json={"status": "currently_reading"}
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Shelf record not found"


def test_delete_own_myshelf(user_client, test_myshelf, db_session):
    response = user_client.delete(
        f"/myshelf/{test_myshelf.my_id}"
    )

    assert response.status_code == 204
    assert response.content == b""

    deleted_record = db_session.get(Myshelf, test_myshelf.my_id)
    assert deleted_record is None


def test_delete_myshelf_unauthenticated(client, test_myshelf):
    response = client.delete(
        f"/myshelf/{test_myshelf.my_id}"
    )

    assert response.status_code == 401


def test_delete_nonexistent_myshelf(user_client):
    response = user_client.delete("/myshelf/99999")

    assert response.status_code == 404
    assert response.json()["detail"] == "Shelf record not found"


def test_delete_other_users_myshelf(
    user_client, other_user, test_book, db_session
):
    other_shelf = Myshelf(
        user_id=other_user.id,
        book_id=test_book.id,
        status="read",
        is_favorite=False
    )
    db_session.add(other_shelf)
    db_session.commit()
    db_session.refresh(other_shelf)

    response = user_client.delete(
        f"/myshelf/{other_shelf.my_id}"
    )

    assert response.status_code == 404

    # Verify the other user's record still exists
    existing_record = db_session.get(Myshelf, other_shelf.my_id)
    assert existing_record is not None