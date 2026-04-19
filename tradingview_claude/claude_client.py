"""Claude AI client for TradingView signal analysis."""

import json
import re
from typing import Any

import anthropic

from config import settings

SYSTEM_PROMPT = """You are an expert financial analyst and trading assistant.
You receive real-time trading alerts from TradingView and provide concise,
actionable analysis. Your responses must always be valid JSON with exactly
two keys:
  "analysis"       – 2-4 sentence market analysis
  "recommendation" – one of: STRONG_BUY | BUY | HOLD | SELL | STRONG_SELL

Be objective. Consider price action, indicator values, and timeframe context.
Never give financial advice; frame outputs as analytical observations only."""


def _build_prompt(alert: dict[str, Any]) -> str:
    lines = [
        f"Symbol:    {alert['symbol']}",
        f"Interval:  {alert['interval']}",
        f"Action:    {alert['action']}",
        f"Price:     {alert['price']}",
    ]
    for key in ("indicator", "rsi", "macd", "volume", "message"):
        if alert.get(key) is not None:
            lines.append(f"{key.capitalize()}: {alert[key]}")
    lines.append(f"Time:      {alert.get('timestamp', 'unknown')}")
    return "\n".join(lines)


class ClaudeAnalyzer:
    def __init__(self) -> None:
        self._client = anthropic.Anthropic(api_key=settings.anthropic_api_key)

    async def analyze(self, alert: dict[str, Any]) -> dict[str, str]:
        prompt = _build_prompt(alert)

        message = self._client.messages.create(
            model=settings.claude_model,
            max_tokens=512,
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": prompt}],
        )

        raw = message.content[0].text.strip()

        # Strip markdown fences if present
        raw = re.sub(r"^```(?:json)?\s*", "", raw)
        raw = re.sub(r"\s*```$", "", raw)

        try:
            result = json.loads(raw)
        except json.JSONDecodeError:
            # Fallback: return raw text as analysis
            result = {
                "analysis": raw,
                "recommendation": "HOLD",
            }

        return result
