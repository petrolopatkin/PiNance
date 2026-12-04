import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from app.models import Base, User
from app.database import get_db
from app.main import app
from app.security import hash_password

test_engine = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool
)

@event.listens_for(test_engine, "connect")
def enable_foreign_keys(dbapi_connection, connection_record):
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()

TestingSessionLocal = sessionmaker(
    bind=test_engine,
    autoflush=False,
    autocommit=False
)

@pytest.fixture
def test_db():
    Base.metadata.create_all(bind=test_engine)

    db = TestingSessionLocal()

    try:
        yield db
    finally:
        db.close()

        Base.metadata.drop_all(bind=test_engine)


@pytest.fixture
def test_client(test_db):
    def override_get_db():
        yield test_db

    app.dependency_overrides[get_db] = override_get_db

    yield TestClient(app)

    app.dependency_overrides.clear()


@pytest.fixture
def test_user(test_db):
    user = User(
        id=1,
        username="Peter",
        email="peter@example.com",
        hashed_password=hash_password("test-password-hash")
    )

    test_db.add(user)
    test_db.commit()

    return user


@pytest.fixture
def user_factory(test_db):
    def create_user(user_id, username, email, password="MyPassword123!"):
        user = User(
            id=user_id,
            username=username,
            email=email,
            hashed_password=hash_password(password)
        )

        test_db.add(user)
        test_db.commit()

        return user

    return create_user