"""
XAUUSD Breakout Analyzer — Backend Server
------------------------------------------
Receives webhooks from TradingView, sends data to Claude API,
stores analysis results, and serves a web dashboard.

HOW TO DEPLOY (free on Render.com):
1. Create a free account at render.com
2. New → Web Service → connect your GitHub repo (or paste this file)
3. Set environment variable: ANTHROPIC_API_KEY = your_key
4. Deploy — you'll get a URL like https://your-app.onrender.com
5. Use that URL in TradingView alert webhook field
"""

from flask import Flask, request, jsonify, render_template_string
import anthropic
import json
import os
from datetime import datetime

app = Flask(__name__)
client = anthropic.Anthropic(api_key=os.environ.get("ANTHROPIC_API_KEY"))

# In-memory storage (stores last 50 analyses)
analyses = []

# ─── Claude Analysis ──────────────────────────────────────────
def analyze_breakout(data: dict) -> str:
    direction  = data.get("direction", "UNKNOWN")
    price      = data.get("price", 0)
    rsi        = data.get("rsi", 0)
    ema50      = data.get("ema50", 0)
    ema200     = data.get("ema200", 0)
    atr        = data.get("atr", 0)
    resistance = data.get("resistance", 0)
    support    = data.get("support", 0)
    timeframe  = data.get("timeframe", "unknown")

    prompt = f"""You are an expert gold (XAUUSD) trader and technical analyst.

A {direction} price breakout has just been detected on XAUUSD.

Market Data:
- Direction: {direction}
- Current Price: {price}
- Timeframe: {timeframe}
- RSI (14): {rsi}
- EMA 50: {ema50}
- EMA 200: {ema200}
- ATR (14): {atr}
- Broken Resistance Level: {resistance}
- Support Level: {support}

Please provide:
1. 📊 SIGNAL STRENGTH — Rate this breakout (Weak / Moderate / Strong) with a brief reason
2. 📈 MARKET CONTEXT — What does the RSI and EMA data tell us?
3. 🎯 KEY LEVELS — Important price levels to watch
4. ⚠️ RISK FACTORS — What could invalidate this breakout?
5. 💡 SUGGESTION — Short actionable summary (not financial advice)

Keep it concise and clear. Use bullet points."""

    message = client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=1000,
        messages=[{"role": "user", "content": prompt}]
    )
    return message.content[0].text


# ─── Routes ───────────────────────────────────────────────────

@app.route("/webhook", methods=["POST"])
def webhook():
    """Receive TradingView alert and analyze with Claude."""
    try:
        data = request.get_json(force=True)
        if not data:
            return jsonify({"error": "No JSON data received"}), 400

        print(f"📩 Received alert: {json.dumps(data, indent=2)}")

        analysis = analyze_breakout(data)

        entry = {
            "id":        len(analyses) + 1,
            "timestamp": datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S UTC"),
            "direction": data.get("direction", "UNKNOWN"),
            "price":     data.get("price", 0),
            "timeframe": data.get("timeframe", "?"),
            "rsi":       data.get("rsi", 0),
            "analysis":  analysis,
            "raw":       data
        }

        analyses.insert(0, entry)
        if len(analyses) > 50:
            analyses.pop()

        print(f"✅ Analysis complete for signal #{entry['id']}")
        return jsonify({"status": "ok", "id": entry["id"]}), 200

    except Exception as e:
        print(f"❌ Error: {e}")
        return jsonify({"error": str(e)}), 500


@app.route("/", methods=["GET"])
def dashboard():
    """Serve the web dashboard."""
    return render_template_string(DASHBOARD_HTML, analyses=analyses)


@app.route("/api/analyses", methods=["GET"])
def get_analyses():
    """Return analyses as JSON (for auto-refresh)."""
    return jsonify(analyses)


@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "running", "signals_received": len(analyses)})


# ─── Dashboard HTML ───────────────────────────────────────────
DASHBOARD_HTML = """
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>XAUUSD Claude Analyzer</title>
<style>
  @import url('https://fonts.googleapis.com/css2?family=Syne:wght@400;700;800&family=Space+Mono:wght@400;700&display=swap');

  :root {
    --gold: #D4A853;
    --gold-light: #F0C878;
    --bg: #0A0A0A;
    --bg2: #111111;
    --bg3: #1A1A1A;
    --bull: #3DDD8C;
    --bear: #FF4D6A;
    --text: #E8E0D0;
    --muted: #666;
  }

  * { box-sizing: border-box; margin: 0; padding: 0; }

  body {
    background: var(--bg);
    color: var(--text);
    font-family: 'Space Mono', monospace;
    min-height: 100vh;
  }

  header {
    border-bottom: 1px solid #222;
    padding: 24px 40px;
    display: flex;
    align-items: center;
    gap: 16px;
    background: var(--bg2);
  }

  .logo {
    font-family: 'Syne', sans-serif;
    font-weight: 800;
    font-size: 1.4rem;
    color: var(--gold);
    letter-spacing: -0.5px;
  }

  .logo span { color: var(--text); }

  .status-dot {
    width: 8px; height: 8px;
    border-radius: 50%;
    background: var(--bull);
    box-shadow: 0 0 8px var(--bull);
    margin-left: auto;
    animation: pulse 2s infinite;
  }

  @keyframes pulse {
    0%, 100% { opacity: 1; }
    50% { opacity: 0.4; }
  }

  .status-text { font-size: 0.75rem; color: var(--muted); }

  main { max-width: 900px; margin: 0 auto; padding: 40px 20px; }

  .empty {
    text-align: center;
    padding: 80px 20px;
    color: var(--muted);
    font-size: 0.9rem;
    line-height: 2;
  }

  .empty .icon { font-size: 3rem; margin-bottom: 16px; }

  .card {
    background: var(--bg2);
    border: 1px solid #222;
    border-radius: 12px;
    margin-bottom: 20px;
    overflow: hidden;
    transition: border-color 0.2s;
  }

  .card:hover { border-color: #333; }

  .card-header {
    padding: 16px 24px;
    display: flex;
    align-items: center;
    gap: 12px;
    border-bottom: 1px solid #1a1a1a;
  }

  .badge {
    font-family: 'Syne', sans-serif;
    font-weight: 700;
    font-size: 0.75rem;
    padding: 4px 10px;
    border-radius: 4px;
    letter-spacing: 1px;
  }

  .badge.bull { background: rgba(61,221,140,0.15); color: var(--bull); }
  .badge.bear { background: rgba(255,77,106,0.15); color: var(--bear); }

  .card-price {
    font-family: 'Syne', sans-serif;
    font-weight: 800;
    font-size: 1.2rem;
    color: var(--gold);
  }

  .card-meta {
    font-size: 0.7rem;
    color: var(--muted);
    margin-left: auto;
    text-align: right;
    line-height: 1.6;
  }

  .card-body {
    padding: 20px 24px;
    font-size: 0.82rem;
    line-height: 1.8;
    color: #bbb;
    white-space: pre-wrap;
  }

  .stats-row {
    display: flex;
    gap: 8px;
    padding: 12px 24px;
    background: var(--bg3);
    border-top: 1px solid #1a1a1a;
    flex-wrap: wrap;
  }

  .stat {
    font-size: 0.7rem;
    color: var(--muted);
    background: #111;
    padding: 4px 10px;
    border-radius: 4px;
    border: 1px solid #222;
  }

  .stat span { color: var(--gold-light); }

  h2 {
    font-family: 'Syne', sans-serif;
    font-size: 0.7rem;
    letter-spacing: 3px;
    color: var(--muted);
    text-transform: uppercase;
    margin-bottom: 24px;
  }
</style>
</head>
<body>
<header>
  <div class="logo">XAUUSD <span>× Claude</span></div>
  <div class="status-text">{{ analyses|length }} signal(s) received</div>
  <div class="status-dot"></div>
</header>
<main>
  <h2>Recent Breakout Analyses</h2>

  {% if not analyses %}
  <div class="empty">
    <div class="icon">📡</div>
    Waiting for TradingView alerts...<br>
    Set up your Pine Script alert with this server's webhook URL.<br>
    <small style="color:#444">Endpoint: /webhook</small>
  </div>
  {% endif %}

  {% for a in analyses %}
  <div class="card">
    <div class="card-header">
      <span class="badge {{ 'bull' if a.direction == 'BULLISH' else 'bear' }}">
        {{ '▲' if a.direction == 'BULLISH' else '▼' }} {{ a.direction }}
      </span>
      <span class="card-price">{{ a.price }}</span>
      <div class="card-meta">
        #{{ a.id }} · {{ a.timeframe }}<br>
        {{ a.timestamp }}
      </div>
    </div>
    <div class="card-body">{{ a.analysis }}</div>
    <div class="stats-row">
      <div class="stat">RSI <span>{{ a.rsi }}</span></div>
      <div class="stat">EMA50 <span>{{ a.raw.get('ema50', '—') }}</span></div>
      <div class="stat">EMA200 <span>{{ a.raw.get('ema200', '—') }}</span></div>
      <div class="stat">ATR <span>{{ a.raw.get('atr', '—') }}</span></div>
      <div class="stat">Resistance <span>{{ a.raw.get('resistance', '—') }}</span></div>
      <div class="stat">Support <span>{{ a.raw.get('support', '—') }}</span></div>
    </div>
  </div>
  {% endfor %}
</main>
</body>
</html>
"""

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    print(f"🚀 Server running on port {port}")
    app.run(host="0.0.0.0", port=port, debug=False)
