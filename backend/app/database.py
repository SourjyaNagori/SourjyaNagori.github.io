from contextlib import contextmanager
import sqlite3
from typing import Any, Iterator

from app.config import get_settings

DEFAULT_BG_IMAGE_URL = (
    "https://images.stockcake.com/public/3/e/6/"
    "3e620922-bc4d-4e6a-8c59-1c97fee798f2/dark-theme-coding-stockcake.jpg"
)
DEFAULT_BG_OPACITY = 45

DEFAULT_PROJECTS = [
    (
        "SubRadar Alerts",
        "subradar-alerts",
        "Self-hosted OTT, utility, and UPI AutoPay subscription tracker with automated 10-day advance Email and Telegram renewal alerts.",
        "Dual SQLite/PostgreSQL adapter, composite unique idempotency keys on alert_logs, and zero-cost daily scheduling via GitHub Actions cron + Render Docker.",
        "Python, FastAPI, PostgreSQL, SQLite, Docker, GitHub Actions",
        "",
        "",
        True,
        1,
        True,
    ),
    (
        "TradeNXT Market Intelligence Suite",
        "tradenxt-platform",
        "Automated market intelligence and subscription web platform featuring live NSE F&O sectoral heatmaps, Camarilla R4 scanners, Razorpay payments, and webhook execution bridges.",
        "Core PHP and MySQL architecture with role-based admin controls, AJAX analytics, automated 30-day membership expiration crons, and Telegram integration.",
        "Core PHP, MySQL, Python, Razorpay, Webhooks, Linux",
        "",
        "https://tradenxt.blissenterprise.in",
        True,
        2,
        True,
    ),
    (
        "University Admission & Exam Portals",
        "university-exam-portals",
        "Production multi-course student admission, online fee payment, examination form-fillup, script tracking, and automated provisional certificate systems for public universities.",
        "Core PHP and raw SQL tuned for high-concurrency deadline traffic, webhook-safe payment reconciliation, and TCPDF/FPDF captcha-verified certificate workflows.",
        "Core PHP, MySQL, TCPDF/FPDF, Payment & SMS Gateways, Linux",
        "",
        "",
        True,
        3,
        True,
    ),
    (
        "JournalIt — Trading Analytics & P&L Journal",
        "journalit-analytics",
        "Web-based trade journaling and performance analytics platform tracking cumulative equity curves, win/loss distribution, and execution discipline metrics.",
        "Fast relational query layer for multi-account P&L aggregation, lightweight interactive charts, and clean session management hosted on Linux/Cloudflare.",
        "PHP, MySQL, JavaScript, Chart Analytics, Cloudflare",
        "",
        "https://journalit.blissenterprise.in",
        True,
        4,
        True,
    ),
    (
        "LotCalc — Multi-Asset Risk & Position Calculator",
        "lotcalc-risk-engine",
        "Responsive Forex and CFD position sizing and risk-management web app built for instant trade sizing before order execution.",
        "Python backend served via Gunicorn behind Apache and Cloudflare with zero-latency deterministic risk calculations across currency pairs and indices.",
        "Python, Gunicorn, Apache, JavaScript, Cloudflare",
        "",
        "https://lotcalc.blissenterprise.in",
        True,
        5,
        True,
    ),
    (
        "Real-Time Options GEX & Order Flow Pipeline",
        "realtime-gex-pipeline",
        "Automated Python WebSocket ingestion pipeline computing live Gamma Exposure (GEX) regimes, Call/Put walls, and Zero Gamma levels for intraday charting.",
        "Event-driven DXLink/API WebSocket consumer, low-latency state calculations, and containerized 24/7 Docker + Linux infrastructure.",
        "Python, WebSockets, REST APIs, Docker, Linux",
        "",
        "",
        True,
        6,
        True,
    ),
]

DEFAULT_ENTRIES = [
    ("skill", "Backend", "Python & FastAPI", "REST APIs, WebSockets, async workers, Pytest, Gunicorn", "", "", 1),
    ("skill", "Backend", "Core PHP (7.4 / 8.x)", "Production portals, Razorpay/Cashfree & SMS gateways, TCPDF/FPDF", "", "", 2),
    ("skill", "Database", "MySQL & PostgreSQL", "Raw SQL optimization, schema design, indexing, migrations, SQLite", "", "", 3),
    ("skill", "Infra & DevOps", "Linux, Docker & Networking", "Ubuntu/CloudLinux, Nginx, Apache, Cloudflare, CCNA certified", "", "", 4),
    (
        "experience",
        "Experience",
        "Full-Stack & Algorithmic Systems Developer",
        "Independent / Bliss Enterprise & SK Infotech",
        "Present",
        "Architecting and operating self-hosted Python/PHP web platforms (TradeNXT, JournalIt, LotCalc), automated market-data WebSocket pipelines, and Dockerized Linux servers.",
        1,
    ),
    (
        "experience",
        "Experience",
        "Senior PHP Developer",
        "University & Academic Examination Platforms",
        "Prior",
        "Built multi-course online admission systems, examination form-fillup and script management portals, payment/SMS gateway integrations, and automated certificate verification workflows.",
        2,
    ),
    (
        "experience",
        "Experience",
        "Project Assistant — Examination & Server Ops",
        "University IT & Examination Operations",
        "Earlier",
        "Managed end-to-end university examination processing, Linux/Windows server administration, network troubleshooting, and statistical reporting using Visual FoxPro 9.0 and Visual Basic.",
        3,
    ),
    (
        "experience",
        "Experience",
        "Web Development & Operations Intern",
        "Academic Web & Assessment Operations",
        "Earlier",
        "Maintained institutional websites, supported confidential question paper printing workflows, and handled high-accuracy OMR examination evaluation operations.",
        4,
    ),
]


class DBConnection:
    """Thin dual-mode wrapper: local SQLite and production PostgreSQL."""

    def __init__(self, raw_conn: Any, is_postgres: bool) -> None:
        self._conn = raw_conn
        self.is_postgres = is_postgres

    def _adapt_sql(self, sql: str) -> str:
        return sql.replace("?", "%s") if self.is_postgres else sql

    def execute(self, sql: str, params: tuple[Any, ...] = ()) -> Any:
        cur = self._conn.cursor()
        cur.execute(self._adapt_sql(sql), params)
        return cur

    def fetchone(self, sql: str, params: tuple[Any, ...] = ()) -> dict[str, Any] | None:
        cur = self.execute(sql, params)
        row = cur.fetchone()
        cur.close()
        return dict(row) if row is not None else None

    def fetchall(self, sql: str, params: tuple[Any, ...] = ()) -> list[dict[str, Any]]:
        cur = self.execute(sql, params)
        rows = cur.fetchall()
        cur.close()
        return [dict(r) for r in rows]

    def commit(self) -> None:
        self._conn.commit()

    def close(self) -> None:
        self._conn.close()


def get_db_engine_name(database_url: str | None = None) -> str:
    url = database_url if database_url is not None else get_settings().database_url
    return "postgresql" if url.startswith(("postgres://", "postgresql://")) else "sqlite"


@contextmanager
def get_db(
    database_url: str | None = None,
    sqlite_path: str | None = None,
) -> Iterator[DBConnection]:
    settings = get_settings()
    url = database_url if database_url is not None else settings.database_url
    is_pg = url.startswith(("postgres://", "postgresql://"))

    if is_pg:
        import psycopg
        from psycopg.rows import dict_row

        raw = psycopg.connect(url, row_factory=dict_row)
    else:
        path = sqlite_path if sqlite_path is not None else settings.sqlite_path
        raw = sqlite3.connect(path, check_same_thread=False)
        raw.row_factory = sqlite3.Row
        raw.execute("PRAGMA foreign_keys = ON;")

    db = DBConnection(raw, is_postgres=is_pg)
    try:
        yield db
        db.commit()
    finally:
        db.close()


def _ensure_column(db: DBConnection, table: str, column: str, col_def: str) -> None:
    if db.is_postgres:
        db.execute(f"ALTER TABLE {table} ADD COLUMN IF NOT EXISTS {column} {col_def}")
    else:
        cols = db.fetchall(f"PRAGMA table_info({table})")
        existing = {c["name"] for c in cols}
        if column not in existing:
            db.execute(f"ALTER TABLE {table} ADD COLUMN {column} {col_def}")


def init_db(
    database_url: str | None = None,
    sqlite_path: str | None = None,
) -> None:
    with get_db(database_url=database_url, sqlite_path=sqlite_path) as db:
        id_col = "SERIAL PRIMARY KEY" if db.is_postgres else "INTEGER PRIMARY KEY AUTOINCREMENT"
        statements = [
            f"""
            CREATE TABLE IF NOT EXISTS site_profile (
                id                  INTEGER PRIMARY KEY,
                full_name           VARCHAR(120) NOT NULL,
                role_title          VARCHAR(160) NOT NULL,
                location            VARCHAR(120) NOT NULL,
                availability_badge  VARCHAR(140) NOT NULL,
                bio                 TEXT NOT NULL,
                email               VARCHAR(255) NOT NULL,
                mobile_number       VARCHAR(32) DEFAULT '',
                whatsapp_number     VARCHAR(32) DEFAULT '',
                github_url          VARCHAR(255) NOT NULL,
                linkedin_url        VARCHAR(255) DEFAULT '',
                resume_url          VARCHAR(255) DEFAULT '',
                resume_pdf_b64      TEXT DEFAULT '',
                resume_filename     VARCHAR(255) DEFAULT '',
                resume_updated_at   VARCHAR(64) DEFAULT '',
                avatar_url          TEXT DEFAULT '',
                bg_image_url        TEXT DEFAULT '{DEFAULT_BG_IMAGE_URL}',
                bg_opacity          INTEGER DEFAULT {DEFAULT_BG_OPACITY},
                boot_lines          TEXT NOT NULL,
                default_theme       VARCHAR(16) DEFAULT 'dark',
                updated_at          TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """,
            f"""
            CREATE TABLE IF NOT EXISTS projects (
                id                  {id_col},
                title               VARCHAR(140) NOT NULL,
                slug                VARCHAR(140) UNIQUE NOT NULL,
                summary             TEXT NOT NULL,
                architecture_note   TEXT DEFAULT '',
                tech_stack          VARCHAR(255) NOT NULL,
                github_url          VARCHAR(255) DEFAULT '',
                live_url            VARCHAR(255) DEFAULT '',
                show_live_url       BOOLEAN DEFAULT TRUE,
                display_order       INTEGER DEFAULT 1,
                is_featured         BOOLEAN DEFAULT TRUE,
                created_at          TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """,
            f"""
            CREATE TABLE IF NOT EXISTS fullstack_sites (
                id                  {id_col},
                title               VARCHAR(140) DEFAULT '',
                site_url            VARCHAR(500) NOT NULL,
                subtitle            VARCHAR(200) DEFAULT '',
                preview_mode        VARCHAR(16) DEFAULT 'iframe',
                display_order       INTEGER DEFAULT 1,
                is_active           BOOLEAN DEFAULT TRUE,
                created_at          TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """,
            f"""
            CREATE TABLE IF NOT EXISTS skills_experience (
                id                  {id_col},
                entry_type          VARCHAR(24) NOT NULL,
                category            VARCHAR(60) NOT NULL,
                title               VARCHAR(140) NOT NULL,
                subtitle            VARCHAR(160) DEFAULT '',
                timeframe           VARCHAR(60) DEFAULT '',
                description         TEXT DEFAULT '',
                display_order       INTEGER DEFAULT 1
            )
            """,
            f"""
            CREATE TABLE IF NOT EXISTS contact_messages (
                id                  {id_col},
                name                VARCHAR(120) NOT NULL,
                email               VARCHAR(255) NOT NULL,
                phone               VARCHAR(32) DEFAULT '',
                subject             VARCHAR(180) DEFAULT '',
                message             TEXT NOT NULL,
                is_read             BOOLEAN DEFAULT FALSE,
                created_at          TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """,
        ]
        for stmt in statements:
            db.execute(stmt)

        _ensure_column(db, "site_profile", "avatar_url", "TEXT DEFAULT ''")
        _ensure_column(db, "site_profile", "resume_pdf_b64", "TEXT DEFAULT ''")
        _ensure_column(db, "site_profile", "resume_filename", "VARCHAR(255) DEFAULT ''")
        _ensure_column(db, "site_profile", "resume_updated_at", "VARCHAR(64) DEFAULT ''")
        _ensure_column(db, "site_profile", "mobile_number", "VARCHAR(32) DEFAULT ''")
        _ensure_column(db, "site_profile", "whatsapp_number", "VARCHAR(32) DEFAULT ''")
        _ensure_column(db, "site_profile", "bg_image_url", f"TEXT DEFAULT '{DEFAULT_BG_IMAGE_URL}'")
        _ensure_column(db, "site_profile", "bg_opacity", f"INTEGER DEFAULT {DEFAULT_BG_OPACITY}")
        _ensure_column(db, "contact_messages", "phone", "VARCHAR(32) DEFAULT ''")
        _ensure_column(db, "projects", "show_live_url", "BOOLEAN DEFAULT TRUE")


def sync_default_catalog(
    database_url: str | None = None,
    sqlite_path: str | None = None,
) -> dict[str, int]:
    added_projects = 0
    added_entries = 0
    with get_db(database_url=database_url, sqlite_path=sqlite_path) as db:
        for p in DEFAULT_PROJECTS:
            exists = db.fetchone("SELECT id FROM projects WHERE slug = ?", (p[1],))
            if not exists:
                db.execute(
                    """
                    INSERT INTO projects (
                        title, slug, summary, architecture_note, tech_stack,
                        github_url, live_url, show_live_url, display_order, is_featured
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    p,
                )
                added_projects += 1

        for e in DEFAULT_ENTRIES:
            exists = db.fetchone(
                "SELECT id FROM skills_experience WHERE entry_type = ? AND title = ?",
                (e[0], e[2]),
            )
            if not exists:
                db.execute(
                    """
                    INSERT INTO skills_experience (
                        entry_type, category, title, subtitle, timeframe, description, display_order
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    e,
                )
                added_entries += 1

    return {"added_projects": added_projects, "added_entries": added_entries}


def seed_initial_content(
    database_url: str | None = None,
    sqlite_path: str | None = None,
) -> None:
    with get_db(database_url=database_url, sqlite_path=sqlite_path) as db:
        existing = db.fetchone("SELECT id FROM site_profile WHERE id = 1")
        if existing:
            return

        default_boot = "\n".join(
            [
                "booting sourjya.dev kernel v1.0 ...",
                "mounting backend services [python, php, sql, docker] ... OK",
                "verifying api endpoints & live telemetry ... 200 OK",
                "session ready. type 'help' in hero shell or scroll to explore.",
            ]
        )

        db.execute(
            """
            INSERT INTO site_profile (
                id, full_name, role_title, location, availability_badge,
                bio, email, github_url, linkedin_url, resume_url, avatar_url,
                bg_image_url, bg_opacity, boot_lines, default_theme
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                1,
                "Sourjya Nagori",
                "Backend & Systems Developer",
                "Kolkata, India (Remote-Ready)",
                "Open to Remote Backend & Full-Stack Roles",
                (
                    "Backend engineer focused on pragmatic, self-hosted web systems, "
                    "clean SQL data modeling, REST APIs, and automated workflows. "
                    "I build reliable software in Python (FastAPI) and Core PHP that "
                    "solves everyday operational friction without bloated infrastructure."
                ),
                "contact@sourjyanagori.dev",
                "https://github.com/SourjyaNagori",
                "",
                "",
                "",
                DEFAULT_BG_IMAGE_URL,
                DEFAULT_BG_OPACITY,
                default_boot,
                "dark",
            ),
        )

    sync_default_catalog(database_url=database_url, sqlite_path=sqlite_path)