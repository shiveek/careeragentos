import pytest
from collections.abc import Generator
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.security import create_access_token, hash_password
from app.db.base import Base
from app.db.dependencies import get_db
from app.main import app
from app.models.user import User


# Create an in-memory SQLite database for testing
SQLALCHEMY_TEST_DATABASE_URL = "sqlite:///:memory:"

engine = create_engine(
    SQLALCHEMY_TEST_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)

TestingSessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False,
)


@pytest.fixture(scope="function")
def db() -> Generator[Session, None, None]:
    Base.metadata.create_all(bind=engine)
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)


@pytest.fixture(scope="function")
def client(db: Session) -> Generator[TestClient, None, None]:
    def _get_test_db() -> Generator[Session, None, None]:
        yield db

    app.dependency_overrides[get_db] = _get_test_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture(scope="function")
def test_user1(db: Session) -> User:
    user = User(
        email="candidate1@example.com",
        full_name="Alice Candidate",
        hashed_password=hash_password("password123"),
        is_active=True,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@pytest.fixture(scope="function")
def test_user2(db: Session) -> User:
    user = User(
        email="candidate2@example.com",
        full_name="Bob Candidate",
        hashed_password="password456",
        is_active=True,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


from app.core.config import settings

if len(settings.jwt_secret_key) < 32:
    settings.jwt_secret_key = "dev_jwt_secret_key_change_in_production_32bytes_min"


@pytest.fixture(scope="function")
def auth_headers_user1(test_user1: User) -> dict[str, str]:
    token = create_access_token(str(test_user1.id))
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture(scope="function")
def auth_headers_user2(test_user2: User) -> dict[str, str]:
    token = create_access_token(str(test_user2.id))
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture(scope="function")
def auth_headers(auth_headers_user1: dict[str, str]) -> dict[str, str]:
    return auth_headers_user1


@pytest.fixture(scope="function")
def test_user(test_user1: User) -> User:
    return test_user1


@pytest.fixture(scope="function")
def test_user_2(test_user2: User) -> User:
    return test_user2
