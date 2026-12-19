"""Small isolated checks for the CSV loader. No actual SQL Server is required."""
import datetime
import os
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

import pandas as pd
import load_data as loader


class LoaderTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "fixture.csv"

    def make_frame(self):
        row = {name: "value" for name in loader.SILVER_COLUMNS}
        row.update({
            "recognition_financial_year": "2024-25",
            "recognition_status": "APPROVE",
            "city": None,
        })
        for name in loader.DATE_COLUMNS:
            row[name] = "2024-04-01"
        for name in loader.INT_COLUMNS:
            row[name] = "1"
        return pd.DataFrame([row])

    def read_silver(self, frame):
        frame.to_csv(self.path, index=False)
        return loader.read_frame(self.path, loader.SILVER_COLUMNS, loader.SILVER_TEXT)

    def test_explicit_order_and_typed_values(self):
        frame = self.make_frame()
        result = self.read_silver(frame[list(reversed(frame.columns))])
        self.assertEqual(tuple(result.columns), loader.SILVER_COLUMNS)
        self.assertIsNone(result.loc[0, "city"])
        self.assertIsInstance(result.loc[0, "incorporation_date_parsed"], datetime.date)
        self.assertIsInstance(result.loc[0, "incorporation_year"], int)

    def test_nullable_numeric_and_date(self):
        frame = self.make_frame()
        frame.loc[0, "incorporation_year"] = None
        frame.loc[0, "incorporation_date_parsed"] = None
        result = self.read_silver(frame)
        self.assertIsNone(result.loc[0, "incorporation_year"])
        self.assertIsNone(result.loc[0, "incorporation_date_parsed"])

    def test_missing_column_is_rejected(self):
        with self.assertRaises(ValueError):
            self.read_silver(self.make_frame().drop(columns=["city"]))

    def test_oversized_text_is_rejected(self):
        frame = self.make_frame()
        frame.loc[0, "entity_name"] = "X" * 151
        with self.assertRaises(ValueError):
            self.read_silver(frame)

    def test_fractional_int_is_rejected(self):
        frame = self.make_frame()
        frame.loc[0, "incorporation_year"] = "1.5"
        with self.assertRaises(ValueError):
            self.read_silver(frame)

    def test_invalid_date_is_rejected(self):
        frame = self.make_frame()
        frame.loc[0, "incorporation_date_parsed"] = "not a date"
        with self.assertRaises(ValueError):
            self.read_silver(frame)

    def test_snapshot_validation(self):
        silver = self.read_silver(self.make_frame())
        bronze = pd.concat([silver[list(loader.BRONZE_COLUMNS)]] * 2, ignore_index=True)
        with patch.object(loader, "EXPECTED_COUNTS", (2, 1)), patch.object(loader, "EXPECTED_STATUS", {"APPROVE": 1}):
            loader.validate_snapshot(bronze, silver)
            with self.assertRaises(ValueError):
                loader.validate_snapshot(bronze.iloc[:1], silver)

    def mocked_connection(self):
        connection = Mock()
        cursor = connection.cursor.return_value
        module = SimpleNamespace(connect=Mock(return_value=connection))
        self.enterContext(patch.dict(sys.modules, {"pyodbc": module}))
        self.enterContext(patch.dict(os.environ, {"STARTUP_DB_NAME": "TestDatabase"}))
        return connection, cursor

    def test_nonempty_tables_are_refused(self):
        connection, cursor = self.mocked_connection()
        cursor.fetchone.side_effect = [("TestDatabase",), (1,)]
        with self.assertRaises(ValueError):
            loader.load_database(pd.DataFrame(), pd.DataFrame(), "TestDatabase")
        connection.commit.assert_not_called()
        connection.rollback.assert_called_once()
        cursor.executemany.assert_not_called()

    def test_failed_insert_rolls_back(self):
        connection, cursor = self.mocked_connection()
        cursor.fetchone.side_effect = [("TestDatabase",), (0,), (0,)]
        cursor.executemany.side_effect = RuntimeError("simulated insert failure")
        silver = self.read_silver(self.make_frame())
        bronze = silver[list(loader.BRONZE_COLUMNS)]
        with self.assertRaises(RuntimeError):
            loader.load_database(bronze, silver, "TestDatabase")
        connection.commit.assert_not_called()
        connection.rollback.assert_called_once()

    def test_successful_reconciliation_commits(self):
        connection, cursor = self.mocked_connection()
        cursor.fetchone.side_effect = [("TestDatabase",), (0,), (0,), (2,), (1,)]
        cursor.fetchall.return_value = [("APPROVE", 1)]
        silver = self.read_silver(self.make_frame())
        bronze = pd.concat([silver[list(loader.BRONZE_COLUMNS)]] * 2, ignore_index=True)
        with patch.object(loader, "EXPECTED_COUNTS", (2, 1)), patch.object(loader, "EXPECTED_STATUS", {"APPROVE": 1}):
            loader.load_database(bronze, silver, "TestDatabase")
        connection.commit.assert_called_once()
        connection.rollback.assert_not_called()
        self.assertEqual(cursor.executemany.call_count, 2)


if __name__ == "__main__":
    unittest.main()
