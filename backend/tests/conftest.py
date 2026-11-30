"""测试环境：必须在导入 app 之前把环境变量设好。

config / db 都在 import 时就读取环境变量，晚一步就来不及了，
所以这里的 os.environ 赋值必须放在所有 app 导入之前。
"""
import os
import tempfile

TEST_DB_DIR = tempfile.mkdtemp(prefix="cet-mate-test-")

os.environ["APP_ENV"] = "dev"
os.environ["SECRET_KEY"] = "test-secret-key-0123456789abcdef0123456789abcdef"
os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB_DIR}/test.db"
os.environ["STATIC_DIR"] = os.path.join(TEST_DB_DIR, "no-such-dist")
for name in ("INVITE_CODES", "MAX_USERS", "ADMIN_EMAILS", "CORS_ORIGINS"):
    os.environ.pop(name, None)

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app import models, ratelimit  # noqa: E402,F401
from app.db import Base, SessionLocal, engine  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture(scope="session")
def client():
    Base.metadata.create_all(engine)
    with TestClient(app) as test_client:
        yield test_client
    Base.metadata.drop_all(engine)


@pytest.fixture(autouse=True)
def reset_ratelimit():
    ratelimit._hits.clear()
    yield
    ratelimit._hits.clear()


@pytest.fixture
def db():
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


def register(client, email="a@example.com", username="甲", password="123456"):
    return client.post("/api/auth/register", json={"username": username, "email": email, "password": password})


def login(client, email="a@example.com", password="123456") -> str:
    response = client.post("/api/auth/login", json={"email": email, "password": password})
    return response.json()["access_token"]


def auth(client, email="a@example.com") -> dict:
    return {"Authorization": f"Bearer {login(client, email)}"}
