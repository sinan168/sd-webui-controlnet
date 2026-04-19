"""Smoke-test: send a fake TradingView alert to the local server."""

import json
import urllib.request
import urllib.error

URL = "http://localhost:8000/webhook"

payload = {
    "symbol":    "NVDA",
    "interval":  "4h",
    "action":    "BUY",
    "price":     875.40,
    "high":      878.00,
    "low":       869.50,
    "volume":    32_450_000,
    "rsi":       48.2,
    "setup":     "OB",
    "indicator": "EMA + RSI",
    "message":   "Price tapping into 4H order block after liquidity sweep",
    "timestamp": "2024-01-15T15:00:00Z",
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
        print(f"\n{'='*50}")
        print(f"  {result['action']}  {result['symbol']}  @ {result['price']}")
        print(f"{'='*50}")
        print(f"Analysis:  {result['analysis']}")
        print(f"Entry:     {result['entry']}")
        print(f"Stop:      {result['stop_loss']}")
        print(f"Target:    {result['target']}")
        print(f"R:R:       {result['r_r']}")
        if result['flags']:
            print(f"⚠ Flags:   {', '.join(result['flags'])}")
        print(f"{'='*50}\n")
except urllib.error.HTTPError as e:
    print(f"HTTP {e.code}: {e.read().decode()}")
except ConnectionRefusedError:
    print("Server not running. Start it with: python run.py")
