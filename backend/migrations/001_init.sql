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
    bg_image_url        TEXT DEFAULT 'https://images.stockcake.com/public/3/e/6/3e620922-bc4d-4e6a-8c59-1c97fee798f2/dark-theme-coding-stockcake.jpg',
    bg_opacity          INTEGER DEFAULT 45,
    boot_lines          TEXT NOT NULL,
    default_theme       VARCHAR(16) DEFAULT 'dark',
    updated_at          TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS projects (
    id                  SERIAL PRIMARY KEY,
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
);

CREATE TABLE IF NOT EXISTS fullstack_sites (
    id                  SERIAL PRIMARY KEY,
    title               VARCHAR(140) DEFAULT '',
    site_url            VARCHAR(500) NOT NULL,
    subtitle            VARCHAR(200) DEFAULT '',
    preview_mode        VARCHAR(16) DEFAULT 'iframe',
    display_order       INTEGER DEFAULT 1,
    is_active           BOOLEAN DEFAULT TRUE,
    created_at          TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS skills_experience (
    id                  SERIAL PRIMARY KEY,
    entry_type          VARCHAR(24) NOT NULL,
    category            VARCHAR(60) NOT NULL,
    title               VARCHAR(140) NOT NULL,
    subtitle            VARCHAR(160) DEFAULT '',
    timeframe           VARCHAR(60) DEFAULT '',
    description         TEXT DEFAULT '',
    display_order       INTEGER DEFAULT 1
);

CREATE TABLE IF NOT EXISTS contact_messages (
    id                  SERIAL PRIMARY KEY,
    name                VARCHAR(120) NOT NULL,
    email               VARCHAR(255) NOT NULL,
    phone               VARCHAR(32) DEFAULT '',
    subject             VARCHAR(180) DEFAULT '',
    message             TEXT NOT NULL,
    is_read             BOOLEAN DEFAULT FALSE,
    created_at          TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);