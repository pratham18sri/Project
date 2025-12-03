# app/crud.py
from typing import List
from .db import get_connection
from .models import OHLCVCreate, OHLCVInDB
from psycopg2.extras import RealDictCursor

def insert_ohlcv(records: List[OHLCVCreate]) -> int:
    conn = get_connection()
    cur = conn.cursor()
    try:
        args_str = ",".join(
            cur.mogrify(
                "(%s,%s,%s,%s,%s,%s,%s)",
                (
                    r.ticker,
                    r.datetime,
                    r.open,
                    r.high,
                    r.low,
                    r.close,
                    r.volume,
                ),
            ).decode("utf-8")
            for r in records
        )
        cur.execute(
            """
            INSERT INTO ohlcv (ticker, datetime, open, high, low, close, volume)
            VALUES """ + args_str
        )
        conn.commit()
        return cur.rowcount
    finally:
        cur.close()
        conn.close()


def get_all_ohlcv(ticker: str | None = None) -> List[OHLCVInDB]:
    conn = get_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)
    try:
        if ticker:
            cur.execute(
                """
                SELECT id, ticker, datetime, open, high, low, close, volume
                FROM ohlcv
                WHERE ticker = %s
                ORDER BY datetime
                """,
                (ticker,),
            )
        else:
            cur.execute(
                """
                SELECT id, ticker, datetime, open, high, low, close, volume
                FROM ohlcv
                ORDER BY datetime
                """
            )
        rows = cur.fetchall()
        return [OHLCVInDB(**row) for row in rows]
    finally:
        cur.close()
        conn.close()
