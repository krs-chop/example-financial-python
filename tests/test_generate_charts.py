import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import pandas as pd

from app import generate_charts


class GenerateChartsTests(unittest.TestCase):
    def setUp(self) -> None:
        dates = pd.date_range("2023-01-01", periods=300, freq="D")

        def series(values: list[float]) -> pd.DataFrame:
            return pd.DataFrame({"date": dates, "close": values})

        self.market_data = {
            "SPY": series([400 + index * 0.1 for index in range(300)]),
            "QQQ": series([300 + index * 0.1 for index in range(300)]),
            "ARKK": series([50 + index * 0.01 for index in range(300)]),
            "VIX": series([18 + index % 10 for index in range(300)]),
            "MOVE": series([70 + index % 20 for index in range(300)]),
            "TNX": series([3.5 + index % 5 * 0.1 for index in range(300)]),
            "OVX": series([70 + index % 25 for index in range(300)]),
        }
        self.macro_data = {
            "MORTGAGE30US": series([6 + index % 10 * 0.1 for index in range(300)]),
            "DGS10": series([3 + index % 10 * 0.1 for index in range(300)]),
            "SPDIVY": pd.DataFrame({"date": [dates[-1]], "close": [1.5]}),
        }

    def test_generates_all_nine_charts(self) -> None:
        expected = {
            "spy.png",
            "qqq.png",
            "arkk.png",
            "vix.png",
            "move.png",
            "tnx.png",
            "ovx.png",
            "mortgage.png",
            "income_spread.png",
        }
        with tempfile.TemporaryDirectory() as output_dir:
            with patch.object(generate_charts, "CHARTS_DIR", Path(output_dir)):
                generate_charts.generate_all_charts(self.market_data, self.macro_data)

            generated = {
                path.name
                for path in Path(output_dir).glob("*.png")
                if path.stat().st_size > 0
            }
        self.assertEqual(generated, expected)

    def test_missing_market_series_fails_explicitly(self) -> None:
        with self.assertRaisesRegex(ValueError, "Missing required market series: OVX"):
            generate_charts.generate_all_charts(
                {name: data for name, data in self.market_data.items() if name != "OVX"},
                self.macro_data,
            )


if __name__ == "__main__":
    unittest.main()
