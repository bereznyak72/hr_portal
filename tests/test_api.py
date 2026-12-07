import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.database import Base, get_db
from app.main import app
from app.models import User
from app.auth import get_password_hash

SQLALCHEMY_DATABASE_URL = "sqlite:///./test.db"
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def override_get_db():
    try:
        db = TestingSessionLocal()
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db


@pytest.fixture(scope="function")
def client():
    Base.metadata.create_all(bind=engine)
    with TestClient(app) as c:
        db = TestingSessionLocal()
        admin = User(email="admin@test.local", hashed_password=get_password_hash("admin123"), role="admin")
        db.add(admin)
        db.commit()
        db.close()
        yield c
    Base.metadata.drop_all(bind=engine)


def get_token(client, email, password):
    response = client.post("/auth/login", data={"username": email, "password": password})
    return response.json()["access_token"]


def test_register_candidate(client):
    response = client.post("/auth/register", json={"email": "cand@test.com", "password": "pass123"})
    assert response.status_code == 201
    data = response.json()
    assert data["email"] == "cand@test.com"
    assert data["role"] == "candidate"


def test_register_duplicate(client):
    client.post("/auth/register", json={"email": "dup@test.com", "password": "pass123"})
    response = client.post("/auth/register", json={"email": "dup@test.com", "password": "pass123"})
    assert response.status_code == 400


def test_login_success(client):
    client.post("/auth/register", json={"email": "login@test.com", "password": "pass123"})
    response = client.post("/auth/login", data={"username": "login@test.com", "password": "pass123"})
    assert response.status_code == 200
    assert "access_token" in response.json()


def test_login_fail(client):
    response = client.post("/auth/login", data={"username": "no@test.com", "password": "wrong"})
    assert response.status_code == 401


def test_admin_create_hr(client):
    token = get_token(client, "admin@test.local", "admin123")
    response = client.post(
        "/admin/hr",
        json={"email": "hr@test.com", "password": "hrpass"},
        headers={"Authorization": f"Bearer {token}"}
    )
    assert response.status_code == 201
    assert response.json()["role"] == "hr"


def test_admin_list_hrs(client):
    token = get_token(client, "admin@test.local", "admin123")
    client.post("/admin/hr", json={"email": "hr1@test.com", "password": "hrpass1"}, headers={"Authorization": f"Bearer {token}"})
    response = client.get("/admin/hrs", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 200
    assert len(response.json()) >= 1


def test_hr_create_vacancy(client):
    admin_token = get_token(client, "admin@test.local", "admin123")
    client.post("/admin/hr", json={"email": "hr@test.com", "password": "hrpass"}, headers={"Authorization": f"Bearer {admin_token}"})
    hr_token = get_token(client, "hr@test.com", "hrpass")
    response = client.post(
        "/vacancies/",
        json={"title": "Python Dev", "description": "FastAPI developer needed"},
        headers={"Authorization": f"Bearer {hr_token}"}
    )
    assert response.status_code == 201
    assert response.json()["title"] == "Python Dev"


def test_candidate_apply(client):
    admin_token = get_token(client, "admin@test.local", "admin123")
    client.post("/admin/hr", json={"email": "hr@test.com", "password": "hrpass"}, headers={"Authorization": f"Bearer {admin_token}"})
    hr_token = get_token(client, "hr@test.com", "hrpass")
    vac = client.post("/vacancies/", json={"title": "Dev", "description": "desc"}, headers={"Authorization": f"Bearer {hr_token}"}).json()
    client.post("/auth/register", json={"email": "cand@test.com", "password": "pass123"})
    cand_token = get_token(client, "cand@test.com", "pass123")
    response = client.post(f"/applications/apply/{vac['id']}", headers={"Authorization": f"Bearer {cand_token}"})
    assert response.status_code == 201
    assert response.json()["status"] == "pending"


def test_duplicate_apply(client):
    admin_token = get_token(client, "admin@test.local", "admin123")
    client.post("/admin/hr", json={"email": "hr@test.com", "password": "hrpass"}, headers={"Authorization": f"Bearer {admin_token}"})
    hr_token = get_token(client, "hr@test.com", "hrpass")
    vac = client.post("/vacancies/", json={"title": "Dev", "description": "desc"}, headers={"Authorization": f"Bearer {hr_token}"}).json()
    client.post("/auth/register", json={"email": "cand@test.com", "password": "pass123"})
    cand_token = get_token(client, "cand@test.com", "pass123")
    client.post(f"/applications/apply/{vac['id']}", headers={"Authorization": f"Bearer {cand_token}"})
    response = client.post(f"/applications/apply/{vac['id']}", headers={"Authorization": f"Bearer {cand_token}"})
    assert response.status_code == 400


def test_change_status(client):
    admin_token = get_token(client, "admin@test.local", "admin123")
    client.post("/admin/hr", json={"email": "hr@test.com", "password": "hrpass"}, headers={"Authorization": f"Bearer {admin_token}"})
    hr_token = get_token(client, "hr@test.com", "hrpass")
    vac = client.post("/vacancies/", json={"title": "Dev", "description": "desc"}, headers={"Authorization": f"Bearer {hr_token}"}).json()
    client.post("/auth/register", json={"email": "cand@test.com", "password": "pass123"})
    cand_token = get_token(client, "cand@test.com", "pass123")
    app = client.post(f"/applications/apply/{vac['id']}", headers={"Authorization": f"Bearer {cand_token}"}).json()
    response = client.put(
        f"/applications/{app['id']}/status",
        json={"status": "accepted"},
        headers={"Authorization": f"Bearer {hr_token}"}
    )
    assert response.status_code == 200
    assert response.json()["status"] == "accepted"


def test_unauthorized_access(client):
    response = client.get("/vacancies/my")
    assert response.status_code == 401


def test_wrong_role(client):
    client.post("/auth/register", json={"email": "cand@test.com", "password": "pass123"})
    token = get_token(client, "cand@test.com", "pass123")
    response = client.post("/vacancies/", json={"title": "t", "description": "d"}, headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 403


def test_boundary_empty_title(client):
    admin_token = get_token(client, "admin@test.local", "admin123")
    client.post("/admin/hr", json={"email": "hr@test.com", "password": "hrpass"}, headers={"Authorization": f"Bearer {admin_token}"})
    hr_token = get_token(client, "hr@test.com", "hrpass")
    response = client.post("/vacancies/", json={"title": "", "description": "d"}, headers={"Authorization": f"Bearer {hr_token}"})
    assert response.status_code == 422


def test_invalid_status(client):
    admin_token = get_token(client, "admin@test.local", "admin123")
    client.post("/admin/hr", json={"email": "hr@test.com", "password": "hrpass"}, headers={"Authorization": f"Bearer {admin_token}"})
    hr_token = get_token(client, "hr@test.com", "hrpass")
    vac = client.post("/vacancies/", json={"title": "Dev", "description": "desc"}, headers={"Authorization": f"Bearer {hr_token}"}).json()
    client.post("/auth/register", json={"email": "cand@test.com", "password": "pass123"})
    cand_token = get_token(client, "cand@test.com", "pass123")
    app = client.post(f"/applications/apply/{vac['id']}", headers={"Authorization": f"Bearer {cand_token}"}).json()
    response = client.put(
        f"/applications/{app['id']}/status",
        json={"status": "invalid"},
        headers={"Authorization": f"Bearer {hr_token}"}
    )
    assert response.status_code == 422


def test_nonexistent_vacancy(client):
    client.post("/auth/register", json={"email": "cand@test.com", "password": "pass123"})
    cand_token = get_token(client, "cand@test.com", "pass123")
    response = client.post("/applications/apply/99999", headers={"Authorization": f"Bearer {cand_token}"})
    assert response.status_code == 404
