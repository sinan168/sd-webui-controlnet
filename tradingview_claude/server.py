"""
TradingView → Claude AI webhook server
90-Day Swing Trading System — US Stock Market
"""

import logging
from datetime import datetime
from typing import Any, Optional

from fastapi import FastAPI, HTTPException, Request, Depends
from pydantic import BaseModel, Field

from claude_client import ClaudeAnalyzer
from config import settings

logging.basicConfig(level=logging.INFO)
log = logging.getLogger(__name__)

app = FastAPI(title="90-Day Swing Trading — Claude Integration", version="1.0.0")
analyzer = ClaudeAnalyzer()


# ── Request model ──────────────────────────────────────────────────────────

class AlertPayload(BaseModel):
    """Fields sent from TradingView webhook alert message (JSON)."""
    symbol:    str   = Field(...,  description="e.g. AAPL, NVDA, SPY")
    interval:  str   = Field(...,  description="e.g. 1h, 4h, 1D")
    action:    str   = Field(...,  description="BUY | SELL | NEUTRAL")
    price:     float = Field(...,  description="Current close price")

    # Optional market data
    high:      Optional[float] = Field(None, description="Bar high")
    low:       Optional[float] = Field(None, description="Bar low")
    volume:    Optional[float] = Field(None, description="Bar volume")
    rsi:       Optional[float] = Field(None, description="RSI value")
    macd:      Optional[float] = Field(None, description="MACD line value")

    # Optional context
    setup:     Optional[str]   = Field(None, description="Setup type: breakout | pullback | reversal | OB | FVG")
    indicator: Optional[str]   = Field(None, description="Indicator that fired")
    message:   Optional[str]   = Field(None, description="Any extra notes from the alert")
    timestamp: Optional[str]   = Field(
        default_factory=lambda: datetime.utcnow().isoformat(),
        description="ISO-8601 UTC",
    )


# ── Response model ─────────────────────────────────────────────────────────

class AnalysisResponse(BaseModel):
    symbol:    str
    interval:  str
    price:     float
    timestamp: str
    action:    str
    analysis:  str
    entry:     Optional[str]
    stop_loss: Optional[str]
    target:    Optional[str]
    r_r:       Optional[str]
    flags:     list[str]


# ── Auth ───────────────────────────────────────────────────────────────────

def verify_token(request: Request) -> None:
    secret = settings.webhook_secret
    if not secret:
        return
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
    log.info("Alert: %s %s @ %.2f [%s]", payload.action, payload.symbol, payload.price, payload.interval)

    try:
        result: dict[str, Any] = await analyzer.analyze(payload.model_dump())
    except Exception as exc:
        log.error("Claude error: %s", exc)
        raise HTTPException(status_code=502, detail=str(exc))

    return AnalysisResponse(
        symbol=payload.symbol,
        interval=payload.interval,
        price=payload.price,
        timestamp=payload.timestamp or datetime.utcnow().isoformat(),
        action=result.get("action", "NO TRADE"),
        analysis=result.get("analysis", ""),
        entry=result.get("entry"),
        stop_loss=result.get("stop_loss"),
        target=result.get("target"),
        r_r=result.get("r_r"),
        flags=result.get("flags", []),
    )


@app.get("/")
async def root():
    return {
        "project": "90-Day Swing Trading System — US Stock Market",
        "role":    "Swing trading co-analyst | US equities | SMC",
        "endpoints": {
            "POST /webhook": "Send TradingView alert → get Claude swing analysis",
            "GET  /health":  "Health check",
        },
    }
