import json
import os
import secrets
import tempfile
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from fastapi.testclient import TestClient

tmp = tempfile.TemporaryDirectory()
os.environ.update(
    DATABASE_URL=os.getenv("TEST_DATABASE_URL") or f"sqlite:///{tmp.name}/test.db",
    JWT_SECRET=secrets.token_hex(32),
    GEMINI_API_KEY="",
    CORS_ORIGINS="http://localhost:3000",
)

from app.database import SessionLocal
from app.main import app
from app.models import User, UserRole
from app.routes import ai

API = "/api/v1"
PASSWORD = "test-only password 123"


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c


def register(client, name):
    data = {"email": name + "@example.org", "name": name, "password": PASSWORD}
    response = client.post(API + "/auth/register", json=data)
    assert response.status_code == 201, response.text
    return {"Authorization": "Bearer " + response.json()["access_token"]}


def test_registration_and_login(client):
    headers = register(client, "sam")
    profile = client.get(API + "/users/me", headers=headers).json()
    assert profile["role"] == "student" and "password" not in profile
    data = {"name": "Sam", "email": "SAM@example.org", "password": PASSWORD}
    assert client.post(API + "/auth/register", json=data).status_code == 409
    assert client.post(API + "/auth/register", json={**data, "role": "admin"}).status_code == 422
    login = {"username": data["email"], "password": PASSWORD}
    assert client.post(API + "/auth/login", data=login).status_code == 200
    assert client.post(API + "/auth/login", data={**login, "password": "wrong"}).status_code == 401


def test_admin_role(client):
    headers = register(client, "manager")
    assert client.get(API + "/admin/stats", headers=headers).status_code == 403
    with SessionLocal() as db:
        db.query(User).filter_by(name="manager").one().role = UserRole.ADMIN
        db.commit()
    assert client.get(API + "/admin/stats", headers=headers).status_code == 200


def test_student_isolation(client):
    first, second = register(client, "alex"), register(client, "lee")
    note = {"course_id": 2, "content": "personal"}
    assert client.post(API + "/notes/save", headers=first, json=note).status_code == 200
    assert client.get(API + "/notes/2", headers=first).json()[0]["content"] == "personal"
    assert client.get(API + "/notes/2", headers=second).json() == []
    result = {"subject": "Physics", "score": 83}
    for invalid in ({**result, "score": 101}, {**result, "email": "lee@example.org"}):
        assert client.post(API + "/assessments/submit", headers=first, json=invalid).status_code == 422
    assert client.post(API + "/assessments/submit", headers=first, json=result).status_code == 200
    for headers, expected in ((first, 83), (second, 0)):
        profile = client.get(API + "/users/me", headers=headers).json()
        assert json.loads(profile["subjects"])["Physics"] == expected
    assert "top_match" in client.get(API + "/ml/match", headers=first).json()


@pytest.mark.parametrize("path", ["/users/me", "/admin/students", "/notes/1", "/ml/match"])
def test_auth_required(client, path):
    assert client.get(API + path).status_code == 401


def test_tutor(client, monkeypatch):
    url = API + "/ai/chat"
    body = {"prompt": "Explain gravity"}
    assert client.post(url, json=body).status_code == 401
    headers = register(client, "tutor")
    assert "offline" in client.post(url, headers=headers, json=body).json()["response"]
    assert client.post(url, headers=headers, json=body).json()["available"] is False
    assert client.post(url, headers=headers, json={"prompt": "x" * 4001}).status_code == 422
    generate = AsyncMock(return_value=SimpleNamespace(text="Gravity is attractive."))
    fake = SimpleNamespace(aio=SimpleNamespace(models=SimpleNamespace(generate_content=generate)))
    monkeypatch.setattr(ai, "client", fake)
    assert client.post(url, headers=headers, json=body).json()["response"] == "Gravity is attractive."
    generate.side_effect = RuntimeError("private diagnostic")
    error = client.post(url, headers=headers, json=body)
    assert error.status_code == 502 and "private diagnostic" not in error.text


@pytest.mark.parametrize("path,body", [
    ("/notes/save", {"course_id": 1, "content": "example"}),
    ("/assessments/submit", {"subject": "Physics", "score": 30}),
])
def test_writes_require_login(client, path, body):
    assert client.post(API + path, json=body).status_code == 401


def test_expired_session(client):
    import jwt
    token = jwt.encode({"sub": "1", "exp": 1}, os.environ["JWT_SECRET"], algorithm="HS256")
    assert client.get(API + "/users/me", headers={"Authorization": "Bearer " + token}).status_code == 401


def test_allowed_browser_origins(client):
    for origin, expected in [("http://localhost:3000", 200), ("https://example.org", 400)]:
        response = client.options(API + "/notes/save", headers={
            "Origin": origin, "Access-Control-Request-Method": "POST",
        })
        assert response.status_code == expected


def test_private_state_and_atomic_profile_update(client):
    a, b = register(client, "learnera"), register(client, "learnerb")
    url = API + "/users/me"
    changes = dict(events=[dict(id=1, date="2027-01-01", time="10:00", title="Study", type="Study Session")],
                   peers=["Jane"], reminders=True, discovery=False, name="Updated")
    assert client.patch(url, headers=a, json=changes).status_code == 200
    for key, value in changes.items():
        assert client.get(url, headers=a).json()[key] == value
        assert client.get(url, headers=b).json()[key] != value
    assert client.patch(url, headers=b, json={"user_id": 1}).status_code == 422
    update = dict(current_password="incorrect", new_password=PASSWORD + "!", name="Rejected")
    assert client.patch(url, headers=a, json=update).status_code == 400
    assert client.get(url, headers=a).json()["name"] == "Updated"
    update.update(current_password=PASSWORD, name="Updated")
    assert client.patch(url, headers=a, json=update).status_code == 200
    for password, status in [(PASSWORD, 401), (PASSWORD + "!", 200)]:
        assert client.post(API + "/auth/login", data={"username": "learnera@example.org", "password": password}).status_code == status


def test_discovery_opt_out(client):
    student = register(client, "mathmentor")
    seeker = register(client, "seeker")
    client.post(API + "/assessments/submit", headers=student, json={"subject": "Mathematics", "score": 100})
    def best():
        return client.get(API + "/ml/match", headers=seeker).json()["top_match"]
    assert best()["name"] == "mathmentor" and not best()["demo"]
    assert client.patch(API + "/users/me", headers=student, json={"discovery": False}).status_code == 200
    assert best()["name"] != "mathmentor"
