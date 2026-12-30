(function () {
  "use strict";

  const API_BASE = ((window.PORTFOLIO_CONFIG && window.PORTFOLIO_CONFIG.API_BASE_URL) || "").replace(/\/$/, "");
  const DEFAULT_RESUME_URL = "./assets/Sourjya_Nagori_Resume.pdf";
  const DEFAULT_BG_URL = "https://images.stockcake.com/public/3/e/6/3e620922-bc4d-4e6a-8c59-1c97fee798f2/dark-theme-coding-stockcake.jpg";
  const CLIENT_UNSAFE_RE = /(<|>|#!\/|\$\([^)]+\)|`[^`]+`|&&|\|\||;\s*(rm|sh|bash|wget|curl|chmod)\b|\/bin\/(ba)?sh|powershell|cmd\.exe|javascript:|eval\s*\(|exec\s*\(|union\s+select|drop\s+table)/i;

  /* ---------- CASUAL VIEW-SOURCE & CONTEXT-MENU DETERRENT ---------- */
  document.addEventListener("contextmenu", (e) => {
    const tag = (e.target && e.target.tagName) ? e.target.tagName.toLowerCase() : "";
    if (tag !== "input" && tag !== "textarea") {
      e.preventDefault();
    }
  });
  document.addEventListener("keydown", (e) => {
    const key = (e.key || "").toLowerCase();
    const ctrlOrCmd = e.ctrlKey || e.metaKey;
    const isDevTools =
      e.key === "F12" ||
      (ctrlOrCmd && e.shiftKey && (key === "i" || key === "j" || key === "c")) ||
      (ctrlOrCmd && (key === "u" || key === "s"));
    if (isDevTools) {
      e.preventDefault();
    }
  });

  const DEV_QUOTES = [
    { text: "Simplicity is prerequisite for reliability.", author: "Edsger W. Dijkstra" },
    { text: "Make it work, make it right, make it fast.", author: "Kent Beck" },
    { text: "First, solve the problem. Then, write the code.", author: "John Johnson" },
    { text: "Good architecture maximizes the number of decisions not made.", author: "Robert C. Martin" },
    { text: "Programs must be written for people to read, and only incidentally for machines to execute.", author: "Harold Abelson" }
  ];

  let currentResumeUrl = DEFAULT_RESUME_URL;
  let portfolioData = null;
  let bootTimers = [];
  let typeTimer = null;
  let lastTypedName = "";
  let pendingNameToType = "Sourjya Nagori";
  let bootFinished = false;
  let lastFullstackSig = null;
  let fsResizeObserver = null;
  let fsSectionObserver = null;
  let quoteIndex = Math.floor(Math.random() * DEV_QUOTES.length);
  const cmdHistory = [];
  let historyIdx = -1;

  function esc(str) {
    return String(str ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  /* ---------- COLORED SKILL ICONS REGISTRY ---------- */
  const BRAND_ICONS = [
    { match: /\bpython\b/i, slug: "python", hex: "3776AB" },
    { match: /\bfastapi\b/i, slug: "fastapi", hex: "009688" },
    { match: /\bpostgres/i, slug: "postgresql", hex: "4169E1" },
    { match: /\bsqlite\b/i, slug: "sqlite", hex: "38BDF8" },
    { match: /\bdocker\b/i, slug: "docker", hex: "2496ED" },
    { match: /github\s*actions/i, slug: "githubactions", hex: "2088FF" },
    { match: /\bgithub\b/i, slug: "github", hex: "E2E8F0" },
    { match: /\bphp\b/i, slug: "php", hex: "777BB4" },
    { match: /\bmysql\b/i, slug: "mysql", hex: "4479A1" },
    { match: /\brazorpay\b/i, slug: "razorpay", hex: "3395FF" },
    { match: /\blinux\b/i, slug: "linux", hex: "FCC624" },
    { match: /\bubuntu\b/i, slug: "ubuntu", hex: "E95420" },
    { match: /\bjavascript\b|\bjs\b/i, slug: "javascript", hex: "F7DF1E" },
    { match: /\btypescript\b|\bts\b/i, slug: "typescript", hex: "3178C6" },
    { match: /\bcloudflare\b/i, slug: "cloudflare", hex: "F38020" },
    { match: /\bgunicorn\b/i, slug: "gunicorn", hex: "499848" },
    { match: /\bapache\b/i, slug: "apache", hex: "D22128" },
    { match: /\bnginx\b/i, slug: "nginx", hex: "009639" },
    { match: /\blaravel\b/i, slug: "laravel", hex: "FF2D20" },
    { match: /\breact\b/i, slug: "react", hex: "61DAFB" },
    { match: /\bnode/i, slug: "nodedotjs", hex: "5FA04E" },
    { match: /\bredis\b/i, slug: "redis", hex: "FF4438" },
    { match: /\bmongodb\b/i, slug: "mongodb", hex: "47A248" },
    { match: /\bflask\b/i, slug: "flask", hex: "38BDF8" },
    { match: /\bdjango\b/i, slug: "django", hex: "44B78B" },
    { match: /\btailwind/i, slug: "tailwindcss", hex: "06B6D4" },
    { match: /\bhtml/i, slug: "html5", hex: "E34F26" },
    { match: /\bcss/i, slug: "css3", hex: "1572B6" },
    { match: /\bgit\b/i, slug: "git", hex: "F05032" },
    { match: /\btelegram\b/i, slug: "telegram", hex: "26A5E4" },
    { match: /\baws\b/i, slug: "amazonwebservices", hex: "FF9900" },
    { match: /\bduckdb\b/i, slug: "duckdb", hex: "FFF000" },
    { match: /\bpytest\b/i, slug: "pytest", hex: "0A9EDC" },
  ];

  const INLINE_SVG_ICONS = [
    {
      match: /websocket/i,
      hex: "38BDF8",
      svg: '<svg class="tag-icon" viewBox="0 0 24 24" fill="none" stroke="#38BDF8" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M13 2L3 14h7l-1 8 10-12h-7l1-8z"/></svg>',
    },
    {
      match: /webhook/i,
      hex: "A855F7",
      svg: '<svg class="tag-icon" viewBox="0 0 24 24" fill="none" stroke="#A855F7" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M10 13a5 5 0 0 0 7.54.54l3-3a5 5 0 0 0-7.07-7.07l-1.72 1.71"/><path d="M14 11a5 5 0 0 0-7.54-.54l-3 3a5 5 0 0 0 7.07 7.07l1.71-1.71"/></svg>',
    },
    {
      match: /rest\s*api|\bapi\b/i,
      hex: "10B981",
      svg: '<svg class="tag-icon" viewBox="0 0 24 24" fill="none" stroke="#10B981" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><polyline points="16 18 22 12 16 6"/><polyline points="8 6 2 12 8 18"/></svg>',
    },
    {
      match: /pdf|tcpdf|fpdf/i,
      hex: "F43F5E",
      svg: '<svg class="tag-icon" viewBox="0 0 24 24" fill="none" stroke="#F43F5E" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><line x1="8" y1="13" x2="16" y2="13"/><line x1="8" y1="17" x2="14" y2="17"/></svg>',
    },
    {
      match: /payment|gateway|sms/i,
      hex: "22C55E",
      svg: '<svg class="tag-icon" viewBox="0 0 24 24" fill="none" stroke="#22C55E" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"><rect x="2" y="5" width="20" height="14" rx="2"/><line x1="2" y1="10" x2="22" y2="10"/></svg>',
    },
    {
      match: /chart|analytics/i,
      hex: "F59E0B",
      svg: '<svg class="tag-icon" viewBox="0 0 24 24" fill="none" stroke="#F59E0B" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><line x1="18" y1="20" x2="18" y2="10"/><line x1="12" y1="20" x2="12" y2="4"/><line x1="6" y1="20" x2="6" y2="14"/></svg>',
    },
  ];

  function renderTechTag(rawName) {
    const label = rawName.trim();
    const inlineMatch = INLINE_SVG_ICONS.find((item) => item.match.test(label));
    if (inlineMatch) {
      return `<span class="tag" style="--tag-accent:#${inlineMatch.hex}">${inlineMatch.svg}<span>${esc(label)}</span></span>`;
    }
    const brandMatch = BRAND_ICONS.find((item) => item.match.test(label));
    if (brandMatch) {
      const iconUrl = `https://cdn.simpleicons.org/${brandMatch.slug}/${brandMatch.hex}`;
      return `<span class="tag" style="--tag-accent:#${brandMatch.hex}"><img class="tag-icon" src="${iconUrl}" alt="" width="14" height="14" loading="lazy" decoding="async" referrerpolicy="no-referrer" onerror="this.style.display='none';this.nextElementSibling.style.display='inline-block';" /><span class="tag-dot" style="display:none;background:#${brandMatch.hex}"></span><span>${esc(label)}</span></span>`;
    }
    return `<span class="tag"><span class="tag-dot" style="background:var(--accent)"></span><span>${esc(label)}</span></span>`;
  }

  /* ---------- FULLSTACK PROJECTS — NON-BLOCKING LIVE WEBSITE SLIDER ---------- */
  function renderQuote() {
    const q = DEV_QUOTES[quoteIndex % DEV_QUOTES.length];
    const textEl = document.getElementById("fsQuoteText");
    const authorEl = document.getElementById("fsQuoteAuthor");
    if (textEl) textEl.textContent = q.text;
    if (authorEl) authorEl.textContent = `— ${q.author}`;
  }

  document.getElementById("btnNextQuote").addEventListener("click", () => {
    quoteIndex = (quoteIndex + 1) % DEV_QUOTES.length;
    renderQuote();
  });

  function updateFsSliderControls() {
    const track = document.getElementById("fsTrack");
    if (!track) return;
    const cards = Array.from(track.querySelectorAll(".fs-card"));
    if (!cards.length) return;

    const firstCardWidth = cards[0].offsetWidth + 20;
    const activeIdx = Math.max(0, Math.min(cards.length - 1, Math.round(track.scrollLeft / Math.max(1, firstCardWidth))));
    const counter = document.getElementById("fsCounter");
    if (counter) counter.textContent = `${activeIdx + 1} / ${cards.length}`;

    const prevBtn = document.getElementById("fsPrev");
    const nextBtn = document.getElementById("fsNext");
    if (prevBtn) prevBtn.disabled = track.scrollLeft <= 6;
    if (nextBtn) nextBtn.disabled = track.scrollLeft + track.clientWidth >= track.scrollWidth - 6;

    document.querySelectorAll("#fsDots .fs-dot").forEach((dot, idx) => {
      dot.classList.toggle("active", idx === activeIdx);
    });
  }

  function scrollFsBy(direction) {
    const track = document.getElementById("fsTrack");
    if (!track) return;
    const card = track.querySelector(".fs-card");
    const step = card ? card.offsetWidth + 20 : track.clientWidth;
    track.scrollBy({ left: direction * step, behavior: "smooth" });
  }

  document.getElementById("fsPrev").addEventListener("click", () => scrollFsBy(-1));
  document.getElementById("fsNext").addEventListener("click", () => scrollFsBy(1));
  document.getElementById("fsTrack").addEventListener("scroll", updateFsSliderControls, { passive: true });

  function scaleIframeViewport(vp) {
    const frame = vp.querySelector(".fs-frame");
    if (!frame) return;
    const ratio = vp.clientWidth / 1280;
    if (ratio > 0) {
      frame.style.transform = `scale(${ratio})`;
    }
  }

  function hydrateSinglePreview(vp) {
    if (!vp || vp.dataset.mounted === "1") return;
    vp.dataset.mounted = "1";

    const url = vp.dataset.siteUrl;
    const mode = vp.dataset.previewMode || "iframe";
    const title = vp.dataset.siteTitle || url;
    if (!url) return;

    if (mode === "snapshot") {
      const host = url.replace(/^https?:\/\//i, "").split("/")[0];
      const providers = [
        `https://api.microlink.io/?url=${encodeURIComponent(url)}&screenshot=true&meta=false&embed=screenshot.url`,
        `https://image.thum.io/get/width/1200/crop/750/noanimate/${url}`
      ];
      let attempt = 0;
      let settled = false;
      let failTimer = null;

      const showDomainCard = () => {
        if (settled) return;
        settled = true;
        clearTimeout(failTimer);
        const existing = vp.querySelector(".fs-snap-img");
        if (existing) existing.remove();
        const card = document.createElement("div");
        card.className = "fs-fallback-card";
        card.innerHTML = `<img class="fs-fallback-icon" src="https://www.google.com/s2/favicons?domain=${encodeURIComponent(host)}&sz=128" alt="" /><div class="fs-fallback-domain">${esc(title)}</div><div class="fs-fallback-note">${esc(host)} · Click to open live</div>`;
        vp.appendChild(card);
        vp.classList.add("loaded");
      };

      const img = document.createElement("img");
      img.className = "fs-snap-img";
      img.alt = `${title} live preview`;
      img.loading = "lazy";
      img.decoding = "async";
      img.referrerPolicy = "no-referrer";

      const tryNext = () => {
        if (settled) return;
        clearTimeout(failTimer);
        attempt += 1;
        if (attempt < providers.length) {
          img.src = providers[attempt];
          failTimer = setTimeout(tryNext, 9000);
        } else {
          showDomainCard();
        }
      };

      img.onload = () => {
        if (settled) return;
        if (img.naturalWidth < 120 || img.naturalHeight < 80) {
          tryNext();
          return;
        }
        settled = true;
        clearTimeout(failTimer);
        vp.classList.add("loaded");
      };
      img.onerror = tryNext;

      img.src = providers[0];
      vp.appendChild(img);
      failTimer = setTimeout(tryNext, 9000);
    } else {
      const iframe = document.createElement("iframe");
      iframe.className = "fs-frame";
      iframe.title = `${title} live preview`;
      iframe.loading = "lazy";
      iframe.tabIndex = -1;
      iframe.referrerPolicy = "no-referrer";
      iframe.sandbox = "allow-scripts allow-same-origin allow-forms";
      iframe.onload = () => vp.classList.add("loaded");
      iframe.src = url;
      vp.appendChild(iframe);
      scaleIframeViewport(vp);
      if (fsResizeObserver) fsResizeObserver.observe(vp);
      setTimeout(() => vp.classList.add("loaded"), 5500);
    }
  }

  function scheduleBackgroundPreviews() {
    const track = document.getElementById("fsTrack");
    if (!track) return;
    const viewports = Array.from(track.querySelectorAll(".fs-viewport"));
    if (!viewports.length) return;

    const mountStaggered = () => {
      viewports.forEach((vp, idx) => {
        setTimeout(() => hydrateSinglePreview(vp), idx * 380);
      });
    };

    const triggerWhenIdle = () => {
      if ("requestIdleCallback" in window) {
        window.requestIdleCallback(() => mountStaggered(), { timeout: 2200 });
      } else {
        setTimeout(mountStaggered, 900);
      }
    };

    if (fsSectionObserver) fsSectionObserver.disconnect();
    const section = document.getElementById("fullstack");
    if ("IntersectionObserver" in window && section) {
      fsSectionObserver = new IntersectionObserver((entries) => {
        if (entries.some((e) => e.isIntersecting)) {
          fsSectionObserver.disconnect();
          triggerWhenIdle();
        }
      }, { rootMargin: "260px 0px" });
      fsSectionObserver.observe(section);
    } else {
      triggerWhenIdle();
    }
  }

  function renderFullstackSites(sites) {
    const list = Array.isArray(sites) ? sites.filter((s) => s && s.site_url) : [];
    const sig = JSON.stringify(list.map((s) => [s.id, s.site_url, s.title, s.subtitle, s.preview_mode]));
    if (sig === lastFullstackSig) return;
    lastFullstackSig = sig;

    const controls = document.getElementById("fsControls");
    const sliderWrap = document.getElementById("fsSliderWrap");
    const emptyQuote = document.getElementById("fsEmptyQuote");
    const track = document.getElementById("fsTrack");
    const dotsWrap = document.getElementById("fsDots");

    if (!list.length) {
      controls.classList.add("hidden");
      sliderWrap.classList.add("hidden");
      emptyQuote.classList.remove("hidden");
      track.innerHTML = "";
      dotsWrap.innerHTML = "";
      renderQuote();
      return;
    }

    emptyQuote.classList.add("hidden");
    controls.classList.remove("hidden");
    sliderWrap.classList.remove("hidden");

    if (fsResizeObserver) fsResizeObserver.disconnect();
    if ("ResizeObserver" in window) {
      fsResizeObserver = new ResizeObserver((entries) => {
        entries.forEach((entry) => scaleIframeViewport(entry.target));
      });
    }

    track.innerHTML = list.map((s) => {
      const displayHost = String(s.site_url).replace(/^https?:\/\//i, "").replace(/\/$/, "");
      return `
        <article class="fs-card">
          <div class="fs-browser-bar">
            <span class="boot-dots"><i></i><i></i><i></i></span>
            <span class="fs-url-pill" title="${esc(s.site_url)}">${esc(displayHost)}</span>
            <a href="${esc(s.site_url)}" target="_blank" rel="noopener" class="fs-open-link">Visit ↗</a>
          </div>
          <a href="${esc(s.site_url)}" target="_blank" rel="noopener" class="fs-viewport"
             data-site-url="${esc(s.site_url)}"
             data-site-title="${esc(s.title || displayHost)}"
             data-preview-mode="${esc(s.preview_mode || 'iframe')}">
            <div class="fs-placeholder">
              <span>Loading live preview in background...</span>
              <span style="opacity:0.75">${esc(displayHost)}</span>
            </div>
            <span class="fs-hover-cta">Open Live Website ↗</span>
          </a>
          <div class="fs-meta">
            <div>
              <h3 class="fs-title">${esc(s.title || displayHost)}</h3>
              ${s.subtitle ? `<p class="fs-sub">${esc(s.subtitle)}</p>` : ""}
            </div>
          </div>
        </article>
      `;
    }).join("");

    dotsWrap.innerHTML = list.map((_, idx) =>
      `<button type="button" class="fs-dot ${idx === 0 ? "active" : ""}" data-slide="${idx}" aria-label="Go to website ${idx + 1}"></button>`
    ).join("");

    dotsWrap.querySelectorAll(".fs-dot").forEach((dot) => {
      dot.addEventListener("click", () => {
        const idx = parseInt(dot.dataset.slide, 10) || 0;
        const card = track.querySelector(".fs-card");
        const step = card ? card.offsetWidth + 20 : track.clientWidth;
        track.scrollTo({ left: idx * step, behavior: "smooth" });
      });
    });

    updateFsSliderControls();
    scheduleBackgroundPreviews();
  }

  /* ---------- DYNAMIC BACKGROUND IMAGE & OPACITY ---------- */
  function applyBackgroundAppearance(bgImageUrl, bgOpacity) {
    const bgEl = document.querySelector(".bg-photo");
    if (!bgEl) return;

    const url = bgImageUrl === undefined || bgImageUrl === null ? DEFAULT_BG_URL : String(bgImageUrl).trim();
    const pct = Number.isFinite(Number(bgOpacity)) ? Math.max(0, Math.min(100, Number(bgOpacity))) : 45;

    if (url) {
      bgEl.style.backgroundImage = `url("${url.replace(/"/g, "")}")`;
      document.documentElement.style.setProperty("--bg-photo-opacity", String(pct / 100));
    } else {
      bgEl.style.backgroundImage = "none";
      document.documentElement.style.setProperty("--bg-photo-opacity", "0");
    }
  }

  /* ---------- SCROLL PROGRESS BAR ---------- */
  const progressBar = document.getElementById("scrollProgress");
  window.addEventListener("scroll", () => {
    const doc = document.documentElement;
    const total = doc.scrollHeight - doc.clientHeight;
    const pct = total > 0 ? Math.min(100, (window.scrollY / total) * 100) : 0;
    if (progressBar) progressBar.style.width = `${pct}%`;
  }, { passive: true });

  /* ---------- TYPING CURSOR ANIMATION FOR NAME ---------- */
  function typeHeroName(targetName, force = false) {
    const nameEl = document.getElementById("heroNameText");
    const headingEl = document.getElementById("heroName");
    if (!nameEl) return;

    const clean = (targetName || "Sourjya Nagori").trim();
    pendingNameToType = clean;
    if (headingEl) headingEl.setAttribute("aria-label", clean);

    const reduced = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (reduced) {
      nameEl.textContent = clean;
      lastTypedName = clean;
      return;
    }
    if (!bootFinished) {
      nameEl.textContent = "";
      return;
    }
    if (!force && lastTypedName === clean) {
      nameEl.textContent = clean;
      return;
    }

    clearTimeout(typeTimer);
    lastTypedName = clean;
    nameEl.textContent = "";
    let idx = 0;

    function step() {
      if (idx <= clean.length) {
        nameEl.textContent = clean.slice(0, idx);
        idx += 1;
        typeTimer = setTimeout(step, 68);
      }
    }
    step();
  }

  /* ---------- SCROLL REVEAL OBSERVER ---------- */
  const revealObserver = "IntersectionObserver" in window
    ? new IntersectionObserver((entries) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting) {
            entry.target.classList.add("visible");
            revealObserver.unobserve(entry.target);
          }
        });
      }, { threshold: 0.08 })
    : null;

  function observeReveals() {
    document.querySelectorAll(".reveal:not(.visible)").forEach((el) => {
      if (revealObserver) {
        revealObserver.observe(el);
      } else {
        el.classList.add("visible");
      }
    });
  }

  function bindCardSpotlight() {
    document.querySelectorAll(".project-card").forEach((card) => {
      card.addEventListener("mousemove", (e) => {
        const rect = card.getBoundingClientRect();
        card.style.setProperty("--mx", `${e.clientX - rect.left}px`);
        card.style.setProperty("--my", `${e.clientY - rect.top}px`);
      });
    });
  }

  /* ---------- THEME SWITCHER ---------- */
  function applyTheme(theme, persist = true) {
    const clean = theme === "light" ? "light" : "dark";
    document.documentElement.setAttribute("data-theme", clean);
    if (persist) localStorage.setItem("portfolio_theme", clean);
    document.getElementById("themeIcon").textContent = clean === "dark" ? "☀" : "☾";
    document.getElementById("themeLabel").textContent = clean === "dark" ? "Light" : "Dark";
  }

  function toggleTheme() {
    const current = document.documentElement.getAttribute("data-theme") || "dark";
    const next = current === "dark" ? "light" : "dark";
    applyTheme(next, true);
    return next;
  }

  document.getElementById("btnThemeToggle").addEventListener("click", toggleTheme);

  /* ---------- RESUME VIEWER MODAL (LAZY LOADED) ---------- */
  const resumeModal = document.getElementById("resumeModal");
  const resumeFrame = document.getElementById("resumeFrame");

  function syncResumeLinks(url, hasUploaded = false, updatedAt = "") {
    let downloadUrl = "";
    if (hasUploaded && API_BASE) {
      const ver = encodeURIComponent(updatedAt || "1");
      currentResumeUrl = `${API_BASE}/api/public/resume?v=${ver}`;
      downloadUrl = `${API_BASE}/api/public/resume?download=1&v=${ver}`;
    } else {
      currentResumeUrl = (url && url.trim()) ? url.trim() : DEFAULT_RESUME_URL;
      downloadUrl = currentResumeUrl;
    }
    ["btnDownloadResume", "linkContactDownload", "modalDownload"].forEach((id) => {
      const el = document.getElementById(id);
      if (el) el.href = downloadUrl;
    });
    const openTab = document.getElementById("modalOpenTab");
    if (openTab) openTab.href = currentResumeUrl;
  }

  function openResumeModal() {
    if (resumeFrame.getAttribute("data-loaded-url") !== currentResumeUrl) {
      resumeFrame.src = currentResumeUrl;
      resumeFrame.setAttribute("data-loaded-url", currentResumeUrl);
    }
    resumeModal.classList.remove("hidden");
    document.body.style.overflow = "hidden";
  }

  function closeResumeModal() {
    resumeModal.classList.add("hidden");
    document.body.style.overflow = "";
  }

  ["btnHeaderResume", "btnViewResume", "btnContactResume"].forEach((id) => {
    const el = document.getElementById(id);
    if (el) el.addEventListener("click", openResumeModal);
  });
  document.getElementById("btnCloseResume").addEventListener("click", closeResumeModal);
  resumeModal.addEventListener("click", (e) => {
    if (e.target === resumeModal) closeResumeModal();
  });

  /* ---------- PROFILE AVATAR ---------- */
  function renderAvatar(fullName, avatarUrl) {
    const img = document.getElementById("heroAvatarImg");
    const fallback = document.getElementById("heroAvatarFallback");
    const initials = (fullName || "SN")
      .split(/\s+/)
      .filter(Boolean)
      .slice(0, 2)
      .map((w) => w[0].toUpperCase())
      .join("");
    fallback.textContent = initials || "SN";

    if (avatarUrl && avatarUrl.trim()) {
      const cleanSrc = avatarUrl.trim();
      img.alt = fullName || "Profile photo";
      img.onload = () => {
        img.classList.remove("hidden");
        fallback.classList.add("hidden");
      };
      img.onerror = () => {
        img.classList.add("hidden");
        fallback.classList.remove("hidden");
      };
      if (img.getAttribute("src") !== cleanSrc) {
        img.src = cleanSrc;
      } else if (img.complete && img.naturalWidth > 0) {
        img.classList.remove("hidden");
        fallback.classList.add("hidden");
      }
    } else {
      img.removeAttribute("src");
      img.classList.add("hidden");
      fallback.classList.remove("hidden");
    }
  }

  /* ---------- BOOT INTRO ---------- */
  const bootScreen = document.getElementById("boot-screen");
  const bootOutput = document.getElementById("bootOutput");

  function finishBoot() {
    bootTimers.forEach(clearTimeout);
    bootTimers = [];
    sessionStorage.setItem("boot_seen", "1");
    bootScreen.classList.add("done");
    bootFinished = true;
    typeHeroName(pendingNameToType, true);
  }

  function runBootIntro(lines, force = false) {
    const reduced = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (reduced || (!force && sessionStorage.getItem("boot_seen") === "1")) {
      bootScreen.classList.add("done");
      bootFinished = true;
      typeHeroName(pendingNameToType, true);
      return;
    }

    bootFinished = false;
    bootTimers.forEach(clearTimeout);
    bootTimers = [];
    bootOutput.innerHTML = "";
    bootScreen.classList.remove("done");

    const seq = (lines && lines.length ? lines : [
      "booting sourjya.dev kernel v1.0 ...",
      "mounting backend services [python, php, sql, docker] ... OK",
      "verifying api endpoints ... 200 OK",
      "ready."
    ]);

    seq.forEach((text, i) => {
      const t = setTimeout(() => {
        const p = document.createElement("p");
        p.className = "boot-line" + (i === seq.length - 1 ? " boot-cursor" : "");
        p.innerHTML = esc(text).replace(/\b(OK|200 OK)\b/g, '<span class="ok">$1</span>');
        bootOutput.appendChild(p);
      }, i * 260);
      bootTimers.push(t);
    });

    bootTimers.push(setTimeout(finishBoot, seq.length * 260 + 550));
  }

  document.getElementById("btnSkipBoot").addEventListener("click", finishBoot);
  document.addEventListener("keydown", (e) => {
    if (!resumeModal.classList.contains("hidden") && e.key === "Escape") {
      closeResumeModal();
      return;
    }
    if (!bootScreen.classList.contains("done") && (e.key === "Escape" || e.key === "Enter")) {
      finishBoot();
    }
  });
  document.getElementById("btnReplayBoot").addEventListener("click", () => {
    const lines = portfolioData && portfolioData.profile ? portfolioData.profile.boot_lines_list : [];
    runBootIntro(lines, true);
  });

  /* ---------- RENDER PORTFOLIO ---------- */
  function renderPortfolio(data) {
    if (!data || !data.profile) return;
    portfolioData = data;
    const p = data.profile;

    if (!localStorage.getItem("portfolio_theme") && p.default_theme) {
      applyTheme(p.default_theme, false);
    }

    applyBackgroundAppearance(p.bg_image_url, p.bg_opacity);

    const displayName = p.full_name || "Sourjya Nagori";
    document.title = `${displayName} — ${p.role_title}`;
    document.getElementById("heroAvailability").textContent = p.availability_badge || "";
    document.getElementById("heroRole").textContent = p.role_title || "";
    document.getElementById("heroLocation").textContent = p.location || "";
    document.getElementById("heroBio").textContent = p.bio || "";
    document.getElementById("footerName").textContent = displayName;
    document.getElementById("footerYear").textContent = String(new Date().getFullYear());

    typeHeroName(displayName, false);
    renderAvatar(displayName, p.avatar_url);

    const emailLink = document.getElementById("contactEmailLink");
    emailLink.textContent = p.email || "";
    emailLink.href = `mailto:${p.email || ""}`;

    syncResumeLinks(p.resume_url, Boolean(p.has_uploaded_resume), p.resume_updated_at || "");

    const setOptLink = (id, url) => {
      const el = document.getElementById(id);
      if (!el) return;
      if (url && url.trim()) {
        el.href = url.trim();
        el.classList.remove("hidden");
      } else {
        el.classList.add("hidden");
      }
    };
    setOptLink("linkGithub", p.github_url);
    setOptLink("linkLinkedin", p.linkedin_url);
    if (p.github_url) document.getElementById("footerGithub").href = p.github_url;

    const projectsGrid = document.getElementById("projectsGrid");
    const projects = data.projects || [];
    projectsGrid.innerHTML = projects.map((pr, idx) => {
      const tags = (pr.tech_list || String(pr.tech_stack || "").split(","))
        .map((t) => t.trim()).filter(Boolean)
        .map((t) => renderTechTag(t)).join("");

      const urlActive = pr.show_live_url !== false && Boolean((pr.live_url || "").trim());
      const actionHtml = urlActive
        ? `<div class="project-links"><a href="${esc(pr.live_url)}" target="_blank" rel="noopener">Live Demo ↗</a></div>`
        : `<div class="project-links"><span class="prod-pill">Production System</span></div>`;

      return `
        <article class="project-card reveal" style="--delay: ${(idx % 3) * 80}ms">
          <div class="project-head">
            <h3 class="project-title">${esc(pr.title)}</h3>
          </div>
          <p class="project-summary">${esc(pr.summary)}</p>
          ${pr.architecture_note ? `<div class="arch-box"><strong>Architecture &amp; Trade-offs</strong>${esc(pr.architecture_note)}</div>` : ""}
          <div class="tags">${tags}</div>
          ${actionHtml}
        </article>
      `;
    }).join("");

    renderFullstackSites(data.fullstack_sites || []);

    const skillsList = document.getElementById("skillsList");
    skillsList.innerHTML = (data.skills || []).map((s, idx) => `
      <div class="skill-card reveal" style="--delay: ${idx * 70}ms">
        <div class="skill-cat">${esc(s.category)}</div>
        <div class="skill-title">${esc(s.title)}</div>
        <p class="skill-sub">${esc(s.subtitle)}</p>
      </div>
    `).join("");

    const expList = document.getElementById("experienceList");
    expList.innerHTML = (data.experience || []).map((e, idx) => `
      <div class="timeline-item reveal" style="--delay: ${idx * 80}ms">
        <div class="tl-top">
          <h3 class="tl-title">${esc(e.title)}</h3>
          ${e.timeframe ? `<span class="tl-time">${esc(e.timeframe)}</span>` : ""}
        </div>
        ${e.subtitle ? `<p class="tl-sub">${esc(e.subtitle)}</p>` : ""}
        ${e.description ? `<p class="tl-desc">${esc(e.description)}</p>` : ""}
      </div>
    `).join("");

    observeReveals();
    bindCardSpotlight();
  }

  /* ---------- STALE-WHILE-REVALIDATE DATA LOADER ---------- */
  async function loadPortfolioData() {
    if (window.__PORTFOLIO_FALLBACK__) {
      renderPortfolio(window.__PORTFOLIO_FALLBACK__);
      runBootIntro(
        window.__PORTFOLIO_FALLBACK__.profile &&
        window.__PORTFOLIO_FALLBACK__.profile.boot_lines_list
      );
    } else {
      try {
        const res = await fetch("./portfolio-fallback.json", { cache: "no-store" });
        if (res.ok) {
          const fallback = await res.json();
          renderPortfolio(fallback);
          runBootIntro(fallback.profile && fallback.profile.boot_lines_list);
        } else {
          runBootIntro([]);
        }
      } catch (_) {
        runBootIntro([]);
      }
    }

    if (!API_BASE) return;

    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), 45000);
    try {
      const liveRes = await fetch(`${API_BASE}/api/public/portfolio`, { signal: controller.signal, cache: "no-store" });
      if (liveRes.ok) {
        const liveData = await liveRes.json();
        renderPortfolio(liveData);
        const pill = document.getElementById("apiStatus");
        pill.classList.add("live");
        document.getElementById("apiStatusText").textContent = "API 200 OK";
      }
    } catch (_) {
      // Keep rendered snapshot if backend is asleep
    } finally {
      clearTimeout(timer);
    }
  }

  /* ---------- INTERACTIVE HERO CLI ---------- */
  const cliLog = document.getElementById("cliLog");
  const cliInput = document.getElementById("cliInput");

  function appendCli(text, cls = "out") {
    const div = document.createElement("div");
    div.className = `cli-line ${cls}`;
    div.textContent = text;
    cliLog.appendChild(div);
    cliLog.scrollTop = cliLog.scrollHeight;
  }

  function runCliCommand(raw) {
    const cmd = raw.trim().toLowerCase();
    if (!cmd) return;
    cmdHistory.unshift(raw.trim());
    historyIdx = -1;
    appendCli(`$ ${raw.trim()}`, "cmd");

    const p = (portfolioData && portfolioData.profile) || {};
    if (cmd === "help") {
      appendCli("Commands: whoami | projects | fullstack | skills | experience | resume | contact | theme | reboot | clear");
    } else if (cmd === "whoami") {
      appendCli(`${p.full_name || "Sourjya Nagori"} — ${p.role_title || "Backend Developer"}\nLocation: ${p.location || "India"}\nStatus: ${p.availability_badge || "Open to roles"}`);
    } else if (cmd === "projects") {
      const list = (portfolioData && portfolioData.projects || [])
        .map((pr, idx) => `${idx + 1}. ${pr.title} [${(pr.tech_list || []).slice(0, 3).join(", ")}]`)
        .join("\n");
      appendCli(list || "No projects loaded.");
      document.getElementById("projects").scrollIntoView({ behavior: "smooth" });
    } else if (cmd === "fullstack") {
      const sites = (portfolioData && portfolioData.fullstack_sites) || [];
      if (sites.length) {
        appendCli(sites.map((s, idx) => `${idx + 1}. ${s.title} -> ${s.site_url}`).join("\n"));
      } else {
        appendCli("No live websites added yet — jumping to FullStack Projects...");
      }
      document.getElementById("fullstack").scrollIntoView({ behavior: "smooth" });
    } else if (cmd === "skills") {
      const list = (portfolioData && portfolioData.skills || [])
        .map((s) => `- ${s.title}: ${s.subtitle}`)
        .join("\n");
      appendCli(list || "No skills loaded.");
    } else if (cmd === "experience") {
      const list = (portfolioData && portfolioData.experience || [])
        .map((e) => `- ${e.title} (${e.timeframe || "N/A"})`)
        .join("\n");
      appendCli(list || "No experience entries loaded.");
      document.getElementById("experience").scrollIntoView({ behavior: "smooth" });
    } else if (cmd === "resume") {
      appendCli(`Opening resume preview (${currentResumeUrl})...`);
      openResumeModal();
    } else if (cmd === "contact") {
      appendCli(`Email: ${p.email || "contact@sourjyanagori.dev"}\nJumping to contact form...`);
      document.getElementById("contact").scrollIntoView({ behavior: "smooth" });
    } else if (cmd === "theme") {
      const next = toggleTheme();
      appendCli(`Theme switched to: ${next}`);
    } else if (cmd === "reboot") {
      runBootIntro(p.boot_lines_list || [], true);
    } else if (cmd === "clear") {
      cliLog.innerHTML = "";
    } else {
      appendCli(`command not found: ${cmd}. Type 'help' to see available commands.`);
    }
  }

  document.getElementById("cliForm").addEventListener("submit", (e) => {
    e.preventDefault();
    runCliCommand(cliInput.value);
    cliInput.value = "";
  });

  cliInput.addEventListener("keydown", (e) => {
    if (e.key === "ArrowUp" && cmdHistory.length) {
      e.preventDefault();
      historyIdx = Math.min(historyIdx + 1, cmdHistory.length - 1);
      cliInput.value = cmdHistory[historyIdx];
    } else if (e.key === "ArrowDown") {
      e.preventDefault();
      historyIdx = Math.max(historyIdx - 1, -1);
      cliInput.value = historyIdx === -1 ? "" : cmdHistory[historyIdx];
    }
  });

  document.querySelectorAll(".cli-chips .chip").forEach((btn) => {
    btn.addEventListener("click", () => runCliCommand(btn.dataset.cmd));
  });

  /* ---------- CONTACT FORM WITH CLIENT + SERVER ANTI-SCRIPT GUARD ---------- */
  document.getElementById("contactForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    const feedback = document.getElementById("contactFeedback");
    const btn = document.getElementById("btnSendContact");

    if (!API_BASE) {
      feedback.className = "form-feedback err";
      feedback.textContent = "Backend API URL not configured yet — use the direct email link on the left.";
      return;
    }

    const fd = new FormData(e.target);
    const payload = {
      name: String(fd.get("name") || "").trim(),
      email: String(fd.get("email") || "").trim(),
      phone: String(fd.get("phone") || "").trim(),
      subject: String(fd.get("subject") || "").trim(),
      message: String(fd.get("message") || "").trim(),
      website: String(fd.get("website") || "").trim(),
    };

    if (
      CLIENT_UNSAFE_RE.test(payload.name) ||
      CLIENT_UNSAFE_RE.test(payload.subject) ||
      CLIENT_UNSAFE_RE.test(payload.message)
    ) {
      feedback.className = "form-feedback err";
      feedback.textContent = "Blocked: scripts, HTML tags, or shell commands are not allowed.";
      return;
    }

    btn.disabled = true;
    btn.textContent = "Sending...";
    feedback.className = "form-feedback";
    feedback.textContent = "POST /api/public/contact ...";

    try {
      const resp = await fetch(`${API_BASE}/api/public/contact`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      const data = await resp.json().catch(() => ({}));
      if (!resp.ok) {
        feedback.className = "form-feedback err";
        feedback.textContent = data.detail || `Error ${resp.status}: Could not send message.`;
        return;
      }
      feedback.className = "form-feedback ok";
      feedback.textContent = `201 Created — ${data.message || "Message received."}`;
      e.target.reset();
    } catch (_) {
      feedback.className = "form-feedback err";
      feedback.textContent = "Network error — backend may be waking up. Try again in a moment.";
    } finally {
      btn.disabled = false;
      btn.textContent = "Send Message";
    }
  });


  /* ---------- CAPTCHA-PROTECTED CONTACT NUMBER REVEAL ---------- */
  let captchaToken = "";
  const phoneLockedBox = document.getElementById("phoneLockedBox");
  const phoneCaptchaForm = document.getElementById("phoneCaptchaForm");
  const phoneRevealedBox = document.getElementById("phoneRevealedBox");
  const captchaImg = document.getElementById("captchaImg");
  const captchaAnswer = document.getElementById("captchaAnswer");
  const captchaFeedback = document.getElementById("captchaFeedback");

  async function fetchContactCaptcha() {
    if (!API_BASE) {
      if (captchaFeedback) {
        captchaFeedback.className = "captcha-feedback err";
        captchaFeedback.textContent = "Backend API URL not configured.";
      }
      return;
    }
    phoneCaptchaForm.classList.remove("hidden");
    captchaFeedback.className = "captcha-feedback";
    captchaFeedback.textContent = "Loading verification challenge...";
    captchaAnswer.value = "";
    try {
      const resp = await fetch(`${API_BASE}/api/public/contact-captcha`, { cache: "no-store" });
      if (!resp.ok) throw new Error("captcha_load_failed");
      const data = await resp.json();
      captchaToken = data.token || "";
      captchaImg.src = data.captcha_image || "";
      captchaFeedback.textContent = "Solve the math challenge above to reveal Mobile & WhatsApp.";
      captchaAnswer.focus();
    } catch (_) {
      captchaFeedback.className = "captcha-feedback err";
      captchaFeedback.textContent = "Server is waking up ? wait a few seconds and click Refresh.";
    }
  }

  const btnStartCaptcha = document.getElementById("btnStartCaptcha");
  if (btnStartCaptcha) {
    btnStartCaptcha.addEventListener("click", fetchContactCaptcha);
  }
  const btnRefreshCaptcha = document.getElementById("btnRefreshCaptcha");
  if (btnRefreshCaptcha) {
    btnRefreshCaptcha.addEventListener("click", fetchContactCaptcha);
  }
  if (phoneCaptchaForm) {
    phoneCaptchaForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      const verifyBtn = document.getElementById("btnVerifyCaptcha");
      if (!captchaToken) {
        fetchContactCaptcha();
        return;
      }
      verifyBtn.disabled = true;
      verifyBtn.textContent = "...";
      captchaFeedback.className = "captcha-feedback";
      captchaFeedback.textContent = "Verifying...";

      try {
        const resp = await fetch(`${API_BASE}/api/public/reveal-contact`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ token: captchaToken, answer: captchaAnswer.value.trim() }),
        });
        const data = await resp.json().catch(() => ({}));
        if (!resp.ok) {
          captchaFeedback.className = "captcha-feedback err";
          captchaFeedback.textContent = data.detail || "Verification failed. Try again.";
          if (resp.status === 400 || resp.status === 422) {
            setTimeout(fetchContactCaptcha, 900);
          }
          return;
        }

        const chips = [];
        if (data.mobile_number) {
          const telHref = data.mobile_number.replace(/[^0-9+]/g, "");
          chips.push(
            `<a href="tel:${esc(telHref)}" class="contact-chip"><i class="bi bi-phone-fill icon-phone" aria-hidden="true"></i><span>${esc(data.mobile_number)}</span></a>`
          );
        }
        if (data.whatsapp_number) {
          const waHref = data.whatsapp_link || `https://wa.me/${data.whatsapp_number.replace(/\D/g, "")}`;
          chips.push(
            `<a href="${esc(waHref)}" target="_blank" rel="noopener" class="contact-chip wa"><i class="bi bi-whatsapp icon-whatsapp" aria-hidden="true"></i><span>${esc(data.whatsapp_number)}</span></a>`
          );
        }

        phoneRevealedBox.innerHTML = chips.join("");
        phoneLockedBox.classList.add("hidden");
        phoneCaptchaForm.classList.add("hidden");
        phoneRevealedBox.classList.remove("hidden");
      } catch (_) {
        captchaFeedback.className = "captcha-feedback err";
        captchaFeedback.textContent = "Network error while verifying. Please retry.";
      } finally {
        verifyBtn.disabled = false;
        verifyBtn.textContent = "Verify";
      }
    });
  }

  /* ---------- INIT ---------- */
  renderQuote();
  syncResumeLinks(DEFAULT_RESUME_URL);
  applyTheme(document.documentElement.getAttribute("data-theme") || "dark", false);
  observeReveals();
  loadPortfolioData();
})();