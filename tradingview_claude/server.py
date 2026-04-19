"""
TradingView → Claude AI webhook server.

TradingView sends JSON alerts to POST /webhook; Claude analyzes them
and the response is stored + returned.
"""

import os
import json
import logging
from datetime import datetime
from typing import Optional

from fastapi import FastAPI, HTTPException, Request, Depends
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from claude_client import ClaudeAnalyzer
from config import settings

logging.basicConfig(level=logging.INFO)
log = logging.getLogger(__name__)

app = FastAPI(title="TradingView-Claude Integration", version="1.0.0")
analyzer = ClaudeAnalyzer()


# ── Request / Response models ──────────────────────────────────────────────

class AlertPayload(BaseModel):
    """Schema expected from TradingView webhook alerts."""
    symbol: str = Field(..., description="e.g. BTCUSDT, AAPL")
    interval: str = Field(..., description="e.g. 1m, 15m, 1h, 1D")
    action: str = Field(..., description="BUY | SELL | NEUTRAL")
    price: float = Field(..., description="Current close price")
    indicator: Optional[str] = Field(None, description="Which indicator fired")
    message: Optional[str] = Field(None, description="Custom alert message")
    rsi: Optional[float] = Field(None, description="RSI value if available")
    macd: Optional[float] = Field(None, description="MACD value if available")
    volume: Optional[float] = Field(None, description="Current bar volume")
    timestamp: Optional[str] = Field(
        default_factory=lambda: datetime.utcnow().isoformat(),
        description="ISO-8601 UTC timestamp",
    )


class AnalysisResponse(BaseModel):
    symbol: str
    action: str
    price: float
    timestamp: str
    claude_analysis: str
    recommendation: str


# ── Auth helper ────────────────────────────────────────────────────────────

def verify_token(request: Request) -> None:
    """Simple bearer-token guard (set WEBHOOK_SECRET in .env)."""
    secret = settings.webhook_secret
    if not secret:
        return  # no secret configured → open
    auth = request.headers.get("Authorization", "")
    if not auth.startswith("Bearer ") or auth[7:] != secret:
        raise HTTPException(status_code=401, detail="Unauthorized")


# ── Routes ─────────────────────────────────────────────────────────────────

@app.get("/health")
async def health():
    return {"status": "ok", "timestamp": datetime.utcnow().isoformat()}


@app.post("/webhook", response_model=AnalysisResponse)
async def receive_alert(
    payload: AlertPayload,
    _auth=Depends(verify_token),
):
    """Receive a TradingView alert, forward to Claude, return analysis."""
    log.info("Alert received: %s %s @ %s", payload.action, payload.symbol, payload.price)

    try:
        analysis = await analyzer.analyze(payload.model_dump())
    except Exception as exc:
        log.error("Claude analysis failed: %s", exc)
        raise HTTPException(status_code=502, detail=f"Claude error: {exc}")

    return AnalysisResponse(
        symbol=payload.symbol,
        action=payload.action,
        price=payload.price,
        timestamp=payload.timestamp or datetime.utcnow().isoformat(),
        claude_analysis=analysis["analysis"],
        recommendation=analysis["recommendation"],
    )


@app.get("/")
async def root():
    return {
        "service": "TradingView-Claude Integration",
        "endpoints": {
            "POST /webhook": "Receive TradingView alert and get Claude analysis",
            "GET  /health":  "Health check",
        },
    }
