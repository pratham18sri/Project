# app/models.py
from datetime import datetime
from decimal import Decimal
from pydantic import BaseModel, Field, validator
from typing import List, Optional


class OHLCVBase(BaseModel):
    ticker: str = Field(..., example="AAPL")
    datetime: datetime
    open: Decimal
    high: Decimal
    low: Decimal
    close: Decimal
    volume: int

    @validator("volume")
    def volume_must_be_positive(cls, v):
        if v < 0:
            raise ValueError("volume must be non-negative")
        return v


class OHLCVCreate(OHLCVBase):
    pass


class OHLCVInDB(OHLCVBase):
    id: int


class StrategyPerformance(BaseModel):
    short_window: int
    long_window: int
    total_trades: int
    total_return_pct: float
    final_equity: float
    starting_capital: float
