# app/main.py
from fastapi import FastAPI, HTTPException, Query
from typing import List, Optional
from .db import init_db
from .models import OHLCVCreate, OHLCVInDB, StrategyPerformance
from . import crud, strategy

app = FastAPI(
    title="Invsto Assignment API",
    version="1.0.0",
)


@app.on_event("startup")
def on_startup():
    init_db()


@app.get("/data", response_model=List[OHLCVInDB])
def get_data(ticker: Optional[str] = Query(default=None)):
    """
    Fetch all OHLCV records (optionally filtered by ticker).
    """
    return crud.get_all_ohlcv(ticker=ticker)


@app.post("/data", status_code=201)
def post_data(records: List[OHLCVCreate]):
    """
    Insert new OHLCV records.
    Pydantic handles input validation.
    """
    if not records:
        raise HTTPException(status_code=400, detail="No records provided")

    inserted = crud.insert_ohlcv(records)
    return {"inserted": inserted}


@app.get("/strategy/performance", response_model=StrategyPerformance)
def get_strategy_performance(
    ticker: Optional[str] = Query(default=None),
    short_window: int = Query(default=20, ge=1),
    long_window: int = Query(default=50, ge=2),
):
    """
    Calculate moving average crossover strategy performance.
    """
    data = crud.get_all_ohlcv(ticker=ticker)
    if len(data) == 0:
        raise HTTPException(status_code=400, detail="No OHLCV data available")

    if short_window >= long_window:
        raise HTTPException(
            status_code=400,
            detail="short_window must be less than long_window",
        )

    perf = strategy.moving_average_crossover(
        data=data,
        short_window=short_window,
        long_window=long_window,
    )
    return perf
