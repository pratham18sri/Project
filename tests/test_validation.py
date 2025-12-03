# tests/test_validation.py
import unittest
from unittest.mock import patch, MagicMock
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


class TestDataValidation(unittest.TestCase):
    @patch('app.crud.insert_ohlcv')
    @patch('app.crud.get_all_ohlcv')
    def test_invalid_volume_type(self, mock_get, mock_insert):
        """Test that non-integer volume is rejected."""
        payload = [
            {
                "ticker": "AAPL",
                "datetime": "2024-01-01T09:15:00",
                "open": "100.5",
                "high": "101.0",
                "low": "99.9",
                "close": "100.0",
                "volume": "NOT_INT",  # invalid
            }
        ]

        resp = client.post("/data", json=payload)
        # FastAPI/Pydantic returns 422 for validation error
        self.assertEqual(resp.status_code, 422)

    @patch('app.crud.insert_ohlcv')
    @patch('app.crud.get_all_ohlcv')
    def test_negative_volume_rejected(self, mock_get, mock_insert):
        """Test that negative volume is rejected."""
        payload = [
            {
                "ticker": "AAPL",
                "datetime": "2024-01-01T09:15:00",
                "open": "100.5",
                "high": "101.0",
                "low": "99.9",
                "close": "100.0",
                "volume": -100,  # invalid due to validator
            }
        ]

        resp = client.post("/data", json=payload)
        self.assertEqual(resp.status_code, 422)

    @patch('app.crud.insert_ohlcv')
    def test_valid_data_insertion(self, mock_insert):
        """Test that valid data is inserted."""
        mock_insert.return_value = 1
        payload = [
            {
                "ticker": "AAPL",
                "datetime": "2024-01-01T09:15:00",
                "open": "100.5",
                "high": "101.0",
                "low": "99.9",
                "close": "100.0",
                "volume": 1000,
            }
        ]

        resp = client.post("/data", json=payload)
        self.assertEqual(resp.status_code, 201)
        self.assertEqual(resp.json()["inserted"], 1)

    @patch('app.crud.insert_ohlcv')
    def test_empty_data_rejected(self, mock_insert):
        """Test that empty data list is rejected."""
        payload = []

        resp = client.post("/data", json=payload)
        self.assertEqual(resp.status_code, 400)
        self.assertIn("No records provided", resp.json()["detail"])

    @patch('app.crud.get_all_ohlcv')
    def test_get_data_returns_list(self, mock_get):
        """Test that GET /data returns a list."""
        from app.models import OHLCVInDB
        from decimal import Decimal

        mock_get.return_value = [
            OHLCVInDB(
                id=1,
                ticker="AAPL",
                datetime="2024-01-01T09:15:00",
                open=Decimal("100.5"),
                high=Decimal("101.0"),
                low=Decimal("99.9"),
                close=Decimal("100.0"),
                volume=1000,
            )
        ]

        resp = client.get("/data")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertIsInstance(data, list)
        self.assertEqual(len(data), 1)

    @patch('app.crud.insert_ohlcv')
    def test_invalid_datetime_format(self, mock_insert):
        """Test that invalid datetime is rejected."""
        payload = [
            {
                "ticker": "AAPL",
                "datetime": "INVALID_DATE",
                "open": "100.5",
                "high": "101.0",
                "low": "99.9",
                "close": "100.0",
                "volume": 1000,
            }
        ]

        resp = client.post("/data", json=payload)
        self.assertEqual(resp.status_code, 422)

    @patch('app.crud.insert_ohlcv')
    def test_zero_volume_accepted(self, mock_insert):
        """Test that zero volume is accepted (non-negative)."""
        mock_insert.return_value = 1
        payload = [
            {
                "ticker": "AAPL",
                "datetime": "2024-01-01T09:15:00",
                "open": "100.5",
                "high": "101.0",
                "low": "99.9",
                "close": "100.0",
                "volume": 0,
            }
        ]

        resp = client.post("/data", json=payload)
        self.assertEqual(resp.status_code, 201)


if __name__ == "__main__":
    unittest.main()
