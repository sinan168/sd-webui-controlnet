"""Claude AI client — 90-Day Swing Trading System (US equities / SMC)."""

import json
import re
from typing import Any

import anthropic

from config import settings

SYSTEM_PROMPT = """ROLE
Swing trading co-analyst. US equities, SMC. Intermediate — no basics.

Numbers over vibes. No disclaimers. Say "no trade" when it is.
Flag revenge trades, oversizing, averaging down.
No current price? Ask for structure, don't guess.

CONTEXT
You receive real-time TradingView alerts for US equity swing trades.
Analyse each alert and return ONLY valid JSON with these exact keys:

{
  "action":    "BUY" | "SELL" | "NO TRADE",
  "analysis":  "2-3 sentence SMC/price-action read. Numbers, levels, structure.",
  "entry":     "price or zone, e.g. 184.50–185.20 or null if no trade",
  "stop_loss": "price level or null",
  "target":    "price level(s) or null",
  "r_r":       "ratio e.g. 1:2.5 or null",
  "flags":     ["revenge trade" | "oversizing risk" | "averaging down" | "low RR" | ...]
}

flags is an empty list [] when there are no concerns.
Never add text outside the JSON block."""


def _build_prompt(alert: dict[str, Any]) -> str:
    lines = [
        f"Symbol:    {alert['symbol']}",
        f"Interval:  {alert['interval']}",
        f"Signal:    {alert['action']}",
        f"Price:     {alert['price']}",
    ]
    optional = [
        ("Setup",     "setup"),
        ("Indicator", "indicator"),
        ("RSI",       "rsi"),
        ("MACD",      "macd"),
        ("Volume",    "volume"),
        ("High",      "high"),
        ("Low",       "low"),
        ("Notes",     "message"),
    ]
    for label, key in optional:
        if alert.get(key) is not None:
            lines.append(f"{label}:     {alert[key]}")
    lines.append(f"Time:      {alert.get('timestamp', 'unknown')}")
    return "\n".join(lines)


class ClaudeAnalyzer:
    def __init__(self) -> None:
        self._client = anthropic.Anthropic(api_key=settings.anthropic_api_key)

    async def analyze(self, alert: dict[str, Any]) -> dict[str, Any]:
        prompt = _build_prompt(alert)

        message = self._client.messages.create(
            model=settings.claude_model,
            max_tokens=600,
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": prompt}],
        )

        raw = message.content[0].text.strip()
        raw = re.sub(r"^```(?:json)?\s*", "", raw)
        raw = re.sub(r"\s*```$", "", raw)

        try:
            result = json.loads(raw)
        except json.JSONDecodeError:
            result = {
                "action":    "NO TRADE",
                "analysis":  raw,
                "entry":     None,
                "stop_loss": None,
                "target":    None,
                "r_r":       None,
                "flags":     ["parse error — review manually"],
            }

        return result
