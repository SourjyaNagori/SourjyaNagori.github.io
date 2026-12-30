from contextlib import contextmanager
import sqlite3
from typing import Any, Iterator

from app.config import get_settings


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


def init_db(
    database_url: str | None = None,
    sqlite_path: str | None = None,
) -> None:
    with get_db(database_url=database_url, sqlite_path=sqlite_path) as db:
        id_col = "SERIAL PRIMARY KEY" if db.is_postgres else "INTEGER PRIMARY KEY AUTOINCREMENT"
        statements = [
            """
            CREATE TABLE IF NOT EXISTS site_profile (
                id                  INTEGER PRIMARY KEY,
                full_name           VARCHAR(120) NOT NULL,
                role_title          VARCHAR(160) NOT NULL,
                location            VARCHAR(120) NOT NULL,
                availability_badge  VARCHAR(140) NOT NULL,
                bio                 TEXT NOT NULL,
                email               VARCHAR(255) NOT NULL,
                github_url          VARCHAR(255) NOT NULL,
                linkedin_url        VARCHAR(255) DEFAULT '',
                resume_url          VARCHAR(255) DEFAULT '',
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
                display_order       INTEGER DEFAULT 1,
                is_featured         BOOLEAN DEFAULT TRUE,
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
                subject             VARCHAR(180) DEFAULT '',
                message             TEXT NOT NULL,
                is_read             BOOLEAN DEFAULT FALSE,
                created_at          TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """,
        ]
        for stmt in statements:
            db.execute(stmt)


def seed_initial_content(
    database_url: str | None = None,
    sqlite_path: str | None = None,
) -> None:
    """Seeds default portfolio content once; editable anytime from /admin."""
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
                bio, email, github_url, linkedin_url, resume_url,
                boot_lines, default_theme
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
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
                default_boot,
                "dark",
            ),
        )

        seed_projects = [
            (
                "SubRadar Alerts",
                "subradar-alerts",
                "Self-hosted OTT, utility, and UPI AutoPay subscription tracker with automated 10-day advance Email and Telegram renewal alerts.",
                "Dual SQLite/PostgreSQL adapter, composite unique idempotency keys on alert_logs, and zero-cost daily scheduling via GitHub Actions cron + Render Docker.",
                "Python, FastAPI, PostgreSQL, SQLite, Docker, GitHub Actions",
                "https://github.com/SourjyaNagori/subradar-alerts",
                "",
                1,
                True,
            ),
            (
                "University Admission & Exam Portals",
                "university-exam-portals",
                "Production multi-course student admission, online fee payment, examination form-fillup, and dynamic certificate generation systems serving public universities.",
                "Core PHP and raw SQL tuned for high-concurrency deadline traffic, webhook-safe payment reconciliation, and automated PDF/captcha verification workflows.",
                "Core PHP, MySQL, Linux, Nginx/Apache, Payment & SMS Gateways",
                "https://github.com/SourjyaNagori",
                "",
                2,
                True,
            ),
            (
                "Automated Market Data & Execution Pipelines",
                "market-data-pipelines",
                "Real-time WebSocket options/futures data ingestion pipelines, webhook execution listeners, and self-hosted analytics dashboards.",
                "Event-driven Python workers streaming live feeds, containerized Linux/Docker deployment behind Cloudflare, and deterministic validation checks.",
                "Python, WebSockets, REST APIs, Docker, Linux, Cloudflare",
                "https://github.com/SourjyaNagori",
                "",
                3,
                True,
            ),
        ]
        for p in seed_projects:
            db.execute(
                """
                INSERT INTO projects (
                    title, slug, summary, architecture_note, tech_stack,
                    github_url, live_url, display_order, is_featured
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                p,
            )

        seed_entries = [
            ("skill", "Backend", "Python & FastAPI", "REST APIs, async workers, Pytest, Pydantic", "", "", 1),
            ("skill", "Backend", "Core PHP (7.4 / 8.x)", "Production web apps, payment & SMS gateways, PDF engines", "", "", 2),
            ("skill", "Database", "MySQL & PostgreSQL", "Raw SQL, schema design, indexing, migrations, SQLite", "", "", 3),
            ("skill", "Infra & DevOps", "Linux, Docker & Networking", "Ubuntu/CloudLinux, Nginx, Apache, Cloudflare, CCNA certified", "", "", 4),
            (
                "experience",
                "Experience",
                "Independent Systems & Automation Developer",
                "Web Platforms & Algorithmic Tools",
                "Present",
                "Designing and deploying self-hosted Python/PHP web apps, real-time API pipelines, and cloud infrastructure.",
                1,
            ),
            (
                "experience",
                "Experience",
                "Senior PHP Developer",
                "University & Enterprise Web Portals",
                "Prior",
                "Built and maintained admission, examination, and automated result/certificate portals with payment and SMS gateway integrations.",
                2,
            ),
        ]
        for e in seed_entries:
            db.execute(
                """
                INSERT INTO skills_experience (
                    entry_type, category, title, subtitle, timeframe, description, display_order
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                e,
            )