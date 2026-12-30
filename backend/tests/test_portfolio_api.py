from fastapi.testclient import TestClient

from app.config import get_settings
from app.main import app


def test_public_portfolio_security_bg_and_url_toggle(tmp_path, monkeypatch):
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
            assert data["profile"]["bg_opacity"] == 45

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

            # Admin login
            login = client.post(
                "/admin/login",
                data={"username": "admin", "password": "test-pass-123"},
                follow_redirects=False,
            )
            assert login.status_code == 303

            # Update background image and opacity via admin API
            p = client.get("/api/admin/overview").json()["profile"]
            upd = client.put(
                "/api/admin/profile",
                json={
                    "full_name": p["full_name"],
                    "role_title": p["role_title"],
                    "location": p["location"],
                    "availability_badge": p["availability_badge"],
                    "bio": p["bio"],
                    "email": p["email"],
                    "github_url": p["github_url"],
                    "linkedin_url": p["linkedin_url"],
                    "resume_url": p["resume_url"],
                    "avatar_url": p["avatar_url"],
                    "bg_image_url": "https://images.stockcake.com/example.jpg",
                    "bg_opacity": 72,
                    "boot_lines": p["boot_lines"],
                    "default_theme": "dark",
                },
            )
            assert upd.status_code == 200

            pub_after = client.get("/api/public/portfolio").json()
            assert pub_after["profile"]["bg_image_url"] == "https://images.stockcake.com/example.jpg"
            assert pub_after["profile"]["bg_opacity"] == 72
    finally:
        get_settings.cache_clear()