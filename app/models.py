from typing import Literal, Optional

from pydantic import BaseModel, Field


Action = Literal["buy", "sell", "close"]


class TradingViewAlert(BaseModel):
    action: Action
    symbol: str = Field(min_length=2)
    volume: float = Field(gt=0)
    sl: Optional[float] = None
    tp: Optional[float] = None
    comment: str = "tv-alert"


class WebhookEnvelope(BaseModel):
    secret: str
    data: TradingViewAlert
