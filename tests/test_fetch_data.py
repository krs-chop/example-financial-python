import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import pandas as pd

from app import fetch_data


class FetchDataTests(unittest.TestCase):
    def test_fetch_all_data_saves_market_funds(self) -> None:
        expected_symbols = ("SCHD", "JEPQ", "VIIIX", "VTSNX", "VITAX")
        sample = pd.DataFrame(
            {"date": [pd.Timestamp("2026-01-02")], "close": [100.0]}
        )
        with tempfile.TemporaryDirectory() as output_dir:
            output_path = Path(output_dir)
            market_file = output_path / "market.json"
            macro_file = output_path / "macro.json"
            with (
                patch.object(fetch_data, "DATA_DIR", output_path),
                patch.object(fetch_data, "MARKET_DATA_FILE", market_file),
                patch.object(fetch_data, "MACRO_DATA_FILE", macro_file),
                patch.object(
                    fetch_data, "fetch_yahoo_series", return_value=sample
                ) as yahoo_fetch,
                patch.object(fetch_data, "fetch_cboe_series", return_value=sample),
                patch.object(
                    fetch_data, "fetch_fred_series", return_value=sample
                ) as fred_fetch,
                patch.object(
                    fetch_data, "fetch_spy_dividend_yield", return_value=sample
                ),
            ):
                market_data, _ = fetch_data.fetch_all_data()

            yahoo_symbols = {
                call.args[0] for call in yahoo_fetch.call_args_list
            }
            for symbol in expected_symbols:
                self.assertIn(symbol, market_data)
                self.assertIn(symbol, yahoo_symbols)
            fred_series = {
                call.args[0] for call in fred_fetch.call_args_list
            }
            self.assertIn("OBMMIVA30YF", fred_series)

            saved_market_data = json.loads(market_file.read_text(encoding="utf-8"))
            for symbol in expected_symbols:
                self.assertEqual(saved_market_data[symbol][0]["close"], 100.0)


if __name__ == "__main__":
    unittest.main()
