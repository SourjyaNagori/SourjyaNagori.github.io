(function () {
  "use strict";

  const API_BASE = ((window.PORTFOLIO_CONFIG && window.PORTFOLIO_CONFIG.API_BASE_URL) || "").replace(/\/$/, "");
  const DEFAULT_RESUME_URL = "./assets/Sourjya_Nagori_Resume.pdf";
  let currentResumeUrl = DEFAULT_RESUME_URL;
  let portfolioData = null;
  let bootTimers = [];
  const cmdHistory = [];
  let historyIdx = -1;

  function esc(str) {
    return String(str ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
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

  function syncResumeLinks(url) {
    currentResumeUrl = (url && url.trim()) ? url.trim() : DEFAULT_RESUME_URL;
    ["btnDownloadResume", "linkContactDownload", "modalDownload"].forEach((id) => {
      const el = document.getElementById(id);
      if (el) el.href = currentResumeUrl;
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

  /* ---------- BOOT INTRO ---------- */
  const bootScreen = document.getElementById("boot-screen");
  const bootOutput = document.getElementById("bootOutput");

  function finishBoot() {
    bootTimers.forEach(clearTimeout);
    bootTimers = [];
    sessionStorage.setItem("boot_seen", "1");
    bootScreen.classList.add("done");
  }

  function runBootIntro(lines, force = false) {
    const reduced = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (reduced || (!force && sessionStorage.getItem("boot_seen") === "1")) {
      bootScreen.classList.add("done");
      return;
    }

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

    document.title = `${p.full_name} — ${p.role_title}`;
    document.getElementById("heroAvailability").textContent = p.availability_badge || "";
    document.getElementById("heroName").textContent = p.full_name || "Sourjya Nagori";
    document.getElementById("heroRole").textContent = p.role_title || "";
    document.getElementById("heroLocation").textContent = p.location || "";
    document.getElementById("heroBio").textContent = p.bio || "";
    document.getElementById("footerName").textContent = p.full_name || "Sourjya Nagori";
    document.getElementById("footerYear").textContent = String(new Date().getFullYear());

    const emailLink = document.getElementById("contactEmailLink");
    emailLink.textContent = p.email || "";
    emailLink.href = `mailto:${p.email || ""}`;

    syncResumeLinks(p.resume_url);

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
    projectsGrid.innerHTML = projects.map((pr) => {
      const tags = (pr.tech_list || String(pr.tech_stack || "").split(","))
        .map((t) => t.trim()).filter(Boolean)
        .map((t) => `<span class="tag">${esc(t)}</span>`).join("");

      const links = [
        pr.live_url ? `<a href="${esc(pr.live_url)}" target="_blank" rel="noopener">Live Demo ↗</a>` : "",
        pr.github_url ? `<a href="${esc(pr.github_url)}" target="_blank" rel="noopener">Source Code ↗</a>` : ""
      ].filter(Boolean).join("");

      return `
        <article class="project-card">
          <div class="project-head">
            <h3 class="project-title">${esc(pr.title)}</h3>
          </div>
          <p class="project-summary">${esc(pr.summary)}</p>
          ${pr.architecture_note ? `<div class="arch-box"><strong>Architecture &amp; Trade-offs</strong>${esc(pr.architecture_note)}</div>` : ""}
          <div class="tags">${tags}</div>
          ${links ? `<div class="project-links">${links}</div>` : ""}
        </article>
      `;
    }).join("");

    const skillsList = document.getElementById("skillsList");
    skillsList.innerHTML = (data.skills || []).map((s) => `
      <div class="skill-card">
        <div class="skill-cat">${esc(s.category)}</div>
        <div class="skill-title">${esc(s.title)}</div>
        <p class="skill-sub">${esc(s.subtitle)}</p>
      </div>
    `).join("");

    const expList = document.getElementById("experienceList");
    expList.innerHTML = (data.experience || []).map((e) => `
      <div class="timeline-item">
        <div class="tl-top">
          <h3 class="tl-title">${esc(e.title)}</h3>
          ${e.timeframe ? `<span class="tl-time">${esc(e.timeframe)}</span>` : ""}
        </div>
        ${e.subtitle ? `<p class="tl-sub">${esc(e.subtitle)}</p>` : ""}
        ${e.description ? `<p class="tl-desc">${esc(e.description)}</p>` : ""}
      </div>
    `).join("");
  }

  /* ---------- STALE-WHILE-REVALIDATE DATA LOADER ---------- */
  async function loadPortfolioData() {
    try {
      const res = await fetch("./portfolio-fallback.json");
      if (res.ok) {
        const fallback = await res.json();
        renderPortfolio(fallback);
        runBootIntro(fallback.profile && fallback.profile.boot_lines_list);
      }
    } catch (_) {
      runBootIntro([]);
    }

    if (!API_BASE) return;

    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), 8000);
    try {
      const liveRes = await fetch(`${API_BASE}/api/public/portfolio`, { signal: controller.signal });
      if (liveRes.ok) {
        const liveData = await liveRes.json();
        renderPortfolio(liveData);
        const pill = document.getElementById("apiStatus");
        pill.classList.add("live");
        document.getElementById("apiStatusText").textContent = "API 200 OK";
      }
    } catch (_) {
      // Silently keep instant static fallback rendered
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
      appendCli("Commands: whoami | projects | skills | experience | resume | contact | theme | reboot | clear");
    } else if (cmd === "whoami") {
      appendCli(`${p.full_name || "Sourjya Nagori"} — ${p.role_title || "Backend Developer"}\nLocation: ${p.location || "India"}\nStatus: ${p.availability_badge || "Open to roles"}`);
    } else if (cmd === "projects") {
      const list = (portfolioData && portfolioData.projects || [])
        .map((pr, idx) => `${idx + 1}. ${pr.title} [${(pr.tech_list || []).slice(0, 3).join(", ")}]`)
        .join("\n");
      appendCli(list || "No projects loaded.");
      document.getElementById("projects").scrollIntoView({ behavior: "smooth" });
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

  /* ---------- CONTACT FORM ---------- */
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
      subject: String(fd.get("subject") || "").trim(),
      message: String(fd.get("message") || "").trim(),
      website: String(fd.get("website") || "").trim(),
    };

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

  /* ---------- INIT ---------- */
  syncResumeLinks(DEFAULT_RESUME_URL);
  applyTheme(document.documentElement.getAttribute("data-theme") || "dark", false);
  loadPortfolioData();
})();