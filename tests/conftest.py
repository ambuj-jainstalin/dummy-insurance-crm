import os
from pathlib import Path
import tempfile

import pytest
from fastapi.testclient import TestClient


_db_file = tempfile.NamedTemporaryFile(prefix="global-excel-crm-test-", suffix=".db", delete=False)
_db_file.close()
TEST_DB_PATH = Path(_db_file.name)
os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB_PATH.as_posix()}"
os.environ.pop("CRM_API_KEY", None)

from app.data.database import engine  # noqa: E402
from app.main import app  # noqa: E402
from scripts.seed_db import seed  # noqa: E402


@pytest.fixture(scope="session", autouse=True)
def seeded_database():
    seed()
    yield
    engine.dispose()
    TEST_DB_PATH.unlink(missing_ok=True)


@pytest.fixture(scope="session")
def client(seeded_database):
    with TestClient(app) as test_client:
        yield test_client
