import os
import pytest
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from fastapi.testclient import TestClient
from app.main import app
from app.database import Base,  get_db
from app.models import User, Books, Myshelf, Reviews, Document
from app.security.authorization import hash_password

load_dotenv()

# 1. Test database connection
test_engine= create_engine(os.environ["TEST_DATABASE_URL"])

if not test_engine.url.database.endswith("_test"):
    raise RuntimeError("TEST_DATABASE_URL must name a database that ends with _test")

TestingSessionLocal = sessionmaker(
    autoflush= False,
    autocommit= False,
    bind= test_engine
)

# 2. Create tables in the test database
@pytest.fixture(scope="session", autouse=True)
def create_test_tables():
    Base.metadata.create_all(bind=test_engine)
    yield

    Base.metadata.drop_all(bind=test_engine)


# 3. Create a database session for each test
@pytest.fixture
def db_session(create_test_tables):
    connection= test_engine.connect()
    transaction= connection.begin()
    session= TestingSessionLocal(bind=connection)

    yield session

    session.close()
    transaction.rollback()
    connection.close()


# 4. Override FastAPI database dependency
@pytest.fixture
def client(db_session):
    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db]= override_get_db

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()


# 5. Create a normal test user
@pytest.fixture
def test_user(db_session):
    user= User(full_name="testuser",
               email="testuser@example.com",
               password_hash= hash_password("testpassword"),
               role="user"
               )

    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user

# 6. Create an admin test user
@pytest.fixture
def test_admin(db_session):
    admin= User(full_name="testadmin",
                email="testadmin@example.com",
                password_hash=hash_password("adminpassword"),
                role= "admin"
                )

    db_session.add(admin)
    db_session.commit()
    db_session.refresh(admin)

    return admin

# 7. Create authenticated normal user client
@pytest.fixture
def user_client(client, test_user):
    response=client.post(
        "/token",
        data={
            "username":"testuser@example.com",
            "password": "testpassword"
        }
    )

    assert response.status_code == 200

    token= response.json()["access_token"]

    client.headers.update({
        "Authorization": f"Bearer {token}"
    })

    return client


# 8. Create authenticated admin client
@pytest.fixture
def admin_client(client, test_admin):
    response= client.post(
        "/token",
        data={
            "username": "testadmin@example.com",
            "password": "adminpassword"
        }
    )

    assert response.status_code == 200

    token= response.json()["access_token"]

    client.headers.update({
        "Authorization": f"Bearer {token}"
    })

    return client

# Add a book to get_book endpoint
@pytest.fixture
def test_book(db_session):
    book = Books(
        title="Test Book",
        author="Test Author",
        genre="Technology",
        published_year=2025
    )

    db_session.add(book)
    db_session.commit()
    db_session.refresh(book)

    return book


@pytest.fixture
def test_myshelf(db_session, test_user, test_book):
    shelf= Myshelf(user_id=test_user.id,
                   book_id= test_book.id,
                   status="read",
                   is_favorite=True)
    db_session.add(shelf)
    db_session.commit()
    db_session.refresh(shelf)
    return shelf

# Create a normal other user
@pytest.fixture
def other_user(db_session):
    user= User(full_name= "otheruser",
               email= "otheruser@example.com",
               password_hash= hash_password("otherpassword"),
               role= "user")
    
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    
    return user

# Create authenticated other user client
@pytest.fixture
def other_user_client(client, other_user):
    response= client.post(
        "/token",
        data={
            "username":"otheruser@example.com",
            "password": "otherpassword"
        }
    )
    assert response.status_code == 200
    token= response.json()["access_token"]
    client.headers.update({
        "Authorization": f"Bearer {token}"
    })

    return client

# Create a books list
@pytest.fixture
def test_myshelf_records(db_session, test_user):
    books=[
        Books(title="Test Book 1",
            author="Author 1",
            genre="Technology",
            published_year=2022
        ),
        Books(
            title="Test Book 2",
            author="Author 2",
            genre="Finance",
            published_year=2023
        ),
        Books(
            title="Test Book 3",
            author="Author 3",
            genre="Psychology",
            published_year=2024
        )
    ]

    db_session.add_all(books)
    db_session.flush()

    shelves= [
        Myshelf(
            user_id=test_user.id,
            book_id=books[0].id,
            status="read",
            is_favorite=True
        ),
        Myshelf(
            user_id=test_user.id,
            book_id=books[1].id,
            status="currently_reading",
            is_favorite=False
        ),
        Myshelf(
            user_id=test_user.id,
            book_id=books[2].id,
            status="read",
            is_favorite=False

        )
    ]

    db_session.add_all(shelves)
    db_session.commit()

    return shelves

# Create a review
@pytest.fixture
def test_review(db_session, test_user, test_book):
    review = Reviews(
        user_id=test_user.id,
        book_id=test_book.id,
        review="A test review"
    )

    db_session.add(review)
    db_session.commit()
    db_session.refresh(review)

    return review
