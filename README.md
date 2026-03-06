# TradingView -> Telegram -> MT5 Bridge

This project exposes a webhook endpoint for TradingView alerts, executes trades on MT5, and sends execution status to Telegram.

## What this does
- Accepts TradingView webhook POSTs at `/webhook/tradingview`
- Validates a shared secret
- Places `buy`, `sell`, or `close` actions in MT5
- Sends success/failure messages to your Telegram chat

## 1) Setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

If you run on Windows with native MT5 Python package support:

```bash
pip install -r requirements-windows.txt
```

## 2) Run

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Health check:

```bash
curl http://127.0.0.1:8000/health
```

## 3) TradingView alert payload

Use webhook URL:

```text
http://YOUR_SERVER_IP:8000/webhook/tradingview
```

Set alert message as JSON:

```json
{
  "secret": "change_me",
  "data": {
    "action": "buy",
    "symbol": "EURUSD",
    "volume": 0.1,
    "sl": 1.0700,
    "tp": 1.0900,
    "comment": "tv-breakout"
  }
}
```

Supported `action` values:
- `buy`
- `sell`
- `close` (closes all open positions for `symbol`)

## 4) MT5 modes

Configure `MT5_MODE` in `.env`.

- `dry_run`: no real order, just logs success path
- `native`: uses Python `MetaTrader5` package directly
- `linux_bridge`: uses `mt5linux` bridge client (recommended on Fedora/Linux)

## Fedora: getting MT5 working

MT5 is not officially native on Linux desktop. Reliable approach to use mt5:

1. Install Wine/Lutris and run MT5 terminal via Wine.
2. Keep MT5 terminal open and logged in to your broker account.
3. Use `MT5_MODE=linux_bridge` and run a bridge compatible with `mt5linux` to expose MT5 API locally.
4. Point `.env` to bridge host/port (`MT5_BRIDGE_HOST`, `MT5_BRIDGE_PORT`).

Alternative (more stable for live trading): run this bot and MT5 on a Windows VPS with `MT5_MODE=native`.

## Security notes
- Use a long random `WEBHOOK_SECRET`.
- Restrict webhook endpoint by firewall/IP allowlist if possible.
- Start with `MT5_MODE=dry_run` before live mode.

## Minimal test request

```bash
curl -X POST http://127.0.0.1:8000/webhook/tradingview \
  -H 'Content-Type: application/json' \
  -d '{
    "secret":"change_me",
    "data":{
      "action":"buy",
      "symbol":"EURUSD",
      "volume":0.1
    }
  }'
```
