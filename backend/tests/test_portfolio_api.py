from fastapi.testclient import TestClient

from app.config import get_settings
from app.main import app


def test_public_portfolio_contact_and_admin_flow(tmp_path, monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "")
    monkeypatch.setenv("SQLITE_PATH", str(tmp_path / "test_portfolio.db"))
    monkeypatch.setenv("ADMIN_USERNAME", "admin")
    monkeypatch.setenv("ADMIN_PASSWORD", "test-pass-123")
    monkeypatch.setenv("SECRET_KEY", "unit-test-secret-key-portfolio")
    get_settings.cache_clear()

    try:
        with TestClient(app) as client:
            # 1. Public portfolio endpoint returns seeded data
            pub = client.get("/api/public/portfolio")
            assert pub.status_code == 200
            data = pub.json()
            assert data["profile"]["full_name"] == "Sourjya Nagori"
            assert len(data["projects"]) >= 3

            # 2. Public contact form saves valid inquiry
            msg = client.post(
                "/api/public/contact",
                json={
                    "name": "Recruiter Jane",
                    "email": "jane@company.com",
                    "subject": "Backend Engineer Role",
                    "message": "Loved your FastAPI portfolio. Let us connect.",
                },
            )
            assert msg.status_code == 201
            assert msg.json()["received"] is True

            # 3. Admin API rejects unauthenticated access
            unauth = client.get("/api/admin/overview")
            assert unauth.status_code == 401

            # 4. Admin login sets signed session cookie
            login = client.post(
                "/admin/login",
                data={"username": "admin", "password": "test-pass-123"},
                follow_redirects=False,
            )
            assert login.status_code == 303

            # 5. Authenticated admin can view contact inbox and add a project
            ov = client.get("/api/admin/overview")
            assert ov.status_code == 200
            assert len(ov.json()["messages"]) == 1

            new_proj = client.post(
                "/api/admin/projects",
                json={
                    "title": "FarePulse India",
                    "summary": "Multi-app ride fare estimator with deep links.",
                    "architecture_note": "Open routing API + city tariff engine.",
                    "tech_stack": "Python, FastAPI, Redis",
                    "display_order": 4,
                    "is_featured": True,
                },
            )
            assert new_proj.status_code == 201

            snap = client.get("/api/admin/snapshot")
            assert snap.status_code == 200
            assert "FarePulse India" in snap.text
    finally:
        get_settings.cache_clear()