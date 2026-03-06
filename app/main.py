from fastapi import FastAPI, HTTPException

from app.config import settings
from app.models import WebhookEnvelope
from app.mt5_client import MT5ExecutionError, MT5Executor
from app.telegram import TelegramNotifier

app = FastAPI(title="TV -> MT5 Bridge", version="0.1.0")
notifier = TelegramNotifier(settings.telegram_bot_token, settings.telegram_chat_id)
executor = MT5Executor()


@app.get("/health")
async def health() -> dict:
    return {"ok": True, "mt5_mode": settings.mt5_mode}


@app.post("/webhook/tradingview")
async def tradingview_webhook(payload: WebhookEnvelope) -> dict:
    if payload.secret != settings.webhook_secret:
        raise HTTPException(status_code=401, detail="Invalid secret")

    try:
        result = executor.execute(payload.data)
    except MT5ExecutionError as exc:
        message = f"Trade FAILED\\n{payload.data.action.upper()} {payload.data.symbol} {payload.data.volume}\\nError: {exc}"
        try:
            await notifier.send(message)
        except Exception:
            pass
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    message = f"Trade OK\\n{result.detail}"
    try:
        await notifier.send(message)
    except Exception:
        # Telegram notification should not break trade handling.
        pass

    return {"ok": result.ok, "detail": result.detail}
