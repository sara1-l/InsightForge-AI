import os
import subprocess
import sys
import tempfile
from collections.abc import Generator
from pathlib import Path

# Tests must never run against the development database.
TEST_DATABASE_URL = os.environ.get(
    "TEST_DATABASE_URL",
    "postgresql+psycopg2://insightforge:insightforge@localhost:5432/insightforge_test",
)
os.environ["DATABASE_URL"] = TEST_DATABASE_URL

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import delete
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.session import SessionLocal
from app.main import app
from app.models.ai_trace import AIRetrievalChunk, AIResponseTrace
from app.models.chat import ChatMessage, ChatSession
from app.models.discovery import DiscoveryImport, DiscoverySearch
from app.models.document import Document
from app.models.document_chunk import DocumentChunk
from app.models.document_knowledge import DocumentKnowledge
from app.models.document_processing_log import DocumentProcessingLog
from app.models.project_intelligence import ProjectIntelligence
from app.models.research_project import ResearchProject
from app.models.research_agent import AgentSession, AgentStep
from app.models.research_report import ResearchReport, ResearchReportVersion
from app.models.user import User
from app.models.workspace import (
    ActivityLog,
    Bookmark,
    Favorite,
    ReadingStatus,
    Tag,
    TagAssignment,
    WorkspaceNote,
)
from app.storage.local import LocalFilesystemStorage, storage
from tests.fake_embeddings import FakeEmbeddingService
from tests.fake_llm import FakeLLMProvider


def _ensure_test_database() -> None:
    import psycopg2
    from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT

    admin_url = os.environ.get(
        "DATABASE_ADMIN_URL",
        "postgresql://insightforge:insightforge@localhost:5432/insightforge",
    )
    test_db_name = TEST_DATABASE_URL.rsplit("/", 1)[-1]

    conn = psycopg2.connect(admin_url)
    conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT 1 FROM pg_database WHERE datname = %s", (test_db_name,))
            if cur.fetchone() is None:
                cur.execute(f'CREATE DATABASE "{test_db_name}"')
    finally:
        conn.close()

    backend_root = Path(__file__).resolve().parents[1]
    subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "head"],
        cwd=backend_root,
        env={**os.environ, "DATABASE_URL": TEST_DATABASE_URL},
        check=True,
        capture_output=True,
    )


@pytest.fixture(scope="session", autouse=True)
def test_database() -> Generator[None, None, None]:
    assert settings.database_url == TEST_DATABASE_URL, (
        "Pytest must use the isolated test database. "
        f"Expected {TEST_DATABASE_URL}, got {settings.database_url}"
    )
    _ensure_test_database()
    yield


@pytest.fixture(scope="session")
def test_storage_root() -> Generator[str, None, None]:
    with tempfile.TemporaryDirectory() as tmpdir:
        yield tmpdir


@pytest.fixture(autouse=True)
def mock_llm(monkeypatch: pytest.MonkeyPatch) -> Generator[None, None, None]:
    fake = FakeLLMProvider()
    monkeypatch.setattr("app.llm.factory.get_llm_provider", lambda: fake)
    monkeypatch.setattr("app.llm.service.get_llm_provider", lambda: fake)
    monkeypatch.setattr(settings, "confidence_medium_threshold", 0.01)
    monkeypatch.setattr(settings, "confidence_high_threshold", 0.3)
    monkeypatch.setattr(settings, "confidence_refuse_threshold", 0.001)
    yield


@pytest.fixture(autouse=True)
def mock_embeddings(monkeypatch: pytest.MonkeyPatch) -> Generator[None, None, None]:
    fake = FakeEmbeddingService()
    monkeypatch.setattr("app.retrieval.embeddings.embedding_service", fake)
    monkeypatch.setattr("app.services.indexing_service.embedding_service", fake)
    monkeypatch.setattr("app.services.retrieval_service.embedding_service", fake)
    yield


@pytest.fixture(autouse=True)
def override_storage(test_storage_root: str, monkeypatch: pytest.MonkeyPatch) -> Generator[None, None, None]:
    test_storage = LocalFilesystemStorage(test_storage_root)
    monkeypatch.setattr("app.storage.local.storage", test_storage)
    monkeypatch.setattr("app.services.document_service.storage", test_storage)
    monkeypatch.setattr("app.services.discovery_import_service.storage", test_storage)
    monkeypatch.setattr("app.services.project_service.storage", test_storage)
    monkeypatch.setattr("app.processing.pipeline.storage", test_storage)
    monkeypatch.setattr(settings, "storage_root", test_storage_root)
    yield


@pytest.fixture
def db() -> Generator[Session, None, None]:
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture
def client() -> Generator[TestClient, None, None]:
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture(autouse=True)
def clean_database() -> Generator[None, None, None]:
    session = SessionLocal()
    try:
        session.execute(delete(AIRetrievalChunk))
        session.execute(delete(AIResponseTrace))
        session.execute(delete(ChatMessage))
        session.execute(delete(ChatSession))
        session.execute(delete(ActivityLog))
        session.execute(delete(ReadingStatus))
        session.execute(delete(TagAssignment))
        session.execute(delete(Tag))
        session.execute(delete(Favorite))
        session.execute(delete(Bookmark))
        session.execute(delete(WorkspaceNote))
        session.execute(delete(DiscoveryImport))
        session.execute(delete(DiscoverySearch))
        session.execute(delete(DocumentProcessingLog))
        session.execute(delete(DocumentChunk))
        session.execute(delete(DocumentKnowledge))
        session.execute(delete(Document))
        session.execute(delete(ProjectIntelligence))
        session.execute(delete(AgentStep))
        session.execute(delete(AgentSession))
        session.execute(delete(ResearchReportVersion))
        session.execute(delete(ResearchReport))
        session.execute(delete(ResearchProject))
        session.execute(delete(User))
        session.commit()
        yield
    finally:
        session.close()


@pytest.fixture
def auth_headers(client: TestClient) -> dict[str, str]:
    email = "testuser@example.com"
    password = "testpassword123"
    client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": password, "full_name": "Test User"},
    )
    login_response = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": password},
    )
    token = login_response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}
