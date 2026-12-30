from fastapi.testclient import TestClient

from app.config import get_settings
from app.main import app


def test_public_portfolio_security_avatar_and_url_toggle(tmp_path, monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "")
    monkeypatch.setenv("SQLITE_PATH", str(tmp_path / "test_portfolio.db"))
    monkeypatch.setenv("ADMIN_USERNAME", "admin")
    monkeypatch.setenv("ADMIN_PASSWORD", "test-pass-123")
    monkeypatch.setenv("SECRET_KEY", "unit-test-secret-key-portfolio")
    get_settings.cache_clear()

    try:
        with TestClient(app) as client:
            pub = client.get("/api/public/portfolio")
            assert pub.status_code == 200
            data = pub.json()
            assert len(data["projects"]) == 6
            assert len(data["experience"]) == 4

            # Malicious shell / XSS / SQLi payloads are blocked
            for bad_msg in [
                "#!/bin/bash\nrm -rf /",
                "Hello <script>alert(1)</script>",
                "Run $(whoami) on server",
                "test' OR '1'='1; DROP TABLE users;",
            ]:
                blocked = client.post(
                    "/api/public/contact",
                    json={
                        "name": "Attacker",
                        "email": "bad@example.com",
                        "phone": "+91 9876543210",
                        "subject": "Test",
                        "message": bad_msg,
                    },
                )
                assert blocked.status_code == 422

            # Valid contact submission with mobile number succeeds
            ok_msg = client.post(
                "/api/public/contact",
                json={
                    "name": "Recruiter Jane",
                    "email": "jane@company.com",
                    "phone": "+91 98765 43210",
                    "subject": "Backend Engineer Role",
                    "message": "Loved your portfolio. Can we schedule an interview this week?",
                },
            )
            assert ok_msg.status_code == 201

            # Admin login
            login = client.post(
                "/admin/login",
                data={"username": "admin", "password": "test-pass-123"},
                follow_redirects=False,
            )
            assert login.status_code == 303

            ov = client.get("/api/admin/overview").json()
            assert ov["messages"][0]["phone"] == "+91 98765 43210"

            # Toggle live URL off for TradeNXT (project with a live_url)
            tradenxt = next(p for p in ov["projects"] if p["slug"] == "tradenxt-platform")
            assert tradenxt["show_live_url"] is True

            toggled = client.patch(f"/api/admin/projects/{tradenxt['id']}/toggle-url")
            assert toggled.status_code == 200
            assert toggled.json()["show_live_url"] is False

            # Public API hides the URL when deactivated while keeping it stored in admin
            pub_after = client.get("/api/public/portfolio").json()
            pub_tn = next(p for p in pub_after["projects"] if p["slug"] == "tradenxt-platform")
            assert pub_tn["show_live_url"] is False
            assert pub_tn["live_url"] == ""
    finally:
        get_settings.cache_clear()