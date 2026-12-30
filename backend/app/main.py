import base64
from datetime import datetime, timezone
from contextlib import asynccontextmanager
import json
from pathlib import Path
import re
from typing import Any, Literal

from fastapi import Cookie, Depends, FastAPI, File, Form, HTTPException, Request, Response, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
import httpx
from pydantic import BaseModel, Field

from app.auth import (
    SESSION_COOKIE_NAME,
    SESSION_MAX_AGE_SECONDS,
    create_session_token,
    read_session_token,
    require_admin_api,
    verify_admin_credentials,
)
from app.config import get_settings
from app.database import (
    DEFAULT_BG_IMAGE_URL,
    DEFAULT_BG_OPACITY,
    get_db,
    get_db_engine_name,
    init_db,
    seed_initial_content,
    sync_default_catalog,
)
from app.security import (
    format_whatsapp_link,
    generate_contact_captcha,
    validate_optional_phone,
    verify_contact_captcha,
    validate_avatar_url,
    validate_bg_image_url,
    validate_mobile_number,
    validate_safe_text,
    validate_website_url,
)

BASE_DIR = Path(__file__).resolve().parent


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    seed_initial_content()
    yield


_is_prod = get_settings().app_env == "production"

app = FastAPI(
    title="Sourjya Portfolio CMS & API",
    description="Backend API, Contact Inbox, and Admin Panel powering sourjyanagori.github.io",
    version="1.6.0",
    lifespan=lifespan,
    docs_url=None if _is_prod else "/docs",
    redoc_url=None if _is_prod else "/redoc",
    openapi_url=None if _is_prod else "/openapi.json",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=get_settings().cors_origins_list(),
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type"],
)

templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))

@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    if request.url.path != "/api/public/resume":
        response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    return response



class ProfileUpdate(BaseModel):
    full_name: str = Field(..., min_length=1, max_length=120)
    role_title: str = Field(..., min_length=1, max_length=160)
    location: str = Field(..., min_length=1, max_length=120)
    availability_badge: str = Field(..., min_length=1, max_length=140)
    bio: str = Field(..., min_length=10, max_length=2000)
    email: str = Field(..., min_length=3, max_length=255)
    mobile_number: str = Field("", max_length=32)
    whatsapp_number: str = Field("", max_length=32)
    github_url: str = Field("", max_length=255)
    linkedin_url: str = Field("", max_length=255)
    resume_url: str = Field("", max_length=255)
    avatar_url: str = Field("", max_length=500000)
    bg_image_url: str = Field(DEFAULT_BG_IMAGE_URL, max_length=1000000)
    bg_opacity: int = Field(DEFAULT_BG_OPACITY, ge=0, le=100)
    boot_lines: str = Field(..., min_length=1, max_length=1500)
    default_theme: Literal["dark", "light"] = "dark"


class ProjectPayload(BaseModel):
    title: str = Field(..., min_length=1, max_length=140)
    slug: str = Field("", max_length=140)
    summary: str = Field(..., min_length=5, max_length=1000)
    architecture_note: str = Field("", max_length=1000)
    tech_stack: str = Field(..., min_length=1, max_length=255)
    github_url: str = Field("", max_length=255)
    live_url: str = Field("", max_length=255)
    show_live_url: bool = True
    display_order: int = Field(1, ge=1, le=99)
    is_featured: bool = True


class FullstackSitePayload(BaseModel):
    site_url: str = Field(..., min_length=4, max_length=500)
    title: str = Field("", max_length=140)
    subtitle: str = Field("", max_length=200)
    preview_mode: Literal["auto", "iframe", "snapshot"] = "auto"
    display_order: int = Field(1, ge=1, le=99)
    is_active: bool = True


class SkillExperiencePayload(BaseModel):
    entry_type: Literal["skill", "experience"]
    category: str = Field(..., min_length=1, max_length=60)
    title: str = Field(..., min_length=1, max_length=140)
    subtitle: str = Field("", max_length=160)
    timeframe: str = Field("", max_length=60)
    description: str = Field("", max_length=1000)
    display_order: int = Field(1, ge=1, le=99)


class CaptchaRevealRequest(BaseModel):
    token: str = Field(..., min_length=10, max_length=500)
    answer: str = Field(..., min_length=1, max_length=16)


class ContactSubmission(BaseModel):
    name: str = Field(..., min_length=2, max_length=120)
    email: str = Field(..., min_length=5, max_length=255)
    phone: str = Field(..., min_length=7, max_length=24)
    subject: str = Field("", max_length=180)
    message: str = Field(..., min_length=5, max_length=2000)
    website: str = ""


def _slugify(value: str) -> str:
    clean = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    return clean or "project"


def _bool_default_true(val: Any) -> bool:
    return True if val is None else bool(val)

def _resolve_preview_mode(site_url: str, requested_mode: str) -> str:
    """When set to 'auto', checks response headers to detect X-Frame-Options / CSP frame blocks."""
    if requested_mode in ("iframe", "snapshot"):
        return requested_mode
    try:
        resp = httpx.get(
            site_url,
            follow_redirects=True,
            timeout=4.5,
            headers={"User-Agent": "Mozilla/5.0 (compatible; PortfolioPreviewCheck/1.0)"},
        )
        xfo = (resp.headers.get("x-frame-options") or "").strip().lower()
        csp = (resp.headers.get("content-security-policy") or "").strip().lower()
        if xfo in ("deny", "sameorigin") or "deny" in xfo or "sameorigin" in xfo:
            return "snapshot"
        if "frame-ancestors" in csp:
            fa_part = csp.split("frame-ancestors", 1)[1].split(";", 1)[0]
            if "*" not in fa_part and "sourjyanagori.github.io" not in fa_part:
                return "snapshot"
        if resp.status_code >= 400:
            return "snapshot"
        return "iframe"
    except Exception:
        return "snapshot"


def _normalize_profile(profile: dict[str, Any] | None) -> dict[str, Any]:
    p = dict(profile or {})
    if p.get("bg_image_url") is None:
        p["bg_image_url"] = DEFAULT_BG_IMAGE_URL
    raw_opacity = p.get("bg_opacity")
    try:
        opacity_val = int(raw_opacity) if raw_opacity is not None else DEFAULT_BG_OPACITY
    except (TypeError, ValueError):
        opacity_val = DEFAULT_BG_OPACITY
    p["bg_opacity"] = max(0, min(100, opacity_val))
    raw_pdf = str(p.pop("resume_pdf_b64", "") or "").strip()
    p["has_uploaded_resume"] = bool(raw_pdf)
    p["resume_filename"] = str(p.get("resume_filename") or "")
    p["resume_updated_at"] = str(p.get("resume_updated_at") or "")
    return p


def _notify_telegram_contact(name: str, email: str, phone: str, subject: str, message: str) -> None:
    settings = get_settings()
    if not settings.telegram_bot_token or not settings.telegram_chat_id:
        return
    text = (
        f"New Portfolio Inquiry\n"
        f"From: {name}\n"
        f"Email: {email}\n"
        f"Mobile: {phone}\n"
        f"Subject: {subject or 'General Inquiry'}\n\n"
        f"{message[:800]}"
    )
    try:
        httpx.post(
            f"https://api.telegram.org/bot{settings.telegram_bot_token}/sendMessage",
            json={"chat_id": settings.telegram_chat_id, "text": text},
            timeout=8.0,
        )
    except Exception:
        pass


def _build_public_payload() -> dict[str, Any]:
    with get_db() as db:
        profile = _normalize_profile(db.fetchone("SELECT * FROM site_profile WHERE id = 1"))
        projects = db.fetchall(
            """
            SELECT * FROM projects
            WHERE is_featured = TRUE
            ORDER BY display_order ASC, id ASC
            """
        )
        fullstack_sites = db.fetchall(
            """
            SELECT * FROM fullstack_sites
            WHERE is_active = TRUE
            ORDER BY display_order ASC, id ASC
            """
        )
        entries = db.fetchall(
            """
            SELECT * FROM skills_experience
            ORDER BY display_order ASC, id ASC
            """
        )

    boot_list = [
        line.strip()
        for line in str(profile.get("boot_lines") or "").splitlines()
        if line.strip()
    ]
    formatted_projects = []
    for p in projects:
        show_url = _bool_default_true(p.get("show_live_url"))
        formatted_projects.append(
            {
                **p,
                "is_featured": bool(p["is_featured"]),
                "show_live_url": show_url,
                "live_url": p.get("live_url", "") if show_url else "",
                "tech_list": [t.strip() for t in str(p["tech_stack"]).split(",") if t.strip()],
            }
        )

    formatted_sites = [
        {
            **s,
            "is_active": bool(s["is_active"]),
            "preview_mode": s.get("preview_mode") or "iframe",
        }
        for s in fullstack_sites
    ]

    skills = [e for e in entries if e["entry_type"] == "skill"]
    experience = [e for e in entries if e["entry_type"] == "experience"]

    public_profile = dict(profile)
    has_mobile = bool(str(public_profile.pop("mobile_number", "") or "").strip())
    has_whatsapp = bool(str(public_profile.pop("whatsapp_number", "") or "").strip())

    return {
        "profile": {
            **public_profile,
            "has_mobile": has_mobile,
            "has_whatsapp": has_whatsapp,
            "boot_lines_list": boot_list,
        },
        "projects": formatted_projects,
        "fullstack_sites": formatted_sites,
        "skills": skills,
        "experience": experience,
    }


@app.get("/")
def root_redirect():
    return RedirectResponse(url="/admin", status_code=302)


@app.get("/health")
def health_check():
    return {"status": "ok", "database_engine": get_db_engine_name()}




@app.get("/api/public/resume")
def get_public_resume(download: bool = False):
    """Serves the admin-uploaded Resume PDF directly from PostgreSQL/SQLite."""
    with get_db() as db:
        row = db.fetchone(
            "SELECT resume_pdf_b64, resume_filename FROM site_profile WHERE id = 1"
        )
    b64_data = str((row or {}).get("resume_pdf_b64") or "").strip()
    if not b64_data:
        raise HTTPException(status_code=404, detail="No resume PDF uploaded on server.")
    try:
        pdf_bytes = base64.b64decode(b64_data)
    except Exception:
        raise HTTPException(status_code=500, detail="Stored resume PDF is corrupted.")

    filename = str((row or {}).get("resume_filename") or "Sourjya_Nagori_Resume.pdf")
    safe_name = re.sub(r"[^A-Za-z0-9._-]+", "_", filename).strip("_") or "Sourjya_Nagori_Resume.pdf"
    if not safe_name.lower().endswith(".pdf"):
        safe_name += ".pdf"

    disposition = "attachment" if download else "inline"
    allowed_ancestors = " ".join(get_settings().cors_origins_list())
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'{disposition}; filename="{safe_name}"',
            "Cache-Control": "no-store",
            "Content-Security-Policy": f"frame-ancestors 'self' {allowed_ancestors}".strip(),
        },
    )


@app.get("/api/public/portfolio")
def get_public_portfolio():
    return _build_public_payload()




@app.get("/api/public/contact-captcha")
def get_contact_captcha():
    return generate_contact_captcha(get_settings().secret_key)


@app.post("/api/public/reveal-contact")
def reveal_contact_numbers(payload: CaptchaRevealRequest):
    verify_contact_captcha(payload.token, payload.answer, get_settings().secret_key)
    with get_db() as db:
        row = db.fetchone("SELECT mobile_number, whatsapp_number FROM site_profile WHERE id = 1")
    mobile = str((row or {}).get("mobile_number") or "").strip()
    whatsapp = str((row or {}).get("whatsapp_number") or "").strip()
    if not mobile and not whatsapp:
        raise HTTPException(status_code=404, detail="Direct contact numbers have not been added yet.")
    return {
        "verified": True,
        "mobile_number": mobile,
        "whatsapp_number": whatsapp,
        "whatsapp_link": format_whatsapp_link(whatsapp),
    }


@app.post("/api/public/contact", status_code=201)
def submit_contact_message(payload: ContactSubmission):
    if payload.website.strip():
        return {"received": True, "message": "Thank you for reaching out."}

    safe_name = validate_safe_text(payload.name, "name", allow_newlines=False)
    safe_email = validate_safe_text(payload.email, "email", allow_newlines=False)
    if "@" not in safe_email or "." not in safe_email.split("@")[-1]:
        raise HTTPException(status_code=422, detail="Please enter a valid email address.")
    safe_phone = validate_mobile_number(payload.phone)
    safe_subject = (
        validate_safe_text(payload.subject, "subject", allow_newlines=False)
        if payload.subject.strip()
        else ""
    )
    safe_message = validate_safe_text(payload.message, "message", allow_newlines=True)

    with get_db() as db:
        row = db.fetchone(
            """
            INSERT INTO contact_messages (name, email, phone, subject, message)
            VALUES (?, ?, ?, ?, ?)
            RETURNING id, created_at
            """,
            (safe_name, safe_email, safe_phone, safe_subject, safe_message),
        )

    _notify_telegram_contact(safe_name, safe_email, safe_phone, safe_subject, safe_message)

    return {
        "received": True,
        "id": int(row["id"]),
        "message": "Message received. I will get back to you soon.",
    }


@app.get("/admin/login", response_class=HTMLResponse)
def admin_login_page(request: Request, error: str = ""):
    return templates.TemplateResponse(
        request=request,
        name="login.html",
        context={"error": error},
    )


@app.post("/admin/login")
def admin_login_submit(
    request: Request,
    username: str = Form(...),
    password: str = Form(...),
):
    if not verify_admin_credentials(username, password):
        return templates.TemplateResponse(
            request=request,
            name="login.html",
            context={"error": "Invalid username or password."},
            status_code=401,
        )

    token = create_session_token(username.strip())
    resp = RedirectResponse(url="/admin", status_code=303)
    resp.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=token,
        httponly=True,
        samesite="lax",
        secure=get_settings().app_env == "production",
        max_age=SESSION_MAX_AGE_SECONDS,
    )
    return resp


@app.post("/admin/logout")
def admin_logout():
    resp = RedirectResponse(url="/admin/login", status_code=303)
    resp.delete_cookie(SESSION_COOKIE_NAME)
    return resp


@app.get("/admin", response_class=HTMLResponse)
def admin_dashboard_page(
    request: Request,
    portfolio_admin_session: str | None = Cookie(default=None),
):
    admin_user = read_session_token(portfolio_admin_session)
    if not admin_user:
        return RedirectResponse(url="/admin/login", status_code=302)

    return templates.TemplateResponse(
        request=request,
        name="admin.html",
        context={
            "admin_user": admin_user,
            "db_engine": get_db_engine_name(),
            "default_bg_url": DEFAULT_BG_IMAGE_URL,
        },
    )


@app.get("/api/admin/overview")
def admin_overview(_: str = Depends(require_admin_api)):
    with get_db() as db:
        profile = _normalize_profile(db.fetchone("SELECT * FROM site_profile WHERE id = 1"))
        projects = db.fetchall("SELECT * FROM projects ORDER BY display_order ASC, id ASC")
        fullstack_sites = db.fetchall("SELECT * FROM fullstack_sites ORDER BY display_order ASC, id ASC")
        entries = db.fetchall("SELECT * FROM skills_experience ORDER BY entry_type ASC, display_order ASC, id ASC")
        messages = db.fetchall("SELECT * FROM contact_messages ORDER BY created_at DESC, id DESC LIMIT 100")

    return {
        "profile": profile,
        "projects": [
            {
                **p,
                "is_featured": bool(p["is_featured"]),
                "show_live_url": _bool_default_true(p.get("show_live_url")),
            }
            for p in projects
        ],
        "fullstack_sites": [
            {
                **s,
                "is_active": bool(s["is_active"]),
                "preview_mode": s.get("preview_mode") or "iframe",
            }
            for s in fullstack_sites
        ],
        "entries": entries,
        "messages": [{**m, "is_read": bool(m["is_read"])} for m in messages],
    }


@app.post("/api/admin/seed-defaults")
def admin_sync_defaults(_: str = Depends(require_admin_api)):
    return sync_default_catalog()




@app.post("/api/admin/resume")
async def admin_upload_resume(
    file: UploadFile = File(...),
    _: str = Depends(require_admin_api),
):
    """Validates and stores a Resume PDF (max 5 MB) in the database so it survives restarts."""
    orig_name = (file.filename or "Sourjya_Nagori_Resume.pdf").strip()
    if not orig_name.lower().endswith(".pdf") and file.content_type != "application/pdf":
        raise HTTPException(status_code=422, detail="Only PDF files (.pdf) are allowed.")

    raw = await file.read()
    if not raw:
        raise HTTPException(status_code=422, detail="Uploaded PDF file is empty.")
    if len(raw) > 5 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="Resume PDF must be 5 MB or smaller.")
    if not raw.startswith(b"%PDF-"):
        raise HTTPException(status_code=422, detail="Invalid file content: not a valid PDF document.")

    safe_name = re.sub(r"[^A-Za-z0-9._-]+", "_", orig_name).strip("_") or "Sourjya_Nagori_Resume.pdf"
    if not safe_name.lower().endswith(".pdf"):
        safe_name += ".pdf"

    b64_str = base64.b64encode(raw).decode("ascii")
    ts = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")

    with get_db() as db:
        db.execute(
            """
            UPDATE site_profile
            SET resume_pdf_b64 = ?,
                resume_filename = ?,
                resume_updated_at = ?,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = 1
            """,
            (b64_str, safe_name, ts),
        )

    return {
        "uploaded": True,
        "filename": safe_name,
        "size_kb": round(len(raw) / 1024, 1),
        "resume_updated_at": ts,
    }


@app.delete("/api/admin/resume")
def admin_delete_resume(_: str = Depends(require_admin_api)):
    with get_db() as db:
        db.execute(
            """
            UPDATE site_profile
            SET resume_pdf_b64 = '',
                resume_filename = '',
                resume_updated_at = '',
                updated_at = CURRENT_TIMESTAMP
            WHERE id = 1
            """
        )
    return {"deleted": True}


@app.put("/api/admin/profile")
def admin_update_profile(payload: ProfileUpdate, _: str = Depends(require_admin_api)):
    clean_avatar = validate_avatar_url(payload.avatar_url)
    clean_bg = validate_bg_image_url(payload.bg_image_url)
    clean_mobile = validate_optional_phone(payload.mobile_number, "Mobile number")
    clean_whatsapp = validate_optional_phone(payload.whatsapp_number, "WhatsApp number")
    with get_db() as db:
        db.execute(
            """
            UPDATE site_profile
            SET full_name = ?,
                role_title = ?,
                location = ?,
                availability_badge = ?,
                bio = ?,
                email = ?,
                mobile_number = ?,
                whatsapp_number = ?,
                github_url = ?,
                linkedin_url = ?,
                resume_url = ?,
                avatar_url = ?,
                bg_image_url = ?,
                bg_opacity = ?,
                boot_lines = ?,
                default_theme = ?,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = 1
            """,
            (
                payload.full_name.strip(),
                payload.role_title.strip(),
                payload.location.strip(),
                payload.availability_badge.strip(),
                payload.bio.strip(),
                payload.email.strip(),
                clean_mobile,
                clean_whatsapp,
                payload.github_url.strip(),
                payload.linkedin_url.strip(),
                payload.resume_url.strip(),
                clean_avatar,
                clean_bg,
                payload.bg_opacity,
                payload.boot_lines.strip(),
                payload.default_theme,
            ),
        )
    return {"saved": True}


@app.post("/api/admin/projects", status_code=201)
def admin_create_project(payload: ProjectPayload, _: str = Depends(require_admin_api)):
    slug = _slugify(payload.slug or payload.title)
    with get_db() as db:
        exists = db.fetchone("SELECT id FROM projects WHERE slug = ?", (slug,))
        if exists:
            raise HTTPException(status_code=409, detail=f"Project slug '{slug}' already exists.")
        row = db.fetchone(
            """
            INSERT INTO projects (
                title, slug, summary, architecture_note, tech_stack,
                github_url, live_url, show_live_url, display_order, is_featured
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            RETURNING *
            """,
            (
                payload.title.strip(),
                slug,
                payload.summary.strip(),
                payload.architecture_note.strip(),
                payload.tech_stack.strip(),
                payload.github_url.strip(),
                payload.live_url.strip(),
                payload.show_live_url,
                payload.display_order,
                payload.is_featured,
            ),
        )
    return row


@app.put("/api/admin/projects/{project_id}")
def admin_update_project(
    project_id: int,
    payload: ProjectPayload,
    _: str = Depends(require_admin_api),
):
    slug = _slugify(payload.slug or payload.title)
    with get_db() as db:
        existing = db.fetchone("SELECT id FROM projects WHERE id = ?", (project_id,))
        if not existing:
            raise HTTPException(status_code=404, detail="Project not found")
        db.execute(
            """
            UPDATE projects
            SET title = ?, slug = ?, summary = ?, architecture_note = ?,
                tech_stack = ?, github_url = ?, live_url = ?, show_live_url = ?,
                display_order = ?, is_featured = ?
            WHERE id = ?
            """,
            (
                payload.title.strip(),
                slug,
                payload.summary.strip(),
                payload.architecture_note.strip(),
                payload.tech_stack.strip(),
                payload.github_url.strip(),
                payload.live_url.strip(),
                payload.show_live_url,
                payload.display_order,
                payload.is_featured,
                project_id,
            ),
        )
    return {"saved": True, "id": project_id}


@app.patch("/api/admin/projects/{project_id}/toggle-url")
def admin_toggle_project_url(project_id: int, _: str = Depends(require_admin_api)):
    with get_db() as db:
        existing = db.fetchone("SELECT id, show_live_url FROM projects WHERE id = ?", (project_id,))
        if not existing:
            raise HTTPException(status_code=404, detail="Project not found")
        new_state = not _bool_default_true(existing.get("show_live_url"))
        db.execute("UPDATE projects SET show_live_url = ? WHERE id = ?", (new_state, project_id))
    return {"id": project_id, "show_live_url": new_state}


@app.delete("/api/admin/projects/{project_id}")
def admin_delete_project(project_id: int, _: str = Depends(require_admin_api)):
    with get_db() as db:
        existing = db.fetchone("SELECT id FROM projects WHERE id = ?", (project_id,))
        if not existing:
            raise HTTPException(status_code=404, detail="Project not found")
        db.execute("DELETE FROM projects WHERE id = ?", (project_id,))
    return {"deleted": True, "id": project_id}


@app.post("/api/admin/fullstack-sites", status_code=201)
def admin_create_fullstack_site(
    payload: FullstackSitePayload,
    _: str = Depends(require_admin_api),
):
    clean_url, host_label = validate_website_url(payload.site_url)
    title = payload.title.strip() or host_label
    with get_db() as db:
        row = db.fetchone(
            """
            INSERT INTO fullstack_sites (
                title, site_url, subtitle, preview_mode, display_order, is_active
            )
            VALUES (?, ?, ?, ?, ?, ?)
            RETURNING *
            """,
            (
                title,
                clean_url,
                payload.subtitle.strip(),
                _resolve_preview_mode(clean_url, payload.preview_mode),
                payload.display_order,
                payload.is_active,
            ),
        )
    return {**row, "is_active": bool(row["is_active"])}


@app.put("/api/admin/fullstack-sites/{site_id}")
def admin_update_fullstack_site(
    site_id: int,
    payload: FullstackSitePayload,
    _: str = Depends(require_admin_api),
):
    clean_url, host_label = validate_website_url(payload.site_url)
    title = payload.title.strip() or host_label
    with get_db() as db:
        existing = db.fetchone("SELECT id FROM fullstack_sites WHERE id = ?", (site_id,))
        if not existing:
            raise HTTPException(status_code=404, detail="Website entry not found")
        db.execute(
            """
            UPDATE fullstack_sites
            SET title = ?, site_url = ?, subtitle = ?, preview_mode = ?,
                display_order = ?, is_active = ?
            WHERE id = ?
            """,
            (
                title,
                clean_url,
                payload.subtitle.strip(),
                _resolve_preview_mode(clean_url, payload.preview_mode),
                payload.display_order,
                payload.is_active,
                site_id,
            ),
        )
    return {"saved": True, "id": site_id}


@app.patch("/api/admin/fullstack-sites/{site_id}/toggle")
def admin_toggle_fullstack_site(site_id: int, _: str = Depends(require_admin_api)):
    with get_db() as db:
        existing = db.fetchone("SELECT id, is_active FROM fullstack_sites WHERE id = ?", (site_id,))
        if not existing:
            raise HTTPException(status_code=404, detail="Website entry not found")
        new_state = not bool(existing["is_active"])
        db.execute("UPDATE fullstack_sites SET is_active = ? WHERE id = ?", (new_state, site_id))
    return {"id": site_id, "is_active": new_state}



@app.patch("/api/admin/fullstack-sites/{site_id}/toggle-mode")
def admin_toggle_fullstack_mode(site_id: int, _: str = Depends(require_admin_api)):
    with get_db() as db:
        existing = db.fetchone("SELECT id, preview_mode FROM fullstack_sites WHERE id = ?", (site_id,))
        if not existing:
            raise HTTPException(status_code=404, detail="Website entry not found")
        current = existing.get("preview_mode") or "iframe"
        new_mode = "snapshot" if current == "iframe" else "iframe"
        db.execute("UPDATE fullstack_sites SET preview_mode = ? WHERE id = ?", (new_mode, site_id))
    return {"id": site_id, "preview_mode": new_mode}

@app.delete("/api/admin/fullstack-sites/{site_id}")
def admin_delete_fullstack_site(site_id: int, _: str = Depends(require_admin_api)):
    with get_db() as db:
        existing = db.fetchone("SELECT id FROM fullstack_sites WHERE id = ?", (site_id,))
        if not existing:
            raise HTTPException(status_code=404, detail="Website entry not found")
        db.execute("DELETE FROM fullstack_sites WHERE id = ?", (site_id,))
    return {"deleted": True, "id": site_id}


@app.post("/api/admin/entries", status_code=201)
def admin_create_entry(
    payload: SkillExperiencePayload,
    _: str = Depends(require_admin_api),
):
    with get_db() as db:
        row = db.fetchone(
            """
            INSERT INTO skills_experience (
                entry_type, category, title, subtitle, timeframe, description, display_order
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
            RETURNING *
            """,
            (
                payload.entry_type,
                payload.category.strip(),
                payload.title.strip(),
                payload.subtitle.strip(),
                payload.timeframe.strip(),
                payload.description.strip(),
                payload.display_order,
            ),
        )
    return row


@app.delete("/api/admin/entries/{entry_id}")
def admin_delete_entry(entry_id: int, _: str = Depends(require_admin_api)):
    with get_db() as db:
        existing = db.fetchone("SELECT id FROM skills_experience WHERE id = ?", (entry_id,))
        if not existing:
            raise HTTPException(status_code=404, detail="Entry not found")
        db.execute("DELETE FROM skills_experience WHERE id = ?", (entry_id,))
    return {"deleted": True, "id": entry_id}


@app.patch("/api/admin/messages/{msg_id}/read")
def admin_mark_message_read(msg_id: int, _: str = Depends(require_admin_api)):
    with get_db() as db:
        existing = db.fetchone("SELECT id FROM contact_messages WHERE id = ?", (msg_id,))
        if not existing:
            raise HTTPException(status_code=404, detail="Message not found")
        db.execute("UPDATE contact_messages SET is_read = TRUE WHERE id = ?", (msg_id,))
    return {"id": msg_id, "is_read": True}


@app.delete("/api/admin/messages/{msg_id}")
def admin_delete_message(msg_id: int, _: str = Depends(require_admin_api)):
    with get_db() as db:
        existing = db.fetchone("SELECT id FROM contact_messages WHERE id = ?", (msg_id,))
        if not existing:
            raise HTTPException(status_code=404, detail="Message not found")
        db.execute("DELETE FROM contact_messages WHERE id = ?", (msg_id,))
    return {"deleted": True, "id": msg_id}


@app.get("/api/admin/snapshot")
def admin_download_snapshot(_: str = Depends(require_admin_api)):
    data = _build_public_payload()
    return Response(
        content=json.dumps(data, indent=2, default=str),
        media_type="application/json",
        headers={"Content-Disposition": 'attachment; filename="portfolio-fallback.json"'},
    )