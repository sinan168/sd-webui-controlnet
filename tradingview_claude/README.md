# TradingView → Claude AI Integration

Receives TradingView webhook alerts and returns Claude AI market analysis.

## Architecture

```
TradingView Alert
      │  POST /webhook  (JSON)
      ▼
FastAPI Server  ──►  Claude AI (Anthropic API)
      │                        │
      └──────── Analysis ◄─────┘
```

## Quick Start

### 1. Install dependencies

```bash
cd tradingview_claude
pip install -r requirements.txt
```

### 2. Configure

```bash
cp .env.example .env
# Edit .env — add your ANTHROPIC_API_KEY at minimum
```

### 3. Run the server

```bash
python run.py
# Server starts on http://0.0.0.0:8000
```

### 4. Expose to the internet (for TradingView webhooks)

TradingView requires a publicly reachable URL. Use [ngrok](https://ngrok.com/) for local dev:

```bash
ngrok http 8000
# Copy the https://xxxx.ngrok.io URL → use as webhook URL in TradingView
```

### 5. Configure TradingView Alert

1. Open a chart → click **Alerts** → **Create Alert**
2. Set your condition (e.g. RSI crosses 30)
3. Under **Notifications** → enable **Webhook URL**
4. Paste your server URL: `https://your-server.com/webhook`
5. In the **Message** box paste this JSON (edit as needed):

```json
{
  "symbol":    "{{ticker}}",
  "interval":  "{{interval}}",
  "action":    "BUY",
  "price":     {{close}},
  "indicator": "RSI",
  "rsi":       {{plot_0}},
  "volume":    {{volume}},
  "timestamp": "{{timenow}}"
}
```

## API

### `POST /webhook`

Receives a TradingView alert and returns Claude's analysis.

**Request body:**

| Field       | Type   | Required | Description                     |
|-------------|--------|----------|---------------------------------|
| symbol      | string | ✓        | e.g. `BTCUSDT`, `AAPL`         |
| interval    | string | ✓        | e.g. `1m`, `15m`, `1h`, `1D`   |
| action      | string | ✓        | `BUY`, `SELL`, or `NEUTRAL`     |
| price       | float  | ✓        | Current close price             |
| indicator   | string |          | Indicator that fired the alert  |
| rsi         | float  |          | RSI value                       |
| macd        | float  |          | MACD value                      |
| volume      | float  |          | Bar volume                      |
| message     | string |          | Custom alert message            |
| timestamp   | string |          | ISO-8601 UTC timestamp          |

**Response:**

```json
{
  "symbol": "BTCUSDT",
  "action": "BUY",
  "price": 67432.5,
  "timestamp": "2024-01-15T14:30:00Z",
  "claude_analysis": "BTC is showing a bullish reversal signal...",
  "recommendation": "BUY"
}
```

`recommendation` is one of: `STRONG_BUY | BUY | HOLD | SELL | STRONG_SELL`

### `GET /health`

Returns `{"status": "ok", "timestamp": "..."}`.

## Security

Set `WEBHOOK_SECRET` in `.env` to require a bearer token:

```
Authorization: Bearer <your-secret>
```

TradingView supports custom headers — add it under **Alert → Notifications → Webhook URL → Headers**.

## Test Locally

```bash
python test_webhook.py
```

## Pine Script

`alert_template.pine` contains a ready-to-use TradingView indicator that fires
BUY/SELL signals based on RSI + MACD crossovers and includes the correct alert
message JSON template.
