from fastapi.testclient import TestClient

from app.config import get_settings
from app.main import app


def test_public_portfolio_fullstack_sites_security_and_admin_flow(tmp_path, monkeypatch):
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
            assert data["fullstack_sites"] == []

            # Admin login
            login = client.post(
                "/admin/login",
                data={"username": "admin", "password": "test-pass-123"},
                follow_redirects=False,
            )
            assert login.status_code == 303

            # Reject unsafe javascript: URL
            bad_site = client.post(
                "/api/admin/fullstack-sites",
                json={"site_url": "javascript:alert(1)", "title": "Bad"},
            )
            assert bad_site.status_code == 422

            # Add valid live website URL (auto-adds https:// and derives host title)
            created = client.post(
                "/api/admin/fullstack-sites",
                json={
                    "site_url": "tradenxt.blissenterprise.in",
                    "subtitle": "Live NSE F&O Analytics",
                    "preview_mode": "iframe",
                    "display_order": 1,
                    "is_active": True,
                },
            )
            assert created.status_code == 201
            site = created.json()
            assert site["site_url"] == "https://tradenxt.blissenterprise.in"
            assert site["title"] == "tradenxt.blissenterprise.in"

            # Visible in public API
            pub_after = client.get("/api/public/portfolio").json()
            assert len(pub_after["fullstack_sites"]) == 1

            # Pausing hides it from public API (frontend falls back to quotes)
            toggled = client.patch(f"/api/admin/fullstack-sites/{site['id']}/toggle")
            assert toggled.status_code == 200
            assert toggled.json()["is_active"] is False
            assert client.get("/api/public/portfolio").json()["fullstack_sites"] == []
    finally:
        get_settings.cache_clear()