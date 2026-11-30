"""上线前的关键行为回归测试。

覆盖的是「改坏了会静默出事」的地方：注册校验、鉴权、数据隔离、
AI Key 校验。不测 AI 生成本身（那要真 Key，也不稳定）。
"""
import uuid

from conftest import auth, login, register


def unique_email() -> str:
    return f"u{uuid.uuid4().hex[:8]}@example.com"


class TestRegisterValidation:
    def test_empty_password_rejected(self, client):
        response = client.post(
            "/api/auth/register", json={"username": "甲", "email": unique_email(), "password": ""}
        )
        assert response.status_code == 422

    def test_short_password_rejected(self, client):
        response = client.post(
            "/api/auth/register", json={"username": "甲", "email": unique_email(), "password": "12345"}
        )
        assert response.status_code == 422

    def test_password_over_72_bytes_rejected(self, client):
        # bcrypt 只吃 72 字节，25 个汉字就超了，必须在校验层拦住而不是 500
        response = client.post(
            "/api/auth/register", json={"username": "甲", "email": unique_email(), "password": "密" * 25}
        )
        assert response.status_code == 422

    def test_invalid_email_rejected(self, client):
        response = client.post(
            "/api/auth/register", json={"username": "甲", "email": "not-an-email", "password": "123456"}
        )
        assert response.status_code == 422

    def test_email_is_normalized_and_reusable_with_case(self, client):
        email = unique_email()
        noisy = f"  {email.upper()}  "
        assert register(client, email=noisy).status_code == 200
        # 大小写不同不能重复注册
        assert register(client, email=email.lower()).status_code == 400
        # 小写能登录，说明库里存的是归一化后的值
        response = client.post("/api/auth/login", json={"email": email.lower(), "password": "123456"})
        assert response.status_code == 200

    def test_duplicate_email_rejected(self, client):
        email = unique_email()
        assert register(client, email=email).status_code == 200
        assert register(client, email=email).status_code == 400


class TestLogin:
    def test_wrong_password_rejected(self, client):
        email = unique_email()
        register(client, email=email)
        response = client.post("/api/auth/login", json={"email": email, "password": "wrong123"})
        assert response.status_code == 401

    def test_lockout_after_five_failures(self, client):
        email = unique_email()
        register(client, email=email)
        for _ in range(5):
            client.post("/api/auth/login", json={"email": email, "password": "wrong123"})
        blocked = client.post("/api/auth/login", json={"email": email, "password": "123456"})
        assert blocked.status_code == 429


class TestAuthGuard:
    def test_me_requires_token(self, client):
        assert client.get("/api/auth/me").status_code == 401

    def test_malformed_token_is_401_not_500(self, client):
        header = {"Authorization": "Bearer not-a-jwt"}
        assert client.get("/api/auth/me", headers=header).status_code == 401

    def test_token_without_sub_is_401(self, client):
        from app.security import SECRET_KEY  # noqa: F401
        import jwt

        from app.security import ALGORITHM

        token = jwt.encode({"foo": "bar"}, SECRET_KEY, algorithm=ALGORITHM)
        response = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
        assert response.status_code == 401


class TestDataIsolation:
    def test_conversation_not_visible_to_other_user(self, client):
        email_a, email_b = unique_email(), unique_email()
        register(client, email=email_a, username="甲")
        register(client, email=email_b, username="乙")

        created = client.post("/api/conversations", json={"title": "我的会话"}, headers=auth(client, email_a))
        assert created.status_code == 200
        conversation_id = created.json()["id"]

        headers_b = auth(client, email_b)
        assert client.get(f"/api/conversations/{conversation_id}/messages", headers=headers_b).status_code == 404
        listed = client.get("/api/conversations", headers=headers_b).json()
        assert conversation_id not in [item["id"] for item in listed]


class TestAIKeyGuard:
    def test_stream_rejects_missing_key(self, client):
        email = unique_email()
        register(client, email=email)
        headers = auth(client, email)
        created = client.post("/api/conversations", json={"title": "x"}, headers=headers).json()
        response = client.post(
            f"/api/conversations/{created['id']}/messages/stream",
            json={"content": "你好"},
            headers=headers,
        )
        assert response.status_code == 428

    def test_explanation_rejects_missing_key(self, client):
        email = unique_email()
        register(client, email=email)
        response = client.post("/api/questions/1/explanation", headers=auth(client, email))
        # 题不存在时应先报 428（依赖在路由之前执行），不能把 Key 校验漏掉
        assert response.status_code == 428


class TestContentLimits:
    def test_too_long_message_rejected(self, client):
        email = unique_email()
        register(client, email=email)
        headers = {**auth(client, email), "X-AI-Key": "sk-test"}
        created = client.post("/api/conversations", json={"title": "x"}, headers=headers).json()
        response = client.post(
            f"/api/conversations/{created['id']}/messages/stream",
            json={"content": "a" * 5000},
            headers=headers,
        )
        assert response.status_code == 422


class TestExport:
    def test_export_requires_token(self, client):
        assert client.get("/api/me/export").status_code == 401

    def test_export_contains_only_own_data(self, client):
        email = unique_email()
        register(client, email=email)
        response = client.get("/api/me/export", headers=auth(client, email))
        assert response.status_code == 200
        assert "attachment" in response.headers["content-disposition"]
        payload = response.json()
        assert payload["account"]["email"] == email
        assert "password_hash" not in response.text
        for key in ("conversations", "wrongQuestions", "vocabulary", "studyPlans"):
            assert key in payload


class TestHealth:
    def test_healthz(self, client):
        assert client.get("/healthz").json() == {"ok": True}

    def test_request_id_header_present(self, client):
        assert client.get("/healthz").headers.get("x-request-id")
