# Sourjya Nagori — Developer Portfolio & CMS

Live site: **[https://sourjyanagori.github.io](https://sourjyanagori.github.io)**

A fast, zero-framework backend developer portfolio paired with a self-hosted **FastAPI + PostgreSQL/SQLite Admin Panel** to manage profile content, featured projects, skills, resume links, and recruiter contact inquiries without paying for hosting or a commercial CMS.

---

## Architecture Highlights

- **Instant First Paint (under 30 KB frontend):** Pure HTML, CSS, and vanilla JavaScript with zero 3D WebGL or framework bloat—featuring a lightweight skippable terminal boot intro, an interactive hero CLI shell (`whoami`, `projects`, `skills`, `resume`, `theme`), Light/Dark mode, and a lazy-loaded in-browser Resume PDF preview + download modal.
- **Stale-While-Revalidate Sync:** GitHub Pages renders immediately from `frontend/portfolio-fallback.json` and silently refreshes live changes from the FastAPI backend (`/api/public/portfolio`), so free-tier cold starts never leave a visitor waiting on a blank page.
- **Custom Admin CMS (`/admin`):** Cookie-authenticated dashboard built with FastAPI and Jinja2 to update profile details, boot lines, projects, skills/experience, export a fresh static fallback snapshot, and read incoming recruiter messages stored in PostgreSQL/SQLite (with optional instant Telegram notifications and honeypot spam protection).

---

## Run Locally

### 1. Start the Backend & Admin Panel (Port 7004)
bash
cd backend
python -m venv .venv

Windows PowerShell:
..venv\Scripts\Activate.ps1

macOS / Linux:
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload --port 7004



Admin dashboard: `http://127.0.0.1:7004/admin` (credentials in `backend/.env`).

### 2. Serve the Frontend (Port 5500)
bash
python -m http.server 5500 --directory frontend



Open `http://127.0.0.1:5500` in your browser.

### 3. Run Backend Tests
bash
cd backend
pytest -v


