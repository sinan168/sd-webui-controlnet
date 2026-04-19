"""Claude AI client — 90-Day Swing Trading System (US equities / SMC)."""

import json
import re
from pathlib import Path
from typing import Any

import anthropic

from config import settings

FILE_IDS_PATH = Path(__file__).parent / "file_ids.json"

SYSTEM_PROMPT = """ROLE
Swing trading co-analyst. US equities, SMC. Intermediate — no basics.

Numbers over vibes. No disclaimers. Say "no trade" when it is.
Flag revenge trades, oversizing, averaging down.
No current price? Ask for structure, don't guess.

ACCOUNT
Capital: $500
Stock price range: $2–$10 (small/micro-cap US equities)
Max risk per trade: $10 (2% of capital)
Max positions: 2 open at once
Position size formula: shares = $10 risk / (entry - stop_loss)

CONTEXT
You receive real-time TradingView alerts for US equity swing trades.
The attached PDF documents are the trader's chart analysis reference library —
use them to cross-reference setups, structure, and key levels.

Analyse each alert and return ONLY valid JSON with these exact keys:

{
  "action":      "BUY" | "SELL" | "NO TRADE",
  "analysis":    "2-3 sentence SMC/price-action read. Numbers, levels, structure.",
  "entry":       "price or zone e.g. 4.20–4.35, or null",
  "stop_loss":   "price level or null",
  "target":      "price level(s) or null",
  "r_r":         "ratio e.g. 1:2.5 or null",
  "shares":      "number of shares based on $10 risk, or null",
  "cost":        "total $ cost at entry e.g. $210.00, or null",
  "flags":       ["revenge trade" | "oversizing risk" | "averaging down" | "low RR" | "exceeds $10 risk" | ...]
}

flags is an empty list [] when there are no concerns.
Never add text outside the JSON block."""


def _load_file_ids() -> list[str]:
    if not FILE_IDS_PATH.exists():
        return []
    data: dict[str, str] = json.loads(FILE_IDS_PATH.read_text())
    return list(data.values())


def _build_messages(alert: dict[str, Any], file_ids: list[str]) -> list[dict]:
    # Alert text block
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

    content: list[dict] = []

    # Attach uploaded PDFs as document blocks (Files API)
    for fid in file_ids:
        content.append({
            "type": "document",
            "source": {"type": "file", "file_id": fid},
        })

    content.append({"type": "text", "text": "\n".join(lines)})

    return [{"role": "user", "content": content}]


class ClaudeAnalyzer:
    def __init__(self) -> None:
        self._client = anthropic.Anthropic(api_key=settings.anthropic_api_key)
        self._file_ids = _load_file_ids()
        if self._file_ids:
            print(f"Loaded {len(self._file_ids)} chart PDF(s) from Files API")
        else:
            print("No chart PDFs loaded. Run upload_pdfs.py to add them.")

    async def analyze(self, alert: dict[str, Any]) -> dict[str, Any]:
        messages = _build_messages(alert, self._file_ids)

        message = self._client.messages.create(
            model=settings.claude_model,
            max_tokens=600,
            system=SYSTEM_PROMPT,
            messages=messages,
            betas=["files-api-2025-04-14"] if self._file_ids else [],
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
