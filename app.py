"""
AI HACK — Live Candle Visual Tracker
------------------------------------
This app provides a visual OHLC candle tracker.

IMPORTANT:
- It does NOT connect to Quotex or any broker's private/internal API.
- It does NOT scrape broker pages, click BUY/SELL, or place trades.
- A legitimate, authorized market-data adapter must POST real OHLC data to
  /api/candle. Without that feed the overlay deliberately shows NO DATA.
- Never put API keys in this file. Configure secrets as environment variables.
"""

from flask import Flask, jsonify, make_response, request
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
import os
import time
import math
import threading
import json

app = Flask(__name__, static_folder=None)
app.config["JSON_SORT_KEYS"] = False

# Set a long random value in your hosting provider's environment settings.
# Clients must send it as: Authorization: Bearer <MARKET_FEED_TOKEN>
MARKET_FEED_TOKEN = os.environ.get("MARKET_FEED_TOKEN", "")
# Set this to your deployed Render URL, e.g. https://your-service.onrender.com
PUBLIC_BASE_URL = os.environ.get("PUBLIC_BASE_URL", "").rstrip("/")
MAX_AGE_SECONDS = int(os.environ.get("MAX_CANDLE_AGE_SECONDS", "8"))

limiter = Limiter(
    get_remote_address,
    app=app,
    default_limits=["120 per minute"],
    storage_uri="memory://",
)

_lock = threading.Lock()
_latest_candles = {}


def _authorized_feed():
    """Require a configured secret before accepting upstream market data."""
    if not MARKET_FEED_TOKEN:
        return False
    supplied = request.headers.get("Authorization", "")
    return supplied == f"Bearer {MARKET_FEED_TOKEN}"


def _valid_number(value):
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(value)
    )


@app.after_request
def security_headers(response):
    # Read-only candle polling is cross-origin because the bookmarklet runs on
    # the broker page while this Flask service runs on Render. Feed writes still
    # require the private MARKET_FEED_TOKEN. Set ALLOWED_ORIGINS to a comma-
    # separated allowlist for stricter deployment; use * only if appropriate.
    origin = request.headers.get("Origin", "")
    allowed = [x.strip() for x in os.environ.get("ALLOWED_ORIGINS", "*").split(",") if x.strip()]
    if "*" in allowed:
        response.headers["Access-Control-Allow-Origin"] = "*"
    elif origin and origin in allowed:
        response.headers["Access-Control-Allow-Origin"] = origin
        response.headers["Vary"] = "Origin"
    response.headers["Access-Control-Allow-Headers"] = "Content-Type,Authorization"
    response.headers["Access-Control-Allow-Methods"] = "GET,POST,OPTIONS"

    response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Content-Security-Policy"] = "default-src 'none'; frame-ancestors 'none'"
    return response


@app.route("/")
def home():
    return (
        "AI HACK LIVE CANDLE TRACKER is running. "
        "This service needs an authorized OHLC data feed."
    )


@app.route("/healthz")
def healthz():
    return jsonify({"status": "ok", "service": "live-candle-visual-tracker"})


@app.route("/ping")
@limiter.limit("30 per minute")
def ping():
    return jsonify({"status": "ok", "service": "live-candle-visual-tracker"})


@app.route("/api/candle", methods=["POST", "OPTIONS"])
@limiter.limit("60 per minute")
def receive_candle():
    if request.method == "OPTIONS":
        return ("", 204)

    if not _authorized_feed():
        return jsonify({"error": "Unauthorized or MARKET_FEED_TOKEN is not configured"}), 401

    data = request.get_json(silent=True) or {}
    required = ("symbol", "timeframe", "candle_id", "open", "high", "low", "close")
    if any(key not in data for key in required):
        return jsonify({"error": "Missing required OHLC fields"}), 400

    symbol = str(data["symbol"]).strip()[:40]
    timeframe = str(data["timeframe"]).strip()[:12]
    candle_id = str(data["candle_id"]).strip()[:80]

    if not symbol or not timeframe or not candle_id:
        return jsonify({"error": "symbol, timeframe and candle_id must be non-empty"}), 400

    o, h, low, c = (data["open"], data["high"], data["low"], data["close"])
    if not all(_valid_number(v) for v in (o, h, low, c)):
        return jsonify({"error": "OHLC values must be finite numbers"}), 400

    if h < max(o, c) or low > min(o, c) or low > h:
        return jsonify({"error": "Invalid OHLC relationship"}), 400

    # Optional timestamp is Unix seconds. Server receipt time is used for staleness.
    candle = {
        "symbol": symbol,
        "timeframe": timeframe,
        "candle_id": candle_id,
        "open": float(o),
        "high": float(h),
        "low": float(low),
        "close": float(c),
        "closed": bool(data.get("closed", False)),
        "received_at": time.time(),
    }

    key = f"{symbol}|{timeframe}"
    with _lock:
        _latest_candles[key] = candle

    return jsonify({"accepted": True, "key": key}), 202


@app.route("/api/candle")
@limiter.limit("120 per minute")
def get_candle():
    symbol = request.args.get("symbol", "").strip()[:40]
    timeframe = request.args.get("timeframe", "").strip()[:12]
    if not symbol or not timeframe:
        return jsonify({"error": "symbol and timeframe are required"}), 400

    key = f"{symbol}|{timeframe}"
    with _lock:
        candle = _latest_candles.get(key)

    if not candle:
        return jsonify({"status": "no_data", "message": "No OHLC feed has supplied this market yet"}), 404

    age = time.time() - candle["received_at"]
    if age > MAX_AGE_SECONDS:
        return jsonify({"status": "stale", "age_seconds": round(age, 2)}), 409

    result = dict(candle)
    result["age_seconds"] = round(age, 2)
    result["status"] = "live"
    return jsonify(result)


@app.route("/bot.js")
def bot_script():
    js = r"""
(function () {
  "use strict";

  var existing = document.getElementById("ai_hack_root_container");
  if (existing) existing.remove();

  var SERVER_URL = window.AI_CANDLE_TRACKER_SERVER || __RENDER_SERVER_URL__;
  var root = document.createElement("div");
  root.id = "ai_hack_root_container";
  root.style.cssText =
    "position:fixed;inset:0;z-index:2147483646;pointer-events:none;font-family:Arial,sans-serif;";
  document.body.appendChild(root);

  var style = document.createElement("style");
  style.textContent = `
    @keyframes aiPulse { 0%,100% {box-shadow:0 0 12px #00ff8866} 50% {box-shadow:0 0 24px #00e5ff99} }
    #ai_hack_root_container * {box-sizing:border-box}
    #ai_tracker_panel {position:fixed;right:18px;bottom:100px;width:190px;
      padding:11px;border:1px solid #00e5ff88;border-radius:13px;
      color:#fff;background:#0c1424ee;box-shadow:0 8px 28px #0009;
      pointer-events:auto;animation:aiPulse 2s infinite}
    #ai_tracker_status {font-size:10px;color:#00e5ff;font-weight:800;letter-spacing:.5px}
    #ai_tracker_info {font-size:11px;line-height:1.6;margin-top:7px;color:#dbe7f5}
    #ai_tracker_button {margin-top:8px;width:100%;padding:7px;border:1px solid #00e5ff;
      border-radius:8px;background:#102738;color:#fff;font-weight:800}
    #ai_live_candle_box {position:fixed;border:2px solid #00e5ff;
      background:#00e5ff22;border-radius:3px;pointer-events:none;display:none}
    #ai_open_line {position:fixed;height:1px;border-top:1px dashed #ffcc00;
      pointer-events:none;display:none}
    #ai_open_label {position:fixed;padding:3px 5px;border-radius:4px;
      color:#111;background:#ffcc00;font-size:9px;font-weight:800;
      pointer-events:none;display:none}
  `;
  document.head.appendChild(style);

  var panel = document.createElement("div");
  panel.id = "ai_tracker_panel";
  panel.innerHTML =
    '<div style="font-weight:900;font-size:12px">AI HACK • CANDLE TRACKER</div>' +
    '<div id="ai_tracker_status">WAITING FOR AUTHORIZED OHLC DATA</div>' +
    '<div id="ai_tracker_info">No market data received.</div>' +
    '<button id="ai_tracker_button" type="button">START TRACKING</button>';
  root.appendChild(panel);

  var box = document.createElement("div");
  box.id = "ai_live_candle_box";
  root.appendChild(box);

  var openLine = document.createElement("div");
  openLine.id = "ai_open_line";
  root.appendChild(openLine);

  var openLabel = document.createElement("div");
  openLabel.id = "ai_open_label";
  openLabel.textContent = "OPEN";
  root.appendChild(openLabel);

  var status = panel.querySelector("#ai_tracker_status");
  var info = panel.querySelector("#ai_tracker_info");
  var button = panel.querySelector("#ai_tracker_button");

  var running = false;
  var timer = null;
  var lastCandleId = null;
  var latest = null;

  /*
   * IMPORTANT ADAPTER CONTRACT:
   * A real chart adapter must provide:
   *   window.AI_CANDLE_CHART = {
   *     getCandleScreenGeometry: function(candle) {
   *       return { x: ..., openY: ..., highY: ..., lowY: ..., closeY: ...,
   *                chartLeft: ..., chartWidth: ... };
   *     }
   *   };
   * These coordinates must come from the chart's documented API/coordinate
   * transform. Do not estimate them from the current-price label or timer.
   */
  function renderCandle(candle) {
    var adapter = window.AI_CANDLE_CHART;
    if (!adapter || typeof adapter.getCandleScreenGeometry !== "function") {
      box.style.display = "none";
      openLine.style.display = "none";
      openLabel.style.display = "none";
      status.textContent = "OHLC RECEIVED • CHART ADAPTER REQUIRED";
      info.textContent =
        "Real candle values are available, but exact screen placement needs a supported chart coordinate adapter.";
      return;
    }

    var g;
    try { g = adapter.getCandleScreenGeometry(candle); } catch (_) { g = null; }

    if (!g || !["x","openY","highY","lowY","closeY","chartLeft","chartWidth"]
      .every(function (k) { return Number.isFinite(g[k]); })) {
      box.style.display = "none";
      openLine.style.display = "none";
      openLabel.style.display = "none";
      status.textContent = "POSITION NOT VERIFIED";
      info.textContent = "Chart coordinates are unavailable. Indicator hidden to prevent false placement.";
      return;
    }

    var top = Math.min(g.openY, g.closeY);
    var height = Math.max(2, Math.abs(g.closeY - g.openY));
    var bullish = candle.close > candle.open;
    var bearish = candle.close < candle.open;
    var color = bullish ? "#00ff88" : (bearish ? "#ff4b55" : "#00e5ff");

    box.style.left = Math.round(g.x - 6) + "px";
    box.style.top = Math.round(top) + "px";
    box.style.width = "12px";
    box.style.height = Math.round(height) + "px";
    box.style.borderColor = color;
    box.style.background = color + "22";
    box.style.display = "block";

    openLine.style.left = Math.round(g.chartLeft) + "px";
    openLine.style.top = Math.round(g.openY) + "px";
    openLine.style.width = Math.round(g.chartWidth) + "px";
    openLine.style.display = "block";

    openLabel.style.left = Math.round(g.chartLeft + 4) + "px";
    openLabel.style.top = Math.round(g.openY - 16) + "px";
    openLabel.style.display = "block";

    if (lastCandleId !== candle.candle_id) {
      lastCandleId = candle.candle_id;
    }

    status.textContent = candle.closed ? "CANDLE CLOSED" : "LIVE CANDLE TRACKING";
    info.textContent =
      candle.symbol + " • " + candle.timeframe + "\n" +
      "O: " + candle.open + "  H: " + candle.high + "\n" +
      "L: " + candle.low + "  C: " + candle.close + "\n" +
      "Body: " + Math.abs(candle.close - candle.open).toPrecision(6);
    info.style.whiteSpace = "pre-line";
  }

  function hideIndicator(message) {
    box.style.display = "none";
    openLine.style.display = "none";
    openLabel.style.display = "none";
    status.textContent = message;
  }

  async function poll() {
    if (!running) return;

    // The host page must define these from a supported/verified market selector.
    var market = window.AI_CANDLE_MARKET;
    if (!market || !market.symbol || !market.timeframe) {
      hideIndicator("SELECT MARKET / TIMEFRAME");
      info.textContent = "Set window.AI_CANDLE_MARKET using the selected chart instrument and timeframe.";
      return;
    }

    var url = SERVER_URL + "/api/candle?symbol=" +
      encodeURIComponent(market.symbol) + "&timeframe=" +
      encodeURIComponent(market.timeframe);

    try {
      var response = await fetch(url, {cache:"no-store"});
      var data = await response.json();

      if (!response.ok || data.status !== "live") {
        hideIndicator(data.status === "stale" ? "MARKET DATA STALE" : "NO LIVE OHLC DATA");
        info.textContent = data.message || "Waiting for a valid authorized OHLC feed.";
        return;
      }

      latest = data;
      renderCandle(data);
    } catch (err) {
      hideIndicator("DATA CONNECTION ERROR");
      info.textContent = "Could not reach the candle data service.";
    }
  }

  button.addEventListener("click", function () {
    running = !running;
    button.textContent = running ? "STOP TRACKING" : "START TRACKING";
    if (timer) clearInterval(timer);
    if (running) {
      poll();
      timer = setInterval(poll, 500);
    } else {
      hideIndicator("TRACKING STOPPED");
      info.textContent = "Press START TRACKING to resume.";
    }
  });

  window.addEventListener("resize", function () {
    if (running && latest) renderCandle(latest);
  });

  // No automatic trade execution, no broker button clicking, and no fabricated signal.
  status.textContent = "READY • WAITING FOR FEED";
})();
"""
    # Inject the deployed Render URL so the bookmarklet does not accidentally
    # try to query the broker website as its own API host.
    server_url = PUBLIC_BASE_URL or request.url_root.rstrip("/")
    js = js.replace("__RENDER_SERVER_URL__", json.dumps(server_url))
    response = make_response(js)
    response.headers["Content-Type"] = "application/javascript; charset=utf-8"
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8080"))
    app.run(host="0.0.0.0", port=port, debug=False)
