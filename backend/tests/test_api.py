import os
from collections.abc import Generator

os.environ["USE_MOCK_LLM"] = "true"
os.environ["DATABASE_URL"] = "sqlite:///./test_dayfold.db"

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app
from app.models.closure_session import ClosureSession


engine = create_engine(
    "sqlite:///:memory:",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
    pool_pre_ping=True,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def override_get_db() -> Generator[Session, None, None]:
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db


def setup_function() -> None:
    _ = ClosureSession
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)


def test_health() -> None:
    client = TestClient(app)
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_analyze_creates_session_complete_and_fetch() -> None:
    client = TestClient(app)
    payload = {
        "brain_dump": "明天 presentation，群消息还没回，明早必须记得带护照，我还想再看一集剧。",
        "current_time": "23:38",
        "target_sleep_time": "00:00",
    }

    analyze_response = client.post("/api/v1/closure/analyze", json=payload)

    assert analyze_response.status_code == 200
    data = analyze_response.json()
    assert data["session_id"]
    assert "closure_message" in data
    assert "needs_attention" in data

    fetch_response = client.get(f"/api/v1/closure/{data['session_id']}")
    assert fetch_response.status_code == 200
    fetched = fetch_response.json()
    assert fetched["status"] == "planned"
    assert fetched["brain_dump"] == payload["brain_dump"]
    assert "needs_attention" in fetched["plan"]

    complete_response = client.post(
        f"/api/v1/closure/{data['session_id']}/complete",
        json={"completed": True},
    )
    assert complete_response.status_code == 200
    assert complete_response.json()["success"] is True

    fetched_after_complete = client.get(f"/api/v1/closure/{data['session_id']}").json()
    assert fetched_after_complete["status"] == "completed"
