"""Quick smoke-test: send a fake TradingView alert to the local server."""

import json
import urllib.request
import urllib.error

URL = "http://localhost:8000/webhook"

payload = {
    "symbol":    "BTCUSDT",
    "interval":  "1h",
    "action":    "BUY",
    "price":     67432.5,
    "indicator": "RSI+MACD",
    "rsi":       31.2,
    "macd":      120.5,
    "volume":    4823.11,
    "message":   "RSI crossed above 30 with bullish MACD",
    "timestamp": "2024-01-15T14:30:00Z",
}

data = json.dumps(payload).encode()
req = urllib.request.Request(
    URL,
    data=data,
    headers={"Content-Type": "application/json"},
    method="POST",
)

try:
    with urllib.request.urlopen(req, timeout=30) as resp:
        result = json.loads(resp.read())
        print("=== Claude Analysis ===")
        print(json.dumps(result, indent=2))
except urllib.error.HTTPError as e:
    print(f"HTTP {e.code}: {e.read().decode()}")
except ConnectionRefusedError:
    print("Server not running. Start it with: python run.py")
