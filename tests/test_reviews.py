from app.models import Reviews
def test_get_reviews_unauthenticated(client):
    response = client.get("/reviews")

    assert response.status_code == 401


def test_user_can_view_other_users_reviews(
    user_client, other_user, test_book, db_session
):
    other_review = Reviews(
        user_id=other_user.id,
        book_id=test_book.id,
        review="A review written by another user"
    )
    db_session.add(other_review)
    db_session.commit()

    response = user_client.get("/reviews")

    assert response.status_code == 200

    reviews = response.json()
    assert any(
        item["review"] == "A review written by another user"
        for item in reviews
    )



def test_admin_can_view_other_users_reviews(
    admin_client, other_user, test_book, db_session
):
    other_review = Reviews(
        user_id=other_user.id,
        book_id=test_book.id,
        review="Review visible to admin"
    )
    db_session.add(other_review)
    db_session.commit()

    response = admin_client.get("/reviews")

    assert response.status_code == 200

    reviews = response.json()
    assert any(
        item["review"] == "Review visible to admin"
        for item in reviews
    )


def test_filter_reviews_by_book_id(
    user_client, test_user, other_user, test_book, db_session
):
    review1 = Reviews(
        user_id=test_user.id,
        book_id=test_book.id,
        review="Review for the selected book"
    )

    review2 = Reviews(
        user_id=other_user.id,
        book_id=test_book.id,
        review="Another review for the selected book"
    )

    db_session.add_all([review1, review2])
    db_session.commit()

    response = user_client.get(
        f"/reviews?book_id={test_book.id}"
    )

    assert response.status_code == 200
    assert len(response.json()) == 2

    for item in response.json():
        assert item["book_id"] == test_book.id


def test_filter_reviews_by_review_text(
    user_client, test_user, test_book, db_session
):
    review = Reviews(
        user_id=test_user.id,
        book_id=test_book.id,
        review="Excellent book about technology"
    )

    db_session.add(review)
    db_session.commit()

    response = user_client.get(
        "/reviews?review=Excellent book about technology"
    )

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["review"] == "Excellent book about technology"


def test_reviews_pagination_limit(
    user_client, test_user, test_book, db_session
):
    reviews = [
        Reviews(
            user_id=test_user.id,
            book_id=test_book.id,
            review=f"Test review {i}"
        )
        for i in range(3)
    ]

    db_session.add_all(reviews)
    db_session.commit()

    response = user_client.get("/reviews?limit=2")

    assert response.status_code == 200
    assert len(response.json()) == 2


def test_reviews_pagination_skip(
    user_client, test_user, test_book, db_session
):
    reviews = [
        Reviews(
            user_id=test_user.id,
            book_id=test_book.id,
            review=f"Pagination review {i}"
        )
        for i in range(3)
    ]

    db_session.add_all(reviews)
    db_session.commit()

    response = user_client.get("/reviews?skip=1&limit=2")

    assert response.status_code == 200
    assert len(response.json()) == 2


def test_create_review(user_client, test_book):
    response = user_client.post(
        "/reviews",
        json={
            "book_id": test_book.id,
            "review": "An excellent book with useful insights."
        }
    )

    assert response.status_code == 201

    data = response.json()
    assert data["book_id"] == test_book.id
    assert data["review"] == "An excellent book with useful insights."

def test_create_duplicate_review(user_client, test_review):
    response = user_client.post(
        "/reviews",
        json={
            "book_id": test_review.book_id,
            "review": "Trying to review the same book again."
        }
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "review already exists"


def test_create_review_unauthenticated(client, test_book):
    response = client.post(
        "/reviews",
        json={
            "book_id": test_book.id,
            "review": "An excellent book."
        }
    )

    assert response.status_code == 401


def test_different_user_can_review_same_book(
    other_user_client, test_review
):
    response = other_user_client.post(
        "/reviews",
        json={
            "book_id": test_review.book_id,
            "review": "Another user's perspective on this book."
        }
    )

    assert response.status_code == 201
    assert response.json()["book_id"] == test_review.book_id



def test_update_own_review(user_client, test_review):
    response = user_client.patch(
        f"/reviews/{test_review.id}",
        json={"review": "Updated review with more detailed insights."}
    )

    assert response.status_code == 200

    data = response.json()
    assert data["id"] == test_review.id
    assert data["review"] == "Updated review with more detailed insights."


def test_update_review_unauthenticated(client, test_review):
    response = client.patch(
        f"/reviews/{test_review.id}",
        json={"review": "Unauthorized update attempt."}
    )

    assert response.status_code == 401


def test_update_nonexistent_review(user_client):
    response = user_client.patch(
        "/reviews/99999",
        json={"review": "Updated review"}
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Review not found"


def test_update_other_users_review(
    user_client, other_user, test_book, db_session
):
    other_review = Reviews(
        user_id=other_user.id,
        book_id=test_book.id,
        review="Review belonging to another user"
    )
    db_session.add(other_review)
    db_session.commit()
    db_session.refresh(other_review)

    response = user_client.patch(
        f"/reviews/{other_review.id}",
        json={"review": "Unauthorized modification"}
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Review not found"


def test_delete_own_review(user_client, test_review, db_session):
    response = user_client.delete(
        f"/reviews/{test_review.id}"
    )

    assert response.status_code == 204
    assert response.content == b""

    deleted_review = db_session.get(Reviews, test_review.id)
    assert deleted_review is None


def test_delete_review_unauthenticated(client, test_review):
    response = client.delete(
        f"/reviews/{test_review.id}"
    )

    assert response.status_code == 401



def test_delete_nonexistent_review(user_client):
    response = user_client.delete("/reviews/99999")

    assert response.status_code == 404
    assert response.json()["detail"] == "Review not found"


def test_delete_other_users_review(
    user_client, other_user, test_book, db_session
):
    other_review = Reviews(
        user_id=other_user.id,
        book_id=test_book.id,
        review="Another user's review"
    )

    db_session.add(other_review)
    db_session.commit()
    db_session.refresh(other_review)

    response = user_client.delete(
        f"/reviews/{other_review.id}"
    )

    assert response.status_code == 404

    # Verify the review still exists
    existing_review = db_session.get(Reviews, other_review.id)
    assert existing_review is not None