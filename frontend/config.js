window.PORTFOLIO_CONFIG = {
  API_BASE_URL:
    window.location.hostname === "127.0.0.1" || window.location.hostname === "localhost"
      ? "http://127.0.0.1:7004"
      : "https://sourjya-portfolio-api.onrender.com",
};