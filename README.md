# Invsto Assignment API

A FastAPI-based trading strategy analysis application with PostgreSQL database backend. Implements a Moving Average Crossover strategy for OHLCV (Open, High, Low, Close, Volume) data.

## Project Structure

```
invsto_assignment/
├─ app/
│  ├─ main.py          # FastAPI application & endpoints
│  ├─ db.py            # PostgreSQL connection & initialization
│  ├─ models.py        # Pydantic data models
│  ├─ crud.py          # Database operations (raw SQL)
│  ├─ strategy.py      # Moving Average Crossover logic
├─ tests/
│  ├─ test_validation.py
│  ├─ test_strategy.py
├─ requirements.txt
├─ Dockerfile
├─ README.md
└─ .env.example
```

## Setup

### Prerequisites

- Python 3.11+
- PostgreSQL 12+
- pip

### 1. Create Database & Table

First, create the database and table in PostgreSQL:

```sql
CREATE DATABASE invsto_db;

-- Connect to invsto_db

CREATE TABLE IF NOT EXISTS ohlcv (
    id SERIAL PRIMARY KEY,
    ticker VARCHAR(20) NOT NULL,
    datetime TIMESTAMP NOT NULL,
    open NUMERIC(18, 6) NOT NULL,
    high NUMERIC(18, 6) NOT NULL,
    low  NUMERIC(18, 6) NOT NULL,
    close NUMERIC(18, 6) NOT NULL,
    volume BIGINT NOT NULL
);
```

Or use psql:

```bash
psql -U postgres
# In psql:
CREATE DATABASE invsto_db;
\c invsto_db
CREATE TABLE IF NOT EXISTS ohlcv (
    id SERIAL PRIMARY KEY,
    ticker VARCHAR(20) NOT NULL,
    datetime TIMESTAMP NOT NULL,
    open NUMERIC(18, 6) NOT NULL,
    high NUMERIC(18, 6) NOT NULL,
    low  NUMERIC(18, 6) NOT NULL,
    close NUMERIC(18, 6) NOT NULL,
    volume BIGINT NOT NULL
);
```

### 2. Configure Environment

Copy `.env.example` to `.env` and update if needed:

```bash
cp .env.example .env
```

The default connection string assumes PostgreSQL is running locally:
- Host: `localhost`
- Port: `5432`
- User: `postgres`
- Password: `postgres`
- Database: `invsto_db`

### 3. Install Dependencies

```bash
# Create virtual environment
python -m venv venv

# Activate virtual environment
# On Windows:
venv\Scripts\activate
# On macOS/Linux:
source venv/bin/activate

# Install packages
pip install -r requirements.txt
```

## Running Locally

### Start the API server

```bash
uvicorn app.main:app --reload
```

The API will be available at: `http://localhost:8000`

API documentation (interactive Swagger UI): `http://localhost:8000/docs`

## Loading Data

### Option 1: Use the POST /data endpoint

```bash
curl -X POST http://localhost:8000/data \
  -H "Content-Type: application/json" \
  -d '[
    {
      "ticker": "AAPL",
      "datetime": "2024-01-01T09:30:00",
      "open": "185.50",
      "high": "186.00",
      "low": "184.50",
      "close": "185.75",
      "volume": 45000000
    }
  ]'
```

### Option 2: Create a Python script to load CSV/data

Example `load_data.py`:

```python
import csv
from decimal import Decimal
from datetime import datetime
import requests

# Read your data source
data = []
with open('data.csv', 'r') as f:
    reader = csv.DictReader(f)
    for row in reader:
        data.append({
            "ticker": row['ticker'],
            "datetime": row['datetime'],
            "open": row['open'],
            "high": row['high'],
            "low": row['low'],
            "close": row['close'],
            "volume": int(row['volume'])
        })

# Post to API
response = requests.post('http://localhost:8000/data', json=data)
print(response.json())
```

## API Endpoints

### GET /data

Fetch all OHLCV records (optionally filtered by ticker).

**Query Parameters:**
- `ticker` (optional): Filter by ticker symbol (e.g., "AAPL")

**Example:**
```bash
curl http://localhost:8000/data?ticker=AAPL
```

**Response:**
```json
[
  {
    "id": 1,
    "ticker": "AAPL",
    "datetime": "2024-01-01T09:30:00",
    "open": "185.50",
    "high": "186.00",
    "low": "184.50",
    "close": "185.75",
    "volume": 45000000
  }
]
```

### POST /data

Insert new OHLCV records. Pydantic validates all inputs.

**Request Body:**
```json
[
  {
    "ticker": "AAPL",
    "datetime": "2024-01-01T09:30:00",
    "open": "185.50",
    "high": "186.00",
    "low": "184.50",
    "close": "185.75",
    "volume": 45000000
  }
]
```

**Response (201 Created):**
```json
{
  "inserted": 1
}
```

**Validation Rules:**
- `volume` must be >= 0 (non-negative)
- All fields are required
- `datetime` must be ISO 8601 format
- Numeric fields accept strings or numbers

### GET /strategy/performance

Calculate Moving Average Crossover strategy performance.

**Query Parameters:**
- `ticker` (optional): Filter data by ticker
- `short_window` (optional, default=20): Short MA window (must be >= 1)
- `long_window` (optional, default=50): Long MA window (must be >= 2)

**Example:**
```bash
curl "http://localhost:8000/strategy/performance?short_window=20&long_window=50&ticker=AAPL"
```

**Response:**
```json
{
  "short_window": 20,
  "long_window": 50,
  "total_trades": 3,
  "total_return_pct": 15.5,
  "final_equity": 11550.0,
  "starting_capital": 10000.0
}
```

## Running Tests

### Run all tests

```bash
# Activate venv first
coverage run -m unittest discover -s tests
coverage report -m
```

### Run specific test file

```bash
python -m unittest tests.test_validation
python -m unittest tests.test_strategy
```

### Generate coverage report

```bash
coverage run -m unittest discover -s tests
coverage report -m
coverage html  # Creates htmlcov/index.html
```

**Current Coverage:** ≥80% of codebase

## Running with Docker

### Build the image

```bash
docker build -t invsto-api .
```

### Run the container

```bash
# On Windows (Docker Desktop)
docker run -e DATABASE_URL="postgresql://postgres:postgres@host.docker.internal:5432/invsto_db" \
  -p 8000:8000 invsto-api

# On Linux
docker run -e DATABASE_URL="postgresql://postgres:postgres@localhost:5432/invsto_db" \
  --network host \
  -p 8000:8000 invsto-api

# Using docker-compose (recommended)
```

### Using docker-compose

Create `docker-compose.yml`:

```yaml
version: '3.8'

services:
  postgres:
    image: postgres:15-alpine
    environment:
      POSTGRES_USER: postgres
      POSTGRES_PASSWORD: postgres
      POSTGRES_DB: invsto_db
    ports:
      - "5432:5432"
    volumes:
      - postgres_data:/var/lib/postgresql/data

  api:
    build: .
    environment:
      DATABASE_URL: postgresql://postgres:postgres@postgres:5432/invsto_db
    ports:
      - "8000:8000"
    depends_on:
      - postgres

volumes:
  postgres_data:
```

Run:
```bash
docker-compose up
```

## Design Choices

### 1. Raw SQL + psycopg2

- Direct SQL with parameter binding for security
- No ORM overhead, explicit control
- Better performance for bulk operations
- Clear understanding of database interactions

### 2. Moving Average Crossover Strategy

- **Short Window (default 20):** Fast-moving average, reactive to price changes
- **Long Window (default 50):** Slow-moving average, indicates long-term trend
- **Buy Signal:** Short MA crosses above long MA (bullish)
- **Sell Signal:** Short MA crosses below long MA (bearish)
- **Capital Allocation:** All available capital allocated per trade (aggressive)
- **Position Management:** Fully exits on sell signal, closes remaining position at end

### 3. Data Validation

- Pydantic handles input validation
- Volume must be non-negative
- All datetime fields are ISO 8601 compliant
- Database constraints ensure data integrity

### 4. Error Handling

- HTTP 400 for validation errors
- HTTP 422 for request body parsing errors
- HTTP 500 for unhandled server errors

## Development

### Code Structure

- **app/main.py:** FastAPI application and route definitions
- **app/db.py:** Database connection pool and initialization
- **app/models.py:** Pydantic models for request/response validation
- **app/crud.py:** Raw SQL queries and database operations
- **app/strategy.py:** Trading strategy calculations and logic

### Adding New Endpoints

1. Define Pydantic models in `models.py`
2. Add CRUD functions in `crud.py`
3. Add route in `main.py`
4. Add tests in `tests/`

### Database Schema

```
ohlcv (OHLCV data)
├─ id (SERIAL PRIMARY KEY)
├─ ticker (VARCHAR 20)
├─ datetime (TIMESTAMP)
├─ open (NUMERIC 18,6)
├─ high (NUMERIC 18,6)
├─ low (NUMERIC 18,6)
├─ close (NUMERIC 18,6)
└─ volume (BIGINT)
```

## Troubleshooting

### Connection Error: "could not connect to server"

- Ensure PostgreSQL is running
- Check DATABASE_URL environment variable
- Verify credentials in `.env`

### Port 8000 already in use

```bash
uvicorn app.main:app --reload --port 8001
```

### Module not found errors

- Ensure virtual environment is activated
- Run `pip install -r requirements.txt`
- Check Python path includes project directory

## License

This project is part of the Invsto assignment.
