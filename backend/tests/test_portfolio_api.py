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


def test_captcha_protected_contact_numbers(tmp_path, monkeypatch):
    from itsdangerous import URLSafeTimedSerializer

    monkeypatch.setenv("DATABASE_URL", "")
    monkeypatch.setenv("SQLITE_PATH", str(tmp_path / "test_captcha.db"))
    monkeypatch.setenv("ADMIN_USERNAME", "admin")
    monkeypatch.setenv("ADMIN_PASSWORD", "test-pass-123")
    monkeypatch.setenv("SECRET_KEY", "unit-test-captcha-secret")
    get_settings.cache_clear()

    try:
        with TestClient(app) as client:
            client.post(
                "/admin/login",
                data={"username": "admin", "password": "test-pass-123"},
                follow_redirects=False,
            )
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
                    "mobile_number": "+91 98765 43210",
                    "whatsapp_number": "+91 98765 00001",
                    "github_url": p["github_url"],
                    "linkedin_url": p["linkedin_url"],
                    "resume_url": p["resume_url"],
                    "avatar_url": p["avatar_url"],
                    "bg_image_url": p["bg_image_url"],
                    "bg_opacity": p["bg_opacity"],
                    "boot_lines": p["boot_lines"],
                    "default_theme": "dark",
                },
            )
            assert upd.status_code == 200

            # Public portfolio must NOT leak raw phone numbers
            pub = client.get("/api/public/portfolio").json()["profile"]
            assert "mobile_number" not in pub
            assert "whatsapp_number" not in pub
            assert pub["has_mobile"] is True
            assert pub["has_whatsapp"] is True

            # Fetch signed SVG captcha
            cap = client.get("/api/public/contact-captcha").json()
            assert cap["captcha_image"].startswith("data:image/svg+xml;base64,")

            # Wrong answer is rejected
            bad = client.post(
                "/api/public/reveal-contact",
                json={"token": cap["token"], "answer": "9999"},
            )
            assert bad.status_code == 422

            # Correct answer reveals both numbers and wa.me link
            s = URLSafeTimedSerializer("unit-test-captcha-secret", salt="portfolio-contact-captcha")
            expected = s.loads(cap["token"])["ans"]
            ok = client.post(
                "/api/public/reveal-contact",
                json={"token": cap["token"], "answer": expected},
            )
            assert ok.status_code == 200
            body = ok.json()
            assert body["mobile_number"] == "+91 98765 43210"
            assert body["whatsapp_number"] == "+91 98765 00001"
            assert body["whatsapp_link"] == "https://wa.me/919876500001"
    finally:
        get_settings.cache_clear()
