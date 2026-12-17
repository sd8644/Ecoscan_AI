import os
import sys
import tempfile
import uuid

# Must happen before importing the app: use a throwaway database and force mock mode.
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
os.environ["ECOSCAN_DB"] = os.path.join(tempfile.mkdtemp(), "test.db")
os.environ["GEMINI_API_KEY"] = ""

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from main import app  # noqa: E402


def make_user_client():
    """A client that is already registered and logged in as a brand-new user."""
    c = TestClient(app)
    r = c.post("/auth/register", json={"username": f"user_{uuid.uuid4().hex[:8]}", "password": "secret123"})
    assert r.status_code == 200, r.text
    return c


@pytest.fixture()
def client():
    return make_user_client()


@pytest.fixture()
def anon():
    return TestClient(app)
