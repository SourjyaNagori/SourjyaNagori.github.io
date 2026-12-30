window.PORTFOLIO_CONFIG = {
  // Automatically uses your local FastAPI backend on port 7004 when running locally.
  // We will set your live Render backend URL here in Milestone 3.
  API_BASE_URL:
    window.location.hostname === "127.0.0.1" || window.location.hostname === "localhost"
      ? "http://127.0.0.1:7004"
      : "",
};