from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from app.config import settings
from app.models import TradingViewAlert


class MT5ExecutionError(RuntimeError):
    pass


@dataclass
class ExecutionResult:
    ok: bool
    detail: str
    raw: Any = None


class MT5Executor:
    def __init__(self) -> None:
        self.mode = settings.mt5_mode.strip().lower()
        self.mt5 = None

        if self.mode == "dry_run":
            return

        if self.mode == "native":
            try:
                import MetaTrader5 as mt5  # type: ignore
            except ImportError as exc:
                raise MT5ExecutionError(
                    "MetaTrader5 package is not installed. Use requirements-windows.txt "
                    "on Windows or switch to MT5_MODE=linux_bridge on Linux."
                ) from exc

            self.mt5 = mt5
            return

        if self.mode == "linux_bridge":
            try:
                from mt5linux import MetaTrader5 as LinuxMT5  # type: ignore
            except ImportError as exc:
                raise MT5ExecutionError(
                    "mt5linux dependencies are missing. Reinstall requirements.txt."
                ) from exc

            self.mt5 = LinuxMT5(host=settings.mt5_bridge_host, port=settings.mt5_bridge_port)
            return

        raise MT5ExecutionError(f"Unsupported MT5_MODE: {settings.mt5_mode}")

    def _initialize(self) -> None:
        if self.mode == "dry_run":
            return

        assert self.mt5 is not None
        if self.mode == "native":
            initialized = self.mt5.initialize(
                path=settings.mt5_path or None,
                login=settings.mt5_login or None,
                password=settings.mt5_password or None,
                server=settings.mt5_server or None,
            )
        else:
            initialized = self.mt5.initialize()

        if not initialized:
            raise MT5ExecutionError(f"MT5 initialize failed: {self.mt5.last_error()}")

    def _symbol_prepare(self, symbol: str) -> None:
        info = self.mt5.symbol_info(symbol)
        if info is None:
            raise MT5ExecutionError(f"Symbol not found: {symbol}")
        if not info.visible and not self.mt5.symbol_select(symbol, True):
            raise MT5ExecutionError(f"Could not select symbol: {symbol}")

    def _close_positions(self, symbol: str) -> ExecutionResult:
        positions = self.mt5.positions_get(symbol=symbol)
        if not positions:
            return ExecutionResult(ok=True, detail=f"No open positions for {symbol}")

        closed = 0
        for pos in positions:
            tick = self.mt5.symbol_info_tick(symbol)
            if tick is None:
                raise MT5ExecutionError(f"No tick for {symbol}")

            order_type = self.mt5.ORDER_TYPE_SELL if pos.type == self.mt5.POSITION_TYPE_BUY else self.mt5.ORDER_TYPE_BUY
            price = tick.bid if order_type == self.mt5.ORDER_TYPE_SELL else tick.ask

            request = {
                "action": self.mt5.TRADE_ACTION_DEAL,
                "symbol": symbol,
                "volume": float(pos.volume),
                "type": order_type,
                "position": pos.ticket,
                "price": price,
                "deviation": settings.default_deviation,
                "magic": settings.default_magic,
                "comment": "tv-alert-close",
                "type_time": self.mt5.ORDER_TIME_GTC,
                "type_filling": self.mt5.ORDER_FILLING_RETURN,
            }
            result = self.mt5.order_send(request)
            if result is None or result.retcode != self.mt5.TRADE_RETCODE_DONE:
                raise MT5ExecutionError(f"Close failed for ticket={pos.ticket}: {result}")
            closed += 1

        return ExecutionResult(ok=True, detail=f"Closed {closed} position(s) on {symbol}")

    def _open_position(self, alert: TradingViewAlert) -> ExecutionResult:
        self._symbol_prepare(alert.symbol)

        tick = self.mt5.symbol_info_tick(alert.symbol)
        if tick is None:
            raise MT5ExecutionError(f"No tick for {alert.symbol}")

        order_type = self.mt5.ORDER_TYPE_BUY if alert.action == "buy" else self.mt5.ORDER_TYPE_SELL
        price = tick.ask if alert.action == "buy" else tick.bid

        request = {
            "action": self.mt5.TRADE_ACTION_DEAL,
            "symbol": alert.symbol,
            "volume": alert.volume,
            "type": order_type,
            "price": price,
            "deviation": settings.default_deviation,
            "magic": settings.default_magic,
            "comment": alert.comment,
            "type_time": self.mt5.ORDER_TIME_GTC,
            "type_filling": self.mt5.ORDER_FILLING_RETURN,
        }
        if alert.sl is not None:
            request["sl"] = alert.sl
        if alert.tp is not None:
            request["tp"] = alert.tp

        result = self.mt5.order_send(request)
        if result is None or result.retcode != self.mt5.TRADE_RETCODE_DONE:
            raise MT5ExecutionError(f"Order failed: {result}")

        return ExecutionResult(ok=True, detail=f"Order placed: {alert.action.upper()} {alert.symbol} {alert.volume}", raw=result)

    def execute(self, alert: TradingViewAlert) -> ExecutionResult:
        if self.mode == "dry_run":
            return ExecutionResult(ok=True, detail=f"DRY RUN: {alert.action.upper()} {alert.symbol} {alert.volume}")

        try:
            self._initialize()
            if alert.action == "close":
                return self._close_positions(alert.symbol)
            return self._open_position(alert)
        finally:
            if self.mt5 is not None:
                self.mt5.shutdown()
